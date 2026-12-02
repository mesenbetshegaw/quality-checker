from __future__ import annotations

from pathlib import Path

from torch.utils.data import DataLoader
from torchvision import datasets, transforms
from torchvision.transforms import InterpolationMode

from model import IMAGE_MEAN, IMAGE_SIZE, IMAGE_STD


def _transforms(training: bool) -> transforms.Compose:
    operations = [
        transforms.Resize(
            (IMAGE_SIZE, IMAGE_SIZE), interpolation=InterpolationMode.BILINEAR
        ),
    ]
    if training:
        # Keep orientation and note marks intact; large flips/rotations hide
        # signature and security-feature locations from the Birr classifier.
        operations.extend(
            [
                transforms.RandomRotation(5),
                transforms.ColorJitter(brightness=0.08, contrast=0.08, saturation=0.05),
            ]
        )
    operations.extend(
        [
            transforms.ToTensor(),
            transforms.Normalize(mean=IMAGE_MEAN, std=IMAGE_STD),
        ]
    )
    return transforms.Compose(operations)


def load_split(
    data_dir: str | Path,
    split: str,
    batch_size: int = 16,
    shuffle: bool = False,
    seed: int = 42,
) -> tuple[DataLoader, tuple[str, ...]]:
    split_dir = Path(data_dir) / split
    if not split_dir.is_dir():
        raise ValueError(f'Dataset split does not exist: {split_dir.resolve()}')

    dataset = datasets.ImageFolder(
        root=str(split_dir), transform=_transforms(training=shuffle)
    )
    if len(dataset.classes) != 2:
        raise ValueError(
            f'Expected exactly two classes in {split_dir}, found {dataset.classes}.'
        )
    counts = [sum(label == class_index for _, label in dataset.samples)
              for class_index in range(len(dataset.classes))]
    missing = [dataset.classes[index] for index, count in enumerate(counts) if count == 0]
    if missing:
        raise ValueError(
            f'{split_dir} has no supported images for class(es): {", ".join(missing)}.'
        )

    generator = None
    if shuffle:
        import torch

        generator = torch.Generator().manual_seed(seed)
    loader = DataLoader(
        dataset,
        batch_size=batch_size,
        shuffle=shuffle,
        num_workers=0,
        pin_memory=False,
        generator=generator,
    )
    return loader, tuple(dataset.classes)


def load_datasets(
    data_dir: str | Path, batch_size: int = 16, seed: int = 42
) -> tuple[DataLoader, DataLoader, tuple[str, ...]]:
    train, train_classes = load_split(
        data_dir, 'train', batch_size, shuffle=True, seed=seed
    )
    validation, validation_classes = load_split(
        data_dir, 'val', batch_size, shuffle=False, seed=seed
    )
    if train_classes != validation_classes:
        raise ValueError(
            f'Train classes {train_classes} do not match validation classes {validation_classes}.'
        )
    return train, validation, train_classes
