from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path

from PIL import Image, UnidentifiedImageError


SOURCE_SPLITS = ('train', 'val', 'test')


@dataclass
class ImageRecord:
    source_path: str
    source_split: str
    label: str
    dedupe_key: str = ''
    size_bytes: int = 0
    status: str = 'excluded'
    reason: str = ''
    clean_split: str = ''
    clean_path: str = ''


def _load_exclusions(exclusion_path: Path | None) -> dict[str, str]:
    if exclusion_path is None:
        return {}
    if not exclusion_path.is_file():
        raise SystemExit(f'Exclusion list does not exist: {exclusion_path}')

    exclusions: dict[str, str] = {}
    with exclusion_path.open(newline='', encoding='utf-8-sig') as source:
        reader = csv.DictReader(source)
        if not {'relative_path', 'reason'}.issubset(reader.fieldnames or ()):
            raise SystemExit('Exclusion CSV must contain relative_path and reason columns.')
        for row in reader:
            relative_path = Path(row['relative_path']).as_posix().lstrip('./')
            reason = row['reason'].strip()
            if not relative_path or not reason:
                raise SystemExit('Every exclusion row needs a path and a reason.')
            if relative_path in exclusions:
                raise SystemExit(f'Duplicate exclusion path: {relative_path}')
            exclusions[relative_path] = f'manually_excluded:{reason}'
    return exclusions


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def _quick_fingerprint(path: Path) -> str:
    size = path.stat().st_size
    sample_size = 64 * 1024
    with path.open('rb') as source:
        head = source.read(sample_size)
        source.seek(max(0, size - sample_size))
        tail = source.read(sample_size)
    digest = hashlib.sha256()
    digest.update(size.to_bytes(8, 'little'))
    digest.update(head)
    digest.update(tail)
    return digest.hexdigest()


def _image_problem(path: Path) -> str | None:
    if path.stat().st_size < 1024:
        return 'file_smaller_than_1_kb'
    try:
        with Image.open(path) as image:
            if image.width < 32 or image.height < 32:
                return 'image_smaller_than_32_pixels'
            image.load()
    except (Image.DecompressionBombError, OSError, UnidentifiedImageError, ValueError):
        return 'unreadable_image'
    return None


def _discover(
    source_dir: Path,
    classes: tuple[str, str],
    exclusions: dict[str, str] | None = None,
) -> list[ImageRecord]:
    if not source_dir.is_dir():
        raise SystemExit(f'Dataset source directory does not exist: {source_dir}')

    records: list[ImageRecord] = []
    exclusions = exclusions or {}
    for split in SOURCE_SPLITS:
        for label in classes:
            class_dir = source_dir / split / label
            if not class_dir.is_dir():
                continue
            for path in sorted(item for item in class_dir.rglob('*') if item.is_file()):
                record = ImageRecord(
                    source_path=str(path.resolve()),
                    source_split=split,
                    label=label,
                    size_bytes=path.stat().st_size,
                )
                relative_path = path.relative_to(source_dir).as_posix()
                if relative_path in exclusions:
                    record.status = 'excluded'
                    record.reason = exclusions[relative_path]
                    records.append(record)
                    continue
                # The input name can be missing or have the wrong extension.
                # Let Pillow identify and decode the actual image; every kept
                # image is converted to JPEG when written to the clean split.
                record.dedupe_key = _quick_fingerprint(path)
                record.reason = _image_problem(path) or ''
                if not record.reason:
                    record.status = 'candidate'
                records.append(record)
    return records


def _deduplicate(records: list[ImageRecord]) -> dict[str, list[ImageRecord]]:
    by_fingerprint: dict[str, list[ImageRecord]] = defaultdict(list)
    for record in records:
        if record.status == 'candidate':
            by_fingerprint[record.dedupe_key].append(record)

    kept: dict[str, list[ImageRecord]] = defaultdict(list)
    split_priority = {'train': 0, 'val': 1, 'test': 2}
    for group in by_fingerprint.values():
        exact_groups: dict[str, list[ImageRecord]] = defaultdict(list)
        for record in group:
            if len(group) > 1:
                record.dedupe_key = _sha256(Path(record.source_path))
            exact_groups[record.dedupe_key].append(record)

        for exact_group in exact_groups.values():
            labels = {record.label for record in exact_group}
            if len(labels) > 1:
                for record in exact_group:
                    record.status = 'excluded'
                    record.reason = 'identical_image_in_multiple_labels'
                continue

            exact_group.sort(
                key=lambda record: (split_priority[record.source_split], record.source_path)
            )
            canonical = exact_group[0]
            canonical.status = 'kept'
            canonical.reason = ''
            kept[canonical.label].append(canonical)
            for duplicate in exact_group[1:]:
                duplicate.status = 'excluded'
                duplicate.reason = f'exact_duplicate_of:{canonical.source_path}'
    return kept


