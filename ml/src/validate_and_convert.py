from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import onnxruntime as ort
import torch

from dataset import load_split
from evaluate import collect_predictions, print_metrics
from export_onnx import export_checkpoint
from model import load_checkpoint


def _onnx_predictions(model_path: Path, loader) -> np.ndarray:
    session = ort.InferenceSession(
        str(model_path), providers=['CPUExecutionProvider']
    )
    input_name = session.get_inputs()[0].name
    scores: list[np.ndarray] = []
    for images, _ in loader:
        result = session.run(None, {input_name: images.numpy()})[0]
        scores.append(np.asarray(result, dtype=np.float32).reshape(-1))
    if not scores:
        raise ValueError('The selected dataset split contains no images.')
    return np.concatenate(scores)


def main() -> None:
    parser = argparse.ArgumentParser(
        description='Evaluate a PyTorch checkpoint and verify its ONNX export.'
    )
    parser.add_argument('--model', required=True, type=Path)
    parser.add_argument('--data-dir', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--split', choices=('val', 'test'), default='test')
    parser.add_argument('--batch-size', type=int, default=16)
    parser.add_argument('--threshold', type=float, default=0.5)
    args = parser.parse_args()
    if not 0 < args.threshold < 1:
        raise SystemExit('--threshold must be between 0 and 1.')

    model, checkpoint = load_checkpoint(args.model, 'cpu')
    loader, class_names = load_split(
        args.data_dir, args.split, args.batch_size, shuffle=False
    )
    if list(class_names) != checkpoint['class_names']:
        raise ValueError('Checkpoint classes do not match the selected dataset.')

    labels, torch_scores = collect_predictions(model, loader, torch.device('cpu'))
    print('PyTorch checkpoint metrics:')
    print_metrics(
        labels,
        torch_scores,
        (torch_scores >= args.threshold).astype(np.int64),
        class_names,
        args.threshold,
    )

    export_path = export_checkpoint(args.model, args.output)
    onnx_scores = _onnx_predictions(export_path, loader)
    max_difference = float(np.max(np.abs(torch_scores - onnx_scores)))
    print(f'Maximum PyTorch/ONNX score difference: {max_difference:.8f}')
    if not np.allclose(torch_scores, onnx_scores, rtol=1e-4, atol=1e-5):
        raise SystemExit('ONNX predictions do not match the PyTorch checkpoint.')
    print('ONNX Runtime metrics:')
    print_metrics(
        labels,
        onnx_scores,
        (onnx_scores >= args.threshold).astype(np.int64),
        class_names,
        args.threshold,
    )
    print(f'ONNX export saved to {export_path.resolve()}')


if __name__ == '__main__':
    main()
