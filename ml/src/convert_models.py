from __future__ import annotations

import argparse
from pathlib import Path

from export_onnx import export_checkpoint
from model import load_checkpoint


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CHECKPOINT_DIR = PROJECT_ROOT / 'ml' / 'exports' / 'retrained'
MOBILE_MODEL_DIR = PROJECT_ROOT / 'mobile' / 'assets' / 'models'


def main() -> None:
    parser = argparse.ArgumentParser(
        description='Export trained PyTorch Birr and food checkpoints to ONNX.'
    )
    parser.add_argument('model_names', nargs='*', choices=('birr', 'food'))
    parser.add_argument('--birr-model', type=Path)
    parser.add_argument('--food-model', type=Path)
    parser.add_argument('--output-dir', type=Path, default=MOBILE_MODEL_DIR)
    args = parser.parse_args()

    model_names = args.model_names or ['birr', 'food']
    supplied_paths = {'birr': args.birr_model, 'food': args.food_model}
    for name in model_names:
        checkpoint_path = supplied_paths[name] or CHECKPOINT_DIR / f'{name}_model.pth'
        if not checkpoint_path.is_file():
            raise SystemExit(
                f'No PyTorch {name} checkpoint was found at {checkpoint_path}. Train it first.'
            )
        try:
            load_checkpoint(checkpoint_path, 'cpu')
        except (OSError, RuntimeError, ValueError, KeyError) as error:
            raise SystemExit(f'Invalid PyTorch checkpoint {checkpoint_path}: {error}') from error

        output_path = args.output_dir / f'{name}_model.onnx'
        export_checkpoint(checkpoint_path, output_path)
        print(f'{name} model exported to {output_path.resolve()}')


if __name__ == '__main__':
    main()
