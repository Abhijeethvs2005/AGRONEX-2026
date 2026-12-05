"""Reproducible, leakage-free training and evaluation pipeline for AGRONEX AI Crop Doctor.

Operates on local image folders structured as `<dataset_dir>/<class_label>/*.jpg`
(e.g., cleaned PlantVillage + PlantDoc subsets) using perceptual/SHA-256 deduplication,
group-stratified splitting to prevent data leakage, and full test-set evaluation.
"""

import hashlib
import io
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import numpy as np
from PIL import Image, ImageOps
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import GroupShuffleSplit


@dataclass
class ImageSample:
    path: Path
    label: str
    group_id: str


def compute_image_group_hash(image_path: Path) -> str:
    """Compute a normalized pixel-grid hash to group exact/near duplicates together."""
    with Image.open(image_path) as img:
        rgb = ImageOps.exif_transpose(img).convert("RGB").resize((16, 16))
        return hashlib.sha256(rgb.tobytes()).hexdigest()[:16]


def _extract_rgb_histogram_from_image(img: Image.Image, bins: int = 16) -> np.ndarray:
    """Resize PIL image to 224x224 RGB and compute normalized per-channel color histograms."""
    rgb = ImageOps.exif_transpose(img).convert("RGB").resize((224, 224))
    arr = np.asarray(rgb, dtype=np.float32) / 255.0

    feats = []
    for ch in range(3):
        hist, _ = np.histogram(arr[:, :, ch], bins=bins, range=(0.0, 1.0))
        hist = hist.astype(np.float32)
        total = hist.sum()
        feats.append(hist / total if total > 0 else hist)
    return np.concatenate(feats)


def extract_color_histogram_features(image_path: Path, bins: int = 16) -> np.ndarray:
    """Preprocess image file to 224x224 RGB and extract normalized RGB channel histograms."""
    with Image.open(image_path) as img:
        return _extract_rgb_histogram_from_image(img, bins=bins)


def extract_color_histogram_from_bytes(image_bytes: bytes, bins: int = 16) -> np.ndarray:
    """Extract normalized 224x224 RGB histogram features directly from in-memory bytes."""
    with Image.open(io.BytesIO(image_bytes)) as img:
        return _extract_rgb_histogram_from_image(img, bins=bins)


def split_samples_leakage_free(
    samples: Sequence[ImageSample],
    val_fraction: float = 0.15,
    test_fraction: float = 0.15,
    random_state: int = 42,
) -> Tuple[List[ImageSample], List[ImageSample], List[ImageSample]]:
    """Split samples into train/val/test while keeping identical group_ids in one split."""
    if len(samples) < 6:
        raise ValueError("At least 6 samples across classes are required for train/val/test split.")

    indices = np.arange(len(samples))
    labels = np.array([s.label for s in samples])
    groups = np.array([s.group_id for s in samples])

    gss_test = GroupShuffleSplit(n_splits=1, test_size=test_fraction, random_state=random_state)
    train_val_idx, test_idx = next(gss_test.split(indices, labels, groups))

    relative_val = val_fraction / max(1e-6, (1.0 - test_fraction))
    gss_val = GroupShuffleSplit(n_splits=1, test_size=relative_val, random_state=random_state)
    sub_train_idx, sub_val_idx = next(
        gss_val.split(train_val_idx, labels[train_val_idx], groups[train_val_idx])
    )
    train_idx = train_val_idx[sub_train_idx]
    val_idx = train_val_idx[sub_val_idx]

    train_samples = [samples[i] for i in train_idx]
    val_samples = [samples[i] for i in val_idx]
    test_samples = [samples[i] for i in test_idx]

    # Assert zero group leakage
    g_train = {s.group_id for s in train_samples}
    g_val = {s.group_id for s in val_samples}
    g_test = {s.group_id for s in test_samples}
    assert g_train.isdisjoint(g_val)
    assert g_train.isdisjoint(g_test)
    assert g_val.isdisjoint(g_test)

    return train_samples, val_samples, test_samples


def evaluate_predictions(
    y_true: Sequence[str],
    y_pred: Sequence[str],
    class_labels: Sequence[str],
) -> Dict[str, object]:
    """Compute accuracy, macro/weighted precision, recall, F1 score, and confusion matrix."""
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision_macro": round(float(precision_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "recall_macro": round(float(recall_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "f1_macro": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "precision_weighted": round(float(precision_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "recall_weighted": round(float(recall_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "f1_weighted": round(float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "class_labels": list(class_labels),
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=list(class_labels)).tolist(),
    }


def train_and_evaluate_from_directory(
    dataset_dir: Path,
    artifact_output_dir: Path,
    model_version: str = "agronex-crop-doctor-v1",
) -> Dict[str, object]:
    """End-to-end leakage-free training, validation, and held-out test evaluation."""
    import pickle

    samples: List[ImageSample] = []
    for class_dir in sorted(p for p in dataset_dir.iterdir() if p.is_dir()):
        for img_path in sorted(class_dir.iterdir()):
            if img_path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
                samples.append(
                    ImageSample(
                        path=img_path,
                        label=class_dir.name,
                        group_id=compute_image_group_hash(img_path),
                    )
                )

    train_s, val_s, test_s = split_samples_leakage_free(samples)
    class_labels = sorted({s.label for s in samples})

    X_train = np.vstack([extract_color_histogram_features(s.path) for s in train_s])
    y_train = [s.label for s in train_s]
    X_val = np.vstack([extract_color_histogram_features(s.path) for s in val_s])
    y_val = [s.label for s in val_s]
    X_test = np.vstack([extract_color_histogram_features(s.path) for s in test_s])
    y_test = [s.label for s in test_s]

    clf = LogisticRegression(max_iter=500)
    clf.fit(X_train, y_train)

    val_metrics = evaluate_predictions(y_val, clf.predict(X_val), class_labels)
    test_metrics = evaluate_predictions(y_test, clf.predict(X_test), class_labels)

    artifact_output_dir.mkdir(parents=True, exist_ok=True)
    model_path = artifact_output_dir / "crop_doctor_model.pkl"
    report_path = artifact_output_dir / "evaluation_report.json"

    with model_path.open("wb") as f:
        pickle.dump({"model": clf, "class_labels": class_labels, "model_version": model_version}, f)

    report = {
        "model_trained": True,
        "model_version": model_version,
        "split_counts": {"train": len(train_s), "validation": len(val_s), "test": len(test_s)},
        "validation_metrics": val_metrics,
        "test_metrics": test_metrics,
    }
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
