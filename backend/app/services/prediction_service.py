from __future__ import annotations

import base64
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import torch

from app.config import MODEL_DIR

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.src.model import IMAGE_MEAN, IMAGE_SIZE, IMAGE_STD, load_checkpoint

MODEL_FILES = {
    'birr': 'birr_model.pth',
    'food': 'food_model.pth',
}
EXPECTED_CLASSES = {
    'birr': ('counterfeit', 'genuine'),
    'food': ('bad', 'good'),
}
torch.set_num_threads(max(1, min(4, torch.get_num_threads())))


@lru_cache(maxsize=2)
def _load_model(mode: str) -> tuple[torch.nn.Module, tuple[str, ...]]:
    if mode not in MODEL_FILES:
        raise ValueError('Mode must be "birr" or "food".')

    model_path = MODEL_DIR / MODEL_FILES[mode]
    if not model_path.is_file():
        raise RuntimeError(f'The {mode} PyTorch model was not found at {model_path}.')

    model, checkpoint = load_checkpoint(model_path, 'cpu')
    classes = tuple(checkpoint['class_names'])
    if classes != EXPECTED_CLASSES[mode]:
        raise RuntimeError(
            f'The {mode} model has unexpected class names: {classes}.'
        )
    return model, classes


def predict_image(mode: str, image_bytes: bytes) -> float:
    if mode not in MODEL_FILES:
        raise ValueError('Mode must be "birr" or "food".')
    input_tensor = _prepare_tensor(_decode_image(image_bytes))
    model, _ = _load_model(mode)
    with torch.inference_mode():
        logits = model(input_tensor).reshape(-1)
        score = float(torch.sigmoid(logits)[0].item())
    return min(1.0, max(0.0, score))


def _decode_image(image_bytes: bytes) -> np.ndarray:
    if not image_bytes:
        raise ValueError('Choose a non-empty image file.')

    encoded = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError('The selected file is not a readable image.')
    return image


def _prepare_tensor(image: np.ndarray) -> torch.Tensor:
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    resized = cv2.resize(
        rgb, (IMAGE_SIZE, IMAGE_SIZE), interpolation=cv2.INTER_LINEAR
    )
    pixels = resized.astype(np.float32) / 255.0
    pixels = (pixels - np.asarray(IMAGE_MEAN, dtype=np.float32)) / np.asarray(
        IMAGE_STD, dtype=np.float32
    )
    return torch.from_numpy(
        np.ascontiguousarray(pixels.transpose(2, 0, 1))
    ).unsqueeze(0)


def _region_name(row: int, column: int, grid_size: int) -> str:
    vertical = (
        'upper' if row < grid_size // 3
        else 'lower' if row >= (2 * grid_size) // 3
        else 'middle'
    )
    horizontal = (
        'left' if column < grid_size // 3
        else 'right' if column >= (2 * grid_size) // 3
        else 'center'
    )
    return f'{vertical} {horizontal}'


