from __future__ import annotations

import argparse
import os
import random
from collections import Counter
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.optim import AdamW
from torch.optim.lr_scheduler import ReduceLROnPlateau

from dataset import load_datasets, load_split
from model import ARCHITECTURE, IMAGE_MEAN, IMAGE_SIZE, IMAGE_STD, build_model


def _run_epoch(
    model: nn.Module,
    loader,
    loss_function: nn.Module,
    device: torch.device,
    optimizer: torch.optim.Optimizer | None = None,
) -> tuple[float, float]:
    training = optimizer is not None
    model.train(training)
    loss_sum = 0.0
    correct = 0
    total = 0

    for images, labels in loader:
        images = images.to(device)
        labels = labels.to(device=device, dtype=torch.float32).view(-1, 1)
        if training:
            optimizer.zero_grad(set_to_none=True)
        with torch.set_grad_enabled(training):
            logits = model(images)
            loss = loss_function(logits, labels)
            if training:
                loss.backward()
                optimizer.step()

        batch_size = int(labels.shape[0])
        loss_sum += float(loss.item()) * batch_size
        predictions = (torch.sigmoid(logits.detach()) >= 0.5).to(labels.dtype)
        correct += int((predictions == labels).sum().item())
        total += batch_size

    if total == 0:
        raise ValueError('The data loader produced no images.')
    return loss_sum / total, correct / total


def _save_checkpoint(
    path: Path,
    model: nn.Module,
    class_names: tuple[str, ...],
    class_to_idx: dict[str, int],
    epoch: int,
    validation_loss: float,
) -> None:
    temporary_path = path.with_suffix(path.suffix + '.tmp')
    torch.save(
        {
            'architecture': ARCHITECTURE,
            'state_dict': model.state_dict(),
            'class_names': list(class_names),
            'class_to_idx': class_to_idx,
            'image_size': IMAGE_SIZE,
            'image_mean': list(IMAGE_MEAN),
            'image_std': list(IMAGE_STD),
            'positive_class': class_names[1],
            'best_epoch': epoch,
            'validation_loss': validation_loss,
            'threshold': 0.5,
        },
        temporary_path,
    )
    temporary_path.replace(path)


def main() -> None:
    parser = argparse.ArgumentParser(
        description='Train an EthioGuard binary image classifier with PyTorch.'
    )
    parser.add_argument('--data-dir', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--epochs', type=int, default=30)
    parser.add_argument('--batch-size', type=int, default=16)
    parser.add_argument('--learning-rate', type=float, default=2e-4)
    parser.add_argument('--patience', type=int, default=5)
    parser.add_argument('--cpu-threads', type=int, default=4)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--no-pretrained', action='store_true')
    parser.add_argument('--skip-test', action='store_true')
    args = parser.parse_args()
    if args.epochs < 1 or args.batch_size < 1 or args.patience < 1:
        raise SystemExit('--epochs, --batch-size, and --patience must be positive.')

    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    thread_count = max(1, min(args.cpu_threads, os.cpu_count() or 1))
    torch.set_num_threads(thread_count)
    device = torch.device('cpu')

    print(f'Loading images from {args.data_dir} on CPU ({thread_count} threads)...', flush=True)
    train_loader, validation_loader, class_names = load_datasets(
        args.data_dir, args.batch_size, seed=args.seed
    )
    train_dataset = train_loader.dataset
    class_to_idx = dict(train_dataset.class_to_idx)
    counts = Counter(train_dataset.targets)
    negative_count = counts.get(0, 0)
    positive_count = counts.get(1, 0)
    if negative_count == 0 or positive_count == 0:
        raise ValueError(f'Both classes must have training images; counts={dict(counts)}.')
    positive_weight = torch.tensor(
        [negative_count / positive_count], dtype=torch.float32, device=device
    )
    loss_function = nn.BCEWithLogitsLoss(pos_weight=positive_weight)

    print(f'class_names={list(class_names)}', flush=True)
    print(f'train_counts={dict(zip(class_names, (negative_count, positive_count)))}', flush=True)
    print('Building MobileNetV3 Small...', flush=True)
    model = build_model(pretrained=not args.no_pretrained).to(device)
    optimizer = AdamW(model.parameters(), lr=args.learning_rate, weight_decay=1e-4)
    scheduler = ReduceLROnPlateau(
        optimizer, mode='min', factor=0.25, patience=2, min_lr=1e-6
    )

    output_path = Path(args.output)
    if output_path.suffix.lower() not in {'.pth', '.pt'}:
        raise SystemExit('Training output must use the .pth or .pt format.')
    output_path.parent.mkdir(parents=True, exist_ok=True)
    best_validation_loss = float('inf')
    best_epoch = 0
    epochs_without_improvement = 0

    for epoch in range(1, args.epochs + 1):
        train_loss, train_accuracy = _run_epoch(
            model, train_loader, loss_function, device, optimizer
        )
        validation_loss, validation_accuracy = _run_epoch(
            model, validation_loader, loss_function, device
        )
        scheduler.step(validation_loss)
        learning_rate = optimizer.param_groups[0]['lr']
        print(
            f'epoch={epoch}/{args.epochs} lr={learning_rate:.2e} '
            f'train_loss={train_loss:.4f} train_accuracy={train_accuracy:.4f} '
            f'val_loss={validation_loss:.4f} val_accuracy={validation_accuracy:.4f}',
            flush=True,
        )

        if validation_loss < best_validation_loss - 1e-4:
            best_validation_loss = validation_loss
            best_epoch = epoch
            epochs_without_improvement = 0
            _save_checkpoint(
                output_path,
                model,
                class_names,
                class_to_idx,
                epoch,
                validation_loss,
            )
        else:
            epochs_without_improvement += 1
            if epochs_without_improvement >= args.patience:
                print(f'Early stopping at epoch {epoch}; best epoch was {best_epoch}.', flush=True)
                break

    if best_epoch == 0:
        raise RuntimeError('Training did not produce a checkpoint.')
    print(f'Saved best checkpoint to {output_path} (epoch {best_epoch}).', flush=True)

    if not args.skip_test:
        test_dir = Path(args.data_dir) / 'test'
        if test_dir.is_dir():
            from evaluate import collect_predictions, print_metrics
            from model import load_checkpoint

            test_loader, test_classes = load_split(
                args.data_dir, 'test', args.batch_size, shuffle=False
            )
            if test_classes != class_names:
                raise ValueError('Test class names do not match training classes.')
            best_model, _ = load_checkpoint(output_path, device)
            labels, scores = collect_predictions(best_model, test_loader, device)
            print('Held-out test metrics:')
            print_metrics(labels, scores, (scores >= 0.5).astype(np.int64), class_names, 0.5)


if __name__ == '__main__':
    main()
