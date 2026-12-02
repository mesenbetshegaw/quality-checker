import unittest
from unittest.mock import patch

import cv2
import numpy as np
import torch
from torch import nn

from app.services import prediction_service


class TinyClassifier(nn.Module):
    def __init__(self) -> None:
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv2d(3, 4, kernel_size=3, padding=1),
            nn.ReLU(),
        )
        self.pool = nn.AdaptiveAvgPool2d(1)
        self.classifier = nn.Linear(4, 1)

    def forward(self, image: torch.Tensor) -> torch.Tensor:
        features = self.features(image)
        return self.classifier(self.pool(features).flatten(1))


class PredictionServiceTests(unittest.TestCase):
    def test_analysis_returns_gradcam_measurements_and_security_review(self) -> None:
        image = np.zeros((1280, 1280, 3), dtype=np.uint8)
        image[:, :640] = (20, 130, 220)
        image[320:960, 320:960] = (200, 200, 200)
        encoded, image_bytes = cv2.imencode('.png', image)
        self.assertTrue(encoded)

        model = TinyClassifier().eval()
        with patch.object(
            prediction_service,
            '_load_model',
            return_value=(model, ('counterfeit', 'genuine')),
        ):
            result = prediction_service.analyze_image('birr', image_bytes.tobytes())

        self.assertGreaterEqual(result['confidence'], 0.5)
        self.assertTrue(result['image_quality']['high_resolution_input'])
        self.assertEqual(len(result['image_quality']['rgb_histogram_8_bin']), 3)
        self.assertTrue(
            result['gradcam_image'].startswith('data:image/jpeg;base64,')
        )
        self.assertTrue(result['influential_regions'])
        self.assertEqual(len(result['security_features']), 16)
        self.assertTrue(
            any(
                feature['status'] == 'not_verified'
                for feature in result['security_features']
            )
        )

    def test_empty_image_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, 'non-empty'):
            prediction_service.analyze_image('birr', b'')


if __name__ == '__main__':
    unittest.main()
