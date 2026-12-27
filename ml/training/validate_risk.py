"""Validate the risk thresholds on held-out data.

Usage: python -m ml.training.validate_risk [--external DIR]

Prints how each possible cut-off behaves on the validation split, then reports the
configured categories on the test split. `--external` points at a checkout of
github.com/sarim2000/pennywiseai-tracker, whose parser tests contain bank alert
formats. They are legitimate and never used for training, so they measure false alarms.
"""

import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd

from app.config import RiskSettings
from app.services.message_analysis import InvalidMessage, MessageAnalyser
from app.services.risk import CATEGORIES
from app.services.url_analysis import URLAnalyser
from ml.data.sources import PROCESSED_DIR
from ml.inference import TextModel, URLModel
from ml.training.evaluation import MODELS_DIR, write_json

THRESHOLDS = (20, 25, 30, 35, 40, 45, 50, 56, 60, 65, 70, 75, 80, 85, 90)


def score_messages(analyser: MessageAnalyser, texts) -> list:
    results = []
    for text in texts:
        try:
            results.append(analyser.analyse(text))
        except InvalidMessage:
            results.append(None)
    return results


def threshold_table(scores: np.ndarray, labels: np.ndarray) -> list[dict]:
    rows = []
    for threshold in THRESHOLDS:
        flagged = scores >= threshold
        rows.append(
            {
                "threshold": threshold,
                "scams_at_or_above": round(float(flagged[labels == 1].mean()), 4),
                "legitimate_at_or_above": round(float(flagged[labels == 0].mean()), 4),
                "precision": round(float(labels[flagged].mean()), 4) if flagged.any() else None,
            }
        )
    return rows


def category_shares(frame: pd.DataFrame) -> dict:
    table = {}
    for (source, label), rows in frame.groupby(["source", "label"]):
        shares = rows.category.value_counts(normalize=True)
        name = f"{source} ({'scam' if label else 'legitimate'})"
        table[name] = {"rows": len(rows)} | {c: round(shares.get(c, 0.0), 4) for c in CATEGORIES}
    return table


def analysed(frame: pd.DataFrame, results: list) -> pd.DataFrame:
    kept = [r is not None for r in results]
    results = [r for r in results if r is not None]
    return frame[kept].assign(
        score=[r.score for r in results], category=[r.category for r in results]
    )


def external_alerts(folder: Path) -> list[str]:
    pattern = re.compile(r'message\s*=\s*(?:"""(.*?)"""|"((?:[^"\\\n]|\\.)*)")', re.DOTALL)
    found = set()
    for path in folder.rglob("*Test*.kt"):
        for block, line in pattern.findall(path.read_text(encoding="utf-8", errors="replace")):
            text = (block or line).replace("\\n", "\n").replace("\\$", "$")
            text = "\n".join(part.strip().lstrip("|") for part in text.strip().split("\n"))
            if text.isascii() and len(text.split()) >= 5:
                found.add(text)
    return sorted(found)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--external", type=Path)
    args = parser.parse_args()

    risk = RiskSettings()
    urls = URLAnalyser(URLModel(), risk, use_lists=False)
    messages = MessageAnalyser(TextModel(), urls, risk)
    report = {
        "settings": {
            "model_weight": risk.model_weight,
            "medium": risk.medium,
            "high": risk.high,
            "critical": risk.critical,
        }
    }

    texts = pd.read_csv(PROCESSED_DIR / "messages.csv")
    links = pd.read_csv(PROCESSED_DIR / "urls.csv.gz")
    for name, frame, run in (
        ("messages", texts, lambda f: score_messages(messages, f.text)),
        ("urls", links, lambda f: [urls.analyse(u) for u in f.url]),
    ):
        val = frame[frame.split == "val"]
        val = analysed(val, run(val))
        test = frame[frame.split == "test"]
        test = analysed(test, run(test))
        report[name] = {
            "validation_thresholds": threshold_table(val.score.to_numpy(), val.label.to_numpy()),
            "test_categories": category_shares(test),
        }
        print(f"\n{name}: validation cut-offs")
        print(pd.DataFrame(report[name]["validation_thresholds"]).to_string(index=False))
        print(f"\n{name}: test categories")
        print(pd.DataFrame(report[name]["test_categories"]).T.to_string())

    if args.external:
        alerts = external_alerts(args.external)
        results = [r for r in score_messages(messages, alerts) if r]
        shares = pd.Series([r.category for r in results]).value_counts(normalize=True)
        report["external_bank_alerts"] = {"rows": len(results)} | {
            c: round(shares.get(c, 0.0), 4) for c in CATEGORIES
        }
        print("\nexternal legitimate bank alerts:", report["external_bank_alerts"])

    write_json(MODELS_DIR / "risk_validation.json", report)


if __name__ == "__main__":
    main()
