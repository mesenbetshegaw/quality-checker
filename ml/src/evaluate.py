from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import torch

from dataset import load_split
from model import load_checkpoint


def collect_predictions(
    model: torch.nn.Module,
    loader,
    device: torch.device | str = 'cpu',
) -> tuple[np.ndarray, np.ndarray]:
    labels: list[np.ndarray] = []
    scores: list[np.ndarray] = []
    model.eval()
    with torch.inference_mode():
        for images, targets in loader:
            logits = model(images.to(device)).reshape(-1)
            probabilities = torch.sigmoid(logits)
            labels.append(targets.cpu().numpy().astype(np.int64, copy=False))
            scores.append(probabilities.cpu().numpy().astype(np.float32, copy=False))
    if not labels:
        raise ValueError('The selected dataset split contains no images.')
    return np.concatenate(labels), np.concatenate(scores)


def print_metrics(
    labels: np.ndarray,
    scores: np.ndarray,
    predictions: np.ndarray,
    class_names: tuple[str, ...],
    threshold: float,
) -> None:
    matrix = np.zeros((2, 2), dtype=np.int64)
    for actual, predicted in zip(labels, predictions):
        matrix[int(actual), int(predicted)] += 1

    print(
        f'class_names={list(class_names)} '
        f'(score is probability of {class_names[1]}, threshold={threshold:.3f})'
    )
    print('confusion_matrix_rows=actual_cols=predicted')
    print(matrix)
    print(f'accuracy={(matrix.trace() / max(int(matrix.sum()), 1)):.4f}')
    for index, name in enumerate(class_names):
        class_scores = scores[labels == index]
        true_positive = int(matrix[index, index])
        false_positive = int(matrix[:, index].sum()) - true_positive
        false_negative = int(matrix[index, :].sum()) - true_positive
        precision = true_positive / max(true_positive + false_positive, 1)
        recall = true_positive / max(true_positive + false_negative, 1)
        f1 = 2 * precision * recall / max(precision + recall, 1e-12)
        mean_positive_score = float(class_scores.mean()) if class_scores.size else float('nan')
        print(
            f'{name}: support={int(matrix[index, :].sum())} '
            f'mean_{class_names[1]}_score={mean_positive_score:.4f} '
            f'precision={precision:.4f} recall={recall:.4f} f1={f1:.4f}'
        )


def main() -> None:
    parser = argparse.ArgumentParser(description='Evaluate a PyTorch EthioGuard checkpoint.')
    parser.add_argument('--model', required=True)
    parser.add_argument('--data-dir', required=True)
    parser.add_argument('--split', choices=('val', 'test'), default='test')
    parser.add_argument('--batch-size', type=int, default=16)
    parser.add_argument('--threshold', type=float, default=0.5)
    args = parser.parse_args()
    if not 0 < args.threshold < 1:
        raise SystemExit('--threshold must be between 0 and 1.')

    model_path = Path(args.model)
    model, checkpoint = load_checkpoint(model_path, 'cpu')
    loader, class_names = load_split(
        args.data_dir, args.split, args.batch_size, shuffle=False
    )
    if list(class_names) != checkpoint['class_names']:
        raise ValueError('Checkpoint classes do not match the selected dataset.')
    labels, scores = collect_predictions(model, loader)
    predictions = (scores >= args.threshold).astype(np.int64)
    print(f'model={model_path.resolve()} split={args.split}')
    print_metrics(labels, scores, predictions, class_names, args.threshold)


if __name__ == '__main__':
    main()
