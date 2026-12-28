# Machine learning pipeline

## Messages

### Cleaning

The IMC 2025 corpus was anonymised before release. Links, phone numbers and dates became tags such as `<URL>` and `<DATE_TIME>`, while the legitimate corpora were left as they were. A model trained on that directly learns that tags mean scam and dates mean legitimate.

[`ml/text/preprocess.py`](../ml/text/preprocess.py) removes the difference:

- Links, phone numbers, email addresses, amounts and numbers become shared tokens in every source.
- Dates and words like "today" are removed everywhere, since they are missing from the scam corpus.
- Other anonymisation tags are deleted.
- Unicode is normalised and invisible characters are dropped.
- Text is limited to 1,500 characters.

### Preventing leakage

Scam campaigns repeat with small changes. A random split would put near-copies in both training and test.

1. Exact duplicates after cleaning are removed.
2. Messages with a character 4-gram cosine similarity of 0.75 or more are joined into groups.
3. Each group keeps at most 10 messages.
4. Whole groups are assigned to train, validation or test (70/15/15).

### Models

TF-IDF features feed three model families: logistic regression, multinomial naive Bayes and a linear SVM. Twenty configurations are compared by validation PR-AUC.

Logistic regression was selected. The SVM scored the same (0.985), and logistic regression gives probabilities and a weight per word without extra calibration. Among settings within 0.002 PR-AUC of each other, the most regularised one (C=3) is used because its probabilities are less extreme on unfamiliar text.

### Weighting service messages

Bank alerts, OTPs and delivery notices are common in real life but rare in public data. Legitimate rows from the Dak corpus have a weight of 10, and those from ExAIS, the Philippines and India corpora a weight of 3.

## URLs

Thirty lexical features are computed from the text of the address in [`ml/url/features.py`](../ml/url/features.py). Nothing is downloaded.

HTTPS and `www.` are not features. In the data they follow how each list was collected: 99% of the CrUX rows use HTTPS and 2% of the older phishing list do. The app reports HTTPS as information only.

Splits are grouped by registered domain, with at most 10 addresses per domain. Gradient boosting beat a random forest and logistic regression on validation PR-AUC (0.962, 0.958 and 0.905).

## Risk score

```
score = 100 * (0.55 * model probability + 0.45 * rule score)
rule score = 1 - product of (1 - weight) over the indicators that fired
```

- Indicator weights are judgements about severity, from 0.1 for a long address to 0.8 for "enter your PIN to receive money". They are not learned.
- With no indicators the score cannot pass 55. High starts at 56, so the model cannot reach High on its own.
- The score is a ranking of evidence, not a probability of fraud.

Messages have two adjustments:

| Case | Effect |
| --- | --- |
| Bank, delivery, recharge or OTP notice with no indicators, prompts to act or unofficial links | score multiplied by 0.7, with a note that such notices can be copied |
| Most letters are outside the Latin alphabet | the English model is ignored and the score is 100 * rule score |

URLs have three adjustments:

| Case | Effect |
| --- | --- |
| Official domain of a listed brand | score capped at 10 |
| Host in the CrUX top 100,000 | score halved |
| Host on the Phishing.Database list | score raised to at least 95 |

### Thresholds

The cut-offs were chosen on the validation split. Shares at or above each score:

| Score | Scam messages | Legitimate messages | Phishing URLs | Legitimate URLs |
| ---: | ---: | ---: | ---: | ---: |
| 40 (Medium) | 87.5% | 1.5% | 79.5% | 4.5% |
| 56 (High) | 39.3% | 0.2% | 35.2% | 0.7% |
| 75 (Critical) | 22.2% | 0.02% | 14.0% | 0.1% |

The URL figures leave out the phishing and popularity lists, because the test addresses come from the same sources. Change the values with the environment variables in `.env.example`, then rerun `python -m ml.training.validate_risk`.

### Indian languages

[`app/services/regional_rules.py`](../app/services/regional_rules.py) adds Hindi, Hinglish, Telugu and Tamil phrases to the message rules. No labelled test set was available for these languages, so their accuracy has not been measured, and fluent speakers have not reviewed them.

### Uncertainty

A result is marked uncertain when the text is very short, when fewer than half of its words are known to the model, when the probability is near 50%, or when the model and rules disagree.

## Reproducing the models

```bash
pip install -r requirements-dev.txt
python -m ml.data.download
python -m ml.data.build_text
python -m ml.data.build_url
python -m ml.data.build_reputation
python -m ml.training.train_text
python -m ml.training.train_url
python -m ml.training.validate_risk
```

Random seeds are fixed. On two CPU cores the whole run takes about 15 minutes.
