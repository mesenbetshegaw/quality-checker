# PyTorch model workflow

EthioGuard trains the Birr and food classifiers with PyTorch and TorchVision. Training and the FastAPI prediction endpoint run on CPU. The Android app runs exported ONNX models locally through ONNX Runtime; browser scans use the existing API.

## Environment

The project uses Python 3.10. Create or update the Conda environment and install the CPU-only packages:

```powershell
conda env update -n quality-checker -f environment.yml --prune
conda activate quality-checker
python -m pip install -r ml/requirements.txt
```

`backend/requirements.txt` pins PyTorch 2.14 and TorchVision 0.29 for Python 3.10, and selects the CPU wheel index. OpenCV is used to decode uploaded images in the API.

## Prepare the datasets

Raw source images stay in `ml/data/birr` and `ml/data/food`. Preparation decodes by file content, excludes unreadable or undersized files and exact duplicates, records every decision in `manifest.csv`, and creates deterministic train/validation/test splits.

The Birr source was visually reviewed. The exclusion list records obvious non-note images, specimen notes, blank placeholders, annotation sheets, and a screenshot with a printed model verdict. Review the manifest before training:

```powershell
python ml/src/prepare_dataset.py --source-dir ml/data/birr --output-dir ml/data/processed_pytorch/birr --classes counterfeit genuine --exclude-list ml/data/birr_exclusions.csv
```

The existing food split at `ml/data/processed/food` matches the current source manifest: 1,460 files scanned, 1,047 distinct readable images, with 340 images per class for training and 105 per class for testing. It is reused for PyTorch training rather than copied again.

## Train and evaluate

The trainer uses MobileNetV3 Small, pretrained TorchVision weights, weighted binary cross-entropy, CPU DataLoaders, early stopping, and a learning-rate scheduler. It saves the best validation checkpoint as a PyTorch state dictionary:

```powershell
python ml/src/train.py --data-dir ml/data/processed_pytorch/birr --output ml/exports/retrained/birr_model.pth --epochs 30
python ml/src/train.py --data-dir ml/data/processed/food --output ml/exports/retrained/food_model.pth --epochs 30

python ml/src/evaluate.py --model ml/exports/retrained/birr_model.pth --data-dir ml/data/processed_pytorch/birr --split test
python ml/src/evaluate.py --model ml/exports/retrained/food_model.pth --data-dir ml/data/processed/food --split test
```

Scores are probabilities of the second alphabetically ordered class (`genuine` or `good`). The evaluator reports the confusion matrix, precision, recall, F1, and accuracy.

## Export and verify mobile models

Export each PyTorch checkpoint to ONNX, then compare ONNX Runtime CPU scores with PyTorch on the held-out split:

```powershell
python ml/src/validate_and_convert.py --model ml/exports/retrained/birr_model.pth --data-dir ml/data/processed_pytorch/birr --output mobile/assets/models/birr_model.onnx --split test
python ml/src/validate_and_convert.py --model ml/exports/retrained/food_model.pth --data-dir ml/data/processed/food --output mobile/assets/models/food_model.onnx --split test
```

Or export both models after training:

```powershell
python ml/src/convert_models.py
```

The FastAPI service loads the `.pth` checkpoints. Android loads the `.onnx` files from Flutter assets and performs inference offline. Browser scans send images to the PyTorch API.

## Weight migration and limitations

The saved TensorFlow models use a MobileNetV2 backbone with a Keras binary head. The new model uses TorchVision MobileNetV3 Small; their layer layouts and feature dimensions do not match, so those tensors cannot be loaded directly into the new network. The PyTorch model is retrained from TorchVision ImageNet weights.

The Birr folder has whole-note labels, not signature-region annotations or independently verified NBE signature references. This model can classify the dataset's labels; it cannot prove that a note is genuine or authenticate a signature. Use independently verified notes and capture both the correct face and security marks before relying on field performance.
