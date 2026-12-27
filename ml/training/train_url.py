"""Train, compare and evaluate the URL classifiers.

Usage: python -m ml.training.train_url
"""

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ml.data.sources import PROCESSED_DIR
from ml.training.evaluation import MODELS_DIR, by_source, summarise, write_json
from ml.url.features import FEATURE_NAMES, extract_features
from ml.url.parse import parse_url

SEED = 42


def candidates() -> dict:
    options = {}
    for c in (0.1, 1, 10):
        options[f"Logistic Regression | C={c}"] = make_pipeline(
            StandardScaler(), LogisticRegression(C=c, max_iter=2000)
        )
    for leaf in (2, 10):
        options[f"Random Forest | min_samples_leaf={leaf}"] = RandomForestClassifier(
            n_estimators=200, min_samples_leaf=leaf, n_jobs=-1, random_state=SEED
        )
    for rate, leaves in ((0.05, 31), (0.1, 31), (0.1, 63)):
        options[f"Gradient Boosting | learning_rate={rate} | max_leaf_nodes={leaves}"] = (
            HistGradientBoostingClassifier(
                learning_rate=rate,
                max_leaf_nodes=leaves,
                max_iter=400,
                l2_regularization=1.0,
                early_stopping=True,
                random_state=SEED,
            )
        )
    return options


def main() -> None:
    data = pd.read_csv(PROCESSED_DIR / "urls.csv.gz")
    features = np.stack([extract_features(parse_url(url)) for url in data.url])
    labels = data.label.to_numpy()
    train, val, test = ((data.split == name).to_numpy() for name in ("train", "val", "test"))

    comparison, fitted = {}, {}
    for name, model in candidates().items():
        fitted[name] = model.fit(features[train], labels[train])
        score = average_precision_score(labels[val], model.predict_proba(features[val])[:, 1])
        comparison[name] = round(score, 4)
        print(f"{comparison[name]:.4f}  {name}")

    families = ("Logistic Regression", "Random Forest", "Gradient Boosting")
    best = [max((n for n in comparison if n.startswith(f)), key=comparison.get) for f in families]
    selected = max(comparison, key=comparison.get)
    # The forest is roughly fifty times larger on disk, so it has to be clearly better.
    if selected.startswith("Random Forest") and comparison[selected] - comparison[best[2]] < 0.01:
        selected = best[2]
    print(f"\nselected: {selected}")

    model = fitted[selected]
    probability = model.predict_proba(features[test])[:, 1]
    predicted = (probability >= 0.5).astype(int)
    importance = permutation_importance(
        model, features[test], labels[test], scoring="average_precision", random_state=SEED
    )
    ranked = np.argsort(importance.importances_mean)[::-1]

    leave_out = {}
    for source in ("pdd_phishing", "phishing_database", "crux_top_sites", "pdd_legitimate"):
        held_out = (data.source == source).to_numpy()
        clone = candidates()[selected].fit(features[train & ~held_out], labels[train & ~held_out])
        leave_out |= by_source(
            data.source[held_out].to_numpy(), labels[held_out], clone.predict(features[held_out])
        )

    metrics = {
        "selected_model": selected,
        "scikit_learn": sklearn.__version__,
        "split_rows": {"train": int(train.sum()), "val": int(val.sum()), "test": int(test.sum())},
        "validation_pr_auc": comparison,
        "validation_best_per_family": {
            name: summarise(labels[val], fitted[name].predict_proba(features[val])[:, 1])
            for name in best
        },
        "test": summarise(labels[test], probability),
        "test_by_source": by_source(data.source[test].to_numpy(), labels[test], predicted),
        "leave_one_source_out": leave_out,
        "feature_importance": {
            FEATURE_NAMES[i]: round(float(importance.importances_mean[i]), 4) for i in ranked
        },
    }
    errors = data[test].assign(probability=probability)
    errors[predicted != labels[test]].to_csv(PROCESSED_DIR / "url_errors.csv", index=False)

    joblib.dump(model, MODELS_DIR / "url_model.joblib", compress=3)
    write_json(MODELS_DIR / "url_metrics.json", metrics)
    print(metrics["test"])
    for section in ("test_by_source", "leave_one_source_out"):
        print(section, *(f"\n  {r['correct']:.3f}  {n}" for n, r in metrics[section].items()))
    print(list(metrics["feature_importance"].items())[:10])


if __name__ == "__main__":
    main()
