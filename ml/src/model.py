from __future__ import annotations

from pathlib import Path
from typing import Any

import torch
from torch import nn
from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small

IMAGE_SIZE = 224
IMAGE_MEAN = (0.485, 0.456, 0.406)
IMAGE_STD = (0.229, 0.224, 0.225)
ARCHITECTURE = 'mobilenet_v3_small'


def build_model(pretrained: bool = True) -> nn.Module:
    """Build the CPU-friendly binary classifier used for Birr and food."""
    weights = MobileNet_V3_Small_Weights.DEFAULT if pretrained else None
    model = mobilenet_v3_small(weights=weights)
    final_layer = model.classifier[-1]
    if not isinstance(final_layer, nn.Linear):
        raise TypeError('MobileNetV3Small classifier has an unexpected final layer.')
    model.classifier[-1] = nn.Linear(final_layer.in_features, 1)
    return model


def load_checkpoint(
    checkpoint_path: str | Path, device: torch.device | str = 'cpu'
) -> tuple[nn.Module, dict[str, Any]]:
    checkpoint = torch.load(checkpoint_path, map_location=device, weights_only=True)
    if checkpoint.get('architecture') != ARCHITECTURE:
        raise ValueError(
            f"Unsupported checkpoint architecture: {checkpoint.get('architecture')!r}."
        )
    model = build_model(pretrained=False)
    model.load_state_dict(checkpoint['state_dict'])
    model.to(device)
    model.eval()
    return model, checkpoint
