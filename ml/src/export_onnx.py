from __future__ import annotations

import argparse
from pathlib import Path

import torch
from torch import nn

from model import IMAGE_SIZE, load_checkpoint


class ProbabilityModel(nn.Module):
    def __init__(self, classifier: nn.Module) -> None:
        super().__init__()
        self.classifier = classifier

    def forward(self, images: torch.Tensor) -> torch.Tensor:
        return torch.sigmoid(self.classifier(images))


def export_checkpoint(checkpoint_path: str | Path, output_path: str | Path) -> Path:
    model, _ = load_checkpoint(checkpoint_path, 'cpu')
    export_model = ProbabilityModel(model).eval()
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    sample = torch.zeros((1, 3, IMAGE_SIZE, IMAGE_SIZE), dtype=torch.float32)
    torch.onnx.export(
        export_model,
        (sample,),
        str(destination),
        input_names=['image'],
        output_names=['probability'],
        dynamic_axes={
            'image': {0: 'batch'},
            'probability': {0: 'batch'},
        },
        opset_version=18,
        dynamo=False,
    )
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(
        description='Export a PyTorch checkpoint to ONNX for mobile CPU inference.'
    )
    parser.add_argument('--model', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    output_path = export_checkpoint(args.model, args.output)
    print(f'ONNX model saved to {output_path.resolve()}')


if __name__ == '__main__':
    main()