def _image_diagnostics(image: np.ndarray) -> dict[str, Any]:
    height, width = image.shape[:2]
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 80, 160)
    laplacian = cv2.Laplacian(gray, cv2.CV_32F)
    channels = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    channel_means = channels.mean(axis=(0, 1))
    channel_stds = channels.std(axis=(0, 1))
    channel_histograms = [
        np.histogram(channel, bins=8, range=(0, 256))[0].astype(np.float64)
        for channel in cv2.split(channels)
    ]
    histogram_totals = [histogram.sum() for histogram in channel_histograms]
    normalized_histograms = [
        (histogram / total).round(4).tolist()
        for histogram, total in zip(channel_histograms, histogram_totals)
    ]

    grid_size = 4
    cells: list[dict[str, Any]] = []
    cell_height = max(1, height // grid_size)
    cell_width = max(1, width // grid_size)
    for row in range(grid_size):
        for column in range(grid_size):
            y0, x0 = row * cell_height, column * cell_width
            y1 = height if row == grid_size - 1 else (row + 1) * cell_height
            x1 = width if column == grid_size - 1 else (column + 1) * cell_width
            cell_edges = edges[y0:y1, x0:x1]
            cell_laplacian = laplacian[y0:y1, x0:x1]
            cells.append({
                'row': row,
                'column': column,
                'texture_variance': float(cell_laplacian.var()),
                'edge_density': float(np.count_nonzero(cell_edges) / cell_edges.size),
            })

    texture_values = np.asarray(
        [cell['texture_variance'] for cell in cells], dtype=np.float32
    )
    edge_values = np.asarray(
        [cell['edge_density'] for cell in cells], dtype=np.float32
    )
    texture_median = float(np.median(texture_values))
    edge_median = float(np.median(edge_values))
    for cell in cells:
        texture_delta = abs(cell['texture_variance'] - texture_median) / (
            texture_median + 1.0
        )
        edge_delta = abs(cell['edge_density'] - edge_median) / (
            edge_median + 0.01
        )
        cell['anomaly_score'] = float(min(1.0, max(texture_delta, edge_delta) / 4))

    unusual_cells = [
        cell
        for cell in sorted(
            cells, key=lambda cell: cell['anomaly_score'], reverse=True
        )[:3]
        if cell['anomaly_score'] >= 0.08
    ]
    anomaly_regions = [
        {
            'name': _region_name(cell['row'], cell['column'], grid_size),
            'x': round(cell['column'] / grid_size, 3),
            'y': round(cell['row'] / grid_size, 3),
            'width': round(1 / grid_size, 3),
            'height': round(1 / grid_size, 3),
            'score': round(cell['anomaly_score'], 3),
            'basis': 'texture and edge-density difference from other image tiles',
        }
        for cell in unusual_cells
    ]

    return {
        'image_quality': {
            'width': width,
            'height': height,
            'high_resolution_input': min(width, height) >= 1024,
            'sharpness_laplacian_variance': round(float(laplacian.var()), 2),
            'edge_density': round(float(np.count_nonzero(edges) / edges.size), 4),
            'rgb_mean': [round(float(value), 1) for value in channel_means],
            'rgb_standard_deviation': [
                round(float(value), 1) for value in channel_stds
            ],
            'rgb_histogram_8_bin': normalized_histograms,
        },
        'visual_evidence': [
            f'Analyzed the original {width} x {height} image before model resizing.',
            (
                'Image detail is sufficient for broad visual analysis.'
                if min(width, height) >= 1024
                else 'Image resolution is limited for fine micro-print inspection.'
            ),
            (
                f'Global edge density is {np.count_nonzero(edges) / edges.size:.3f}; '
                f'global texture variance is {laplacian.var():.1f}.'
            ),
            (
                'RGB channel statistics were measured from the captured image; '
                'lighting and camera white balance can change these values.'
            ),
            (
                'Tile anomalies indicate visual differences within this image, '
                'not proof of a counterfeit printing defect.'
                if anomaly_regions
                else 'No strong tile-level texture/edge difference was surfaced; this does not establish authenticity.'
            ),
        ],
        'anomaly_regions': anomaly_regions,
    }


def _gradcam(
    model: torch.nn.Module, input_tensor: torch.Tensor, score: float
) -> tuple[str, list[dict[str, Any]]]:
    target_layer = model.features[-1]
    activations: list[torch.Tensor] = []

    def capture_activation(
        _module: torch.nn.Module,
        _inputs: tuple[Any, ...],
        output: torch.Tensor,
    ) -> None:
        activations.append(output)

    hook = target_layer.register_forward_hook(capture_activation)
    try:
        with torch.enable_grad():
            logits = model(input_tensor).reshape(-1)
            target = logits[0] if score >= 0.5 else -logits[0]
            if not activations:
                raise RuntimeError('Grad-CAM activations were not produced by the model.')
            gradient = torch.autograd.grad(target, activations[0])[0][0]
        activation = activations[0].detach()[0]
        gradient = gradient.detach()
        weights = gradient.mean(dim=(1, 2), keepdim=True)
        heatmap = torch.relu((weights * activation).sum(dim=0))
        heatmap = heatmap / (heatmap.max() + 1e-8)
        heatmap_array = heatmap.cpu().numpy()
        heatmap_array = cv2.resize(
            heatmap_array, (IMAGE_SIZE, IMAGE_SIZE), interpolation=cv2.INTER_CUBIC
        )
        heatmap_array = np.clip(heatmap_array, 0, 1)

        original = input_tensor.detach()[0].permute(1, 2, 0).cpu().numpy()
        original = np.clip(
            original * np.asarray(IMAGE_STD) + np.asarray(IMAGE_MEAN), 0, 1
        )
        original = (original * 255).astype(np.uint8)
        color_map = cv2.applyColorMap(
            (heatmap_array * 255).astype(np.uint8), cv2.COLORMAP_JET
        )
        overlay = cv2.addWeighted(
            cv2.cvtColor(original, cv2.COLOR_RGB2BGR), 0.58, color_map, 0.42, 0
        )
        encoded, buffer = cv2.imencode(
            '.jpg', overlay, [cv2.IMWRITE_JPEG_QUALITY, 78]
        )
        if not encoded:
            raise RuntimeError('The Grad-CAM visualization could not be encoded.')

        grid_size = 4
        region_scores: list[tuple[float, int, int]] = []
        heat_height, heat_width = heatmap_array.shape
        for row in range(grid_size):
            for column in range(grid_size):
                y0, x0 = row * heat_height // grid_size, column * heat_width // grid_size
                y1 = (row + 1) * heat_height // grid_size
                x1 = (column + 1) * heat_width // grid_size
                region_scores.append(
                    (float(heatmap_array[y0:y1, x0:x1].mean()), row, column)
                )
        top_regions = sorted(region_scores, reverse=True)[:4]
        influential_regions = [
            {
                'name': _region_name(row, column, grid_size),
                'x': round(column / grid_size, 3),
                'y': round(row / grid_size, 3),
                'width': round(1 / grid_size, 3),
                'height': round(1 / grid_size, 3),
                'intensity': round(intensity, 3),
            }
            for intensity, row, column in top_regions
        ]
        return base64.b64encode(buffer).decode('ascii'), influential_regions
    finally:
        hook.remove()


def _security_feature_review(
    image_quality: dict[str, Any],
) -> list[dict[str, str]]:
    return [
        {
            'name': 'Governor / National Bank signature',
            'status': 'not_verified',
            'detail': 'No denomination-specific, registered genuine signature reference is available for comparison.',
        },
        {
            'name': 'Signature stroke thickness',
            'status': 'not_verified',
            'detail': 'The signature has not been localized or segmented; stroke width cannot be measured independently.',
        },
        {
            'name': 'Signature shape consistency',
            'status': 'not_verified',
            'detail': 'Signature-shape comparison requires aligned reference notes and denomination/series identification.',
        },
        {
            'name': 'Letter spacing',
            'status': 'not_verified',
            'detail': 'No OCR or text-region alignment is performed for signature lettering.',
        },
        {
            'name': 'Signature position on the note',
            'status': 'not_verified',
            'detail': 'The note is not detected, oriented, or registered to a denomination-specific layout.',
        },
        {
            'name': 'Print quality around the signature',
            'status': 'partially_observed',
            'detail': f"Global sharpness was measured (Laplacian variance {image_quality['sharpness_laplacian_variance']}); the signature area is not localized.",
        },
        {
            'name': 'Micro-printing near the signature',
            'status': 'not_verified',
            'detail': 'Microprint requires a close, focused macro capture and a genuine-note reference; this scan cannot authenticate it.',
        },
        {
            'name': 'Security thread alignment',
            'status': 'not_verified',
            'detail': 'Thread position and continuity are not checked against the note series or denomination.',
        },
        {
            'name': 'Watermark region',
            'status': 'not_verified',
            'detail': 'A normal reflected-light image cannot verify watermark transmission or its denomination-specific appearance.',
        },
        {
            'name': 'Serial number patterns',
            'status': 'not_verified',
            'detail': 'Serial numbers are not OCR-read or compared with an authorized issuance/reference pattern.',
        },
        {
            'name': 'Serial number alignment',
            'status': 'not_verified',
            'detail': 'Serial-number localization and baseline comparison are not implemented.',
        },
        {
            'name': 'Ink color consistency',
            'status': 'partially_observed',
            'detail': 'Global RGB distribution was measured, but no calibrated reference, illumination correction, or ink-region localization is available.',
        },
        {
            'name': 'Fine paper texture',
            'status': 'partially_observed',
            'detail': 'Image-level texture variation is measured; camera resolution, focus, compression, and paper substrate are not controlled.',
        },
        {
            'name': 'Border printing quality',
            'status': 'partially_observed',
            'detail': 'Global edge density and within-image tile differences are measured; note borders are not detected or compared to a reference.',
        },
        {
            'name': 'Edge printing quality',
            'status': 'partially_observed',
            'detail': 'Global edge density is measured; note edges and intended print boundaries are not registered.',
        },
        {
            'name': 'Hidden printing defects',
            'status': 'candidate_anomalies_only',
            'detail': 'The anomaly map highlights tiles with different texture/edge statistics; this is not a trained or validated counterfeit-defect detector.',
        },
    ]


def analyze_image(mode: str, image_bytes: bytes) -> dict[str, Any]:
    if mode not in MODEL_FILES:
        raise ValueError('Mode must be "birr" or "food".')
    image = _decode_image(image_bytes)
    input_tensor = _prepare_tensor(image)
    model, _ = _load_model(mode)
    with torch.enable_grad():
        logits = model(input_tensor).reshape(-1)
        score = float(torch.sigmoid(logits)[0].item())
    score = min(1.0, max(0.0, score))

    diagnostics = _image_diagnostics(image)
    heatmap, influential_regions = _gradcam(model, input_tensor, score)
    label = (
        'genuine' if score >= 0.5 else 'counterfeit'
    ) if mode == 'birr' else ('good' if score >= 0.5 else 'spoiled')
    confidence = max(score, 1 - score)
    explanation = (
        f'The image classifier selected {label} with an uncalibrated model '
        f'confidence of {confidence:.1%}. Grad-CAM highlights image regions '
        'that most influenced this model output. Image texture, color, and '
        'edge measurements are descriptive signals, not independent proof of '
        'authenticity. Signature, watermark, thread, microprint, and serial '
        'checks are not verified without registered reference data.'
        if mode == 'birr'
        else (
            f'The image classifier selected {label} with an uncalibrated model '
            f'confidence of {confidence:.1%}. Grad-CAM highlights image regions '
            'that most influenced this model output.'
        )
    )

    result: dict[str, Any] = {
        'mode': mode,
        'score': score,
        'confidence': confidence,
        'label': label,
        'explanation': explanation,
        'image_quality': diagnostics['image_quality'],
        'visual_evidence': diagnostics['visual_evidence'],
        'anomaly_regions': diagnostics['anomaly_regions'],
        'influential_regions': influential_regions,
        'gradcam_image': f'data:image/jpeg;base64,{heatmap}',
        'limitations': [
            'Confidence is the classifier output, not a calibrated probability of authenticity.',
            'Grad-CAM explains model attention and must not be interpreted as proof or a specific feature detector.',
            'Image capture conditions (focus, lighting, angle, compression, and wear) can change the measurements.',
        ],
    }
    if mode == 'birr':
        result['security_features'] = _security_feature_review(
            diagnostics['image_quality']
        )
    return result
