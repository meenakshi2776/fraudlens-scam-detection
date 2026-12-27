"""Metrics shared by both training scripts."""

import json
from pathlib import Path

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    precision_recall_fscore_support,
    roc_auc_score,
)

from ml.data.sources import ROOT

MODELS_DIR = ROOT / "models"


def summarise(y_true: np.ndarray, probability: np.ndarray, threshold: float = 0.5) -> dict:
    predicted = (probability >= threshold).astype(int)
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_true, predicted, average="binary", zero_division=0
    )
    tn, fp, fn, tp = confusion_matrix(y_true, predicted, labels=[0, 1]).ravel()
    result = {
        "rows": len(y_true),
        "accuracy": accuracy_score(y_true, predicted),
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "confusion": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }
    if len(np.unique(y_true)) == 2:
        result["roc_auc"] = roc_auc_score(y_true, probability)
        result["pr_auc"] = average_precision_score(y_true, probability)
        result["brier"] = brier_score_loss(y_true, probability)
    return {k: round(v, 4) if isinstance(v, float) else v for k, v in result.items()}


def by_source(sources: np.ndarray, y_true: np.ndarray, predicted: np.ndarray) -> dict:
    """Share of rows classified correctly, per source and label."""
    result = {}
    for source in sorted(set(sources)):
        for label in (0, 1):
            mask = (sources == source) & (y_true == label)
            if mask.any():
                name = f"{source} ({'scam' if label else 'legitimate'})"
                correct = float((predicted[mask] == label).mean())
                result[name] = {"rows": int(mask.sum()), "correct": round(correct, 4)}
    return result


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n")
