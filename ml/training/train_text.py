"""Train, compare and evaluate the message classifiers.

Usage: python -m ml.training.train_text

Model choice and tuning use the validation split only. The test split is scored
once, for the selected model.
"""

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.frozen import FrozenEstimator
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline
from sklearn.svm import LinearSVC

from ml.data.sources import PROCESSED_DIR
from ml.training.evaluation import MODELS_DIR, by_source, summarise, write_json

SEED = 42
# A more complex model has to beat logistic regression by this much validation
# PR-AUC, because logistic regression gives probabilities and per-word weights.
MIN_GAIN = 0.005
# Among near-equal logistic regressions take the most regularised one. Its
# probabilities are less extreme on messages unlike the training data.
TIE_MARGIN = 0.002

# Legitimate service messages (bank alerts, OTPs, deliveries, offers) are what people
# most often receive, yet they are rare in public corpora. Without extra weight the
# model learns that any mention of an account or parcel is a scam.
SOURCE_WEIGHTS = {"dak_sms": 10, "exais_sms": 3, "philippines_sms": 3, "india_sms": 3}


def sample_weights(frame: pd.DataFrame) -> np.ndarray:
    weights = frame.source.map(SOURCE_WEIGHTS).fillna(1).to_numpy(dtype=float)
    return np.where(frame.label == 0, weights, 1.0)


def fit(model, frame: pd.DataFrame):
    classifier_step = model.steps[-1][0]
    return model.fit(
        frame.clean, frame.label, **{f"{classifier_step}__sample_weight": sample_weights(frame)}
    )


def vectoriser(ngrams: tuple[int, int] = (1, 2), max_features: int = 40_000) -> TfidfVectorizer:
    return TfidfVectorizer(
        ngram_range=ngrams,
        min_df=3,
        max_features=max_features,
        sublinear_tf=True,
        token_pattern=r"(?u)\b\w[\w']+\b|[!?]",
        dtype=np.float32,
    )


def candidates() -> dict:
    options = {}
    for ngrams in ((1, 1), (1, 2)):
        tag = "words" if ngrams == (1, 1) else "words+bigrams"
        for c in (0.3, 1, 3, 10):
            options[f"Logistic Regression | {tag} | C={c}"] = make_pipeline(
                vectoriser(ngrams), LogisticRegression(C=c, class_weight="balanced", max_iter=2000)
            )
        for alpha in (0.05, 0.3, 1):
            options[f"Multinomial Naive Bayes | {tag} | alpha={alpha}"] = make_pipeline(
                vectoriser(ngrams), MultinomialNB(alpha=alpha)
            )
        for c in (0.1, 0.3, 1):
            options[f"Linear SVM | {tag} | C={c}"] = make_pipeline(
                vectoriser(ngrams), LinearSVC(C=c, class_weight="balanced", random_state=SEED)
            )
    return options


def ranking_score(model, texts) -> np.ndarray:
    if hasattr(model[-1], "predict_proba"):
        return model.predict_proba(texts)[:, 1]
    return model.decision_function(texts)


def with_probabilities(model, val: pd.DataFrame):
    if hasattr(model[-1], "predict_proba"):
        return model
    return CalibratedClassifierCV(FrozenEstimator(model), method="sigmoid").fit(
        val.clean, val.label
    )


def leave_one_source_out(data: pd.DataFrame, model) -> dict:
    """Retrain without one corpus and measure how much of it is still classified
    correctly. This estimates behaviour on kinds of message never trained on."""
    results = {}
    train = data[data.split == "train"]
    for source in sorted(data.source.unique()):
        kept = train[train.source != source]
        held_out = data[data.source == source]
        predicted = fit(model, kept).predict(held_out.clean)
        results.update(by_source(held_out.source.to_numpy(), held_out.label.to_numpy(), predicted))
    return results


def main() -> None:
    data = pd.read_csv(PROCESSED_DIR / "messages.csv")
    train, val, test = (data[data.split == name] for name in ("train", "val", "test"))

    comparison, fitted = {}, {}
    for name, model in candidates().items():
        fitted[name] = fit(model, train)
        comparison[name] = round(
            average_precision_score(val.label, ranking_score(model, val.clean)), 4
        )
        print(f"{comparison[name]:.4f}  {name}")

    families = ("Logistic Regression", "Multinomial Naive Bayes", "Linear SVM")
    best = {
        family: max((n for n in comparison if n.startswith(family)), key=comparison.get)
        for family in families
    }
    challenger = max(best.values(), key=comparison.get)
    ties = [
        name
        for name in comparison
        if name.startswith("Logistic Regression")
        and comparison[best["Logistic Regression"]] - comparison[name] <= TIE_MARGIN
    ]
    baseline = min(ties, key=lambda name: float(name.rsplit("C=", 1)[1]))
    gain = comparison[challenger] - comparison[baseline]
    selected = challenger if gain > MIN_GAIN else baseline
    print(f"\nselected: {selected}")

    family_scores = {}
    for name in best.values():
        model = with_probabilities(fitted[name], val)
        family_scores[name] = summarise(val.label.to_numpy(), model.predict_proba(val.clean)[:, 1])

    model = fitted[selected]
    production = with_probabilities(model, val)
    probability = production.predict_proba(test.clean)[:, 1]
    predicted = (probability >= 0.5).astype(int)
    metrics = {
        "selected_model": selected,
        "scikit_learn": sklearn.__version__,
        "split_rows": {n: len(p) for n, p in (("train", train), ("val", val), ("test", test))},
        "validation_pr_auc": comparison,
        "validation_best_per_family": family_scores,
        "test": summarise(test.label.to_numpy(), probability),
        "test_by_source": by_source(test.source.to_numpy(), test.label.to_numpy(), predicted),
    }

    errors = test.assign(probability=probability, predicted=predicted)
    errors = errors[errors.predicted != errors.label]
    errors[["source", "label", "probability", "clean"]].to_csv(
        PROCESSED_DIR / "text_errors.csv", index=False
    )

    MODELS_DIR.mkdir(exist_ok=True)
    joblib.dump(production, MODELS_DIR / "text_model.joblib", compress=3)
    metrics["leave_one_source_out"] = leave_one_source_out(data, candidates()[selected])
    write_json(MODELS_DIR / "text_metrics.json", metrics)
    print(metrics["test"])
    for section in ("test_by_source", "leave_one_source_out"):
        print(section)
        for name, row in metrics[section].items():
            print(f"  {row['correct']:.3f}  {name} (n={row['rows']})")


if __name__ == "__main__":
    main()