def _split_records(
    records: list[ImageRecord], seed: int, validation_ratio: float, test_ratio: float
) -> dict[str, list[ImageRecord]]:
    if len(records) < 3:
        raise SystemExit('Each class needs at least three distinct readable images to make train/val/test splits.')

    shuffled = sorted(records, key=lambda record: record.dedupe_key)
    random.Random(f'{seed}:{records[0].label}').shuffle(shuffled)
    test_count = max(1, round(len(shuffled) * test_ratio))
    validation_count = max(1, round(len(shuffled) * validation_ratio))
    while test_count + validation_count >= len(shuffled):
        if validation_count >= test_count and validation_count > 1:
            validation_count -= 1
        elif test_count > 1:
            test_count -= 1
        else:
            raise SystemExit('Unable to leave at least one training image in every class.')

    return {
        'test': shuffled[:test_count],
        'val': shuffled[test_count : test_count + validation_count],
        'train': shuffled[test_count + validation_count :],
    }


def prepare_dataset(
    source_dir: Path,
    output_dir: Path,
    classes: tuple[str, str],
    seed: int = 42,
    validation_ratio: float = 0.15,
    test_ratio: float = 0.20,
    exclude_list: Path | None = None,
) -> dict[str, object]:
    if not 0 < validation_ratio < 1 or not 0 < test_ratio < 1 or validation_ratio + test_ratio >= 1:
        raise SystemExit('Validation and test ratios must be positive and sum to less than one.')
    if output_dir.exists() and any(output_dir.iterdir()):
        raise SystemExit(f'Output directory is not empty; choose a new output path: {output_dir}')

    exclusions = _load_exclusions(exclude_list)
    records = _discover(source_dir, classes, exclusions)
    if not records:
        raise SystemExit(f'No files were found under train/val/test in {source_dir}.')
    found_paths = {
        Path(record.source_path).resolve().relative_to(source_dir.resolve()).as_posix()
        for record in records
    }
    unknown_exclusions = sorted(set(exclusions) - found_paths)
    if unknown_exclusions:
        raise SystemExit(
            f'Exclusion path(s) were not found in {source_dir}: '
            f'{", ".join(unknown_exclusions)}'
        )
    kept = _deduplicate(records)
    assignments: dict[str, list[ImageRecord]] = defaultdict(list)
    for label in classes:
        for split, members in _split_records(
            kept[label], seed, validation_ratio, test_ratio
        ).items():
            assignments[split].extend(members)

    output_dir.mkdir(parents=True, exist_ok=True)
    for split, members in assignments.items():
        per_label_count: Counter[str] = Counter()
        for record in sorted(members, key=lambda item: (item.label, item.dedupe_key)):
            per_label_count[record.label] += 1
            filename = f'{per_label_count[record.label]:05d}_{record.dedupe_key[:10]}.jpg'
            destination = output_dir / split / record.label / filename
            destination.parent.mkdir(parents=True, exist_ok=True)
            with Image.open(record.source_path) as image:
                resized = image.convert('RGB').resize((224, 224), Image.Resampling.BILINEAR)
                resized.save(destination, format='JPEG', quality=90)
            record.clean_split = split
            record.clean_path = str(destination.resolve())

    with (output_dir / 'manifest.csv').open('w', newline='', encoding='utf-8') as manifest:
        writer = csv.DictWriter(manifest, fieldnames=list(asdict(records[0]).keys()))
        writer.writeheader()
        writer.writerows(asdict(record) for record in sorted(records, key=lambda item: item.source_path))

    split_counts = {
        split: {label: sum(record.label == label for record in members) for label in classes}
        for split, members in assignments.items()
    }
    excluded_reasons = Counter(
        record.reason.split(':', 1)[0]
        for record in records
        if record.status == 'excluded'
    )
    summary: dict[str, object] = {
        'source_dir': str(source_dir.resolve()),
        'output_dir': str(output_dir.resolve()),
        'classes': list(classes),
        'seed': seed,
        'validation_ratio': validation_ratio,
        'test_ratio': test_ratio,
        'source_files_scanned': len(records),
        'unique_readable_images': sum(map(len, kept.values())),
        'excluded_by_reason': dict(sorted(excluded_reasons.items())),
        'split_counts': split_counts,
    }
    (output_dir / 'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(
        description='Copy readable, de-duplicated images into deterministic train/val/test splits.'
    )
    parser.add_argument('--source-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--classes', nargs=2, required=True)
    parser.add_argument('--exclude-list', type=Path)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--validation-ratio', type=float, default=0.15)
    parser.add_argument('--test-ratio', type=float, default=0.20)
    args = parser.parse_args()
    summary = prepare_dataset(
        args.source_dir,
        args.output_dir,
        tuple(args.classes),
        seed=args.seed,
        exclude_list=args.exclude_list,
        validation_ratio=args.validation_ratio,
        test_ratio=args.test_ratio,
    )
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
