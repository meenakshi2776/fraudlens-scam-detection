# Model evaluation

All numbers come from `models/text_metrics.json`, `models/url_metrics.json` and `models/risk_validation.json`, which the training scripts write.

## Test results

| Model | Rows | Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Messages, logistic regression | 7,707 | 95.9% | 93.5% | 94.2% | 93.8% | 0.990 | 0.980 |
| URLs, gradient boosting | 11,733 | 89.1% | 90.6% | 86.5% | 88.5% | 0.954 | 0.959 |

Confusion matrices at a probability of 0.5:

| Messages | Predicted legitimate | Predicted scam |
| --- | ---: | ---: |
| Legitimate | 4,986 | 168 |
| Scam | 148 | 2,405 |

| URLs | Predicted legitimate | Predicted phishing |
| --- | ---: | ---: |
| Legitimate | 5,529 | 509 |
| Phishing | 767 | 4,928 |

## Model comparison

Best configuration per family on the validation split:

| Task | Model | F1 | PR-AUC |
| --- | --- | ---: | ---: |
| Messages | Logistic regression, C=10 | 94.0% | 0.985 |
| Messages | Linear SVM, C=0.3 | 93.7% | 0.985 |
| Messages | Multinomial naive Bayes, alpha=0.05 | 91.2% | 0.980 |
| URLs | Gradient boosting | 88.7% | 0.962 |
| URLs | Random forest | 88.6% | 0.958 |
| URLs | Logistic regression | 80.1% | 0.905 |

The selected message model uses C=3 (validation PR-AUC 0.985). The reason is in [ml_pipeline.md](ml_pipeline.md#models).

## What the headline numbers hide

### New kinds of message

The test set comes from the same sources as the training data. Retraining with one source removed shows how the model copes with a kind of message it has never seen:

| Held-out source | Correct when seen | Correct when held out |
| --- | ---: | ---: |
| IMC 2025 smishing (scam) | 93.0% | 38.7% |
| Nigerian Fraud email (scam) | 98.2% | 37.2% |
| Nazario phishing email (scam) | 99.1% | 76.8% |
| UCI SMS spam (scam) | 88.1% | 60.5% |
| Dak service messages (legitimate) | 74.2% | 13.2% |
| ExAIS SMS (legitimate) | 92.0% | 50.5% |
| UCI SMS (legitimate) | 96.3% | 85.6% |

The URL model has the same weakness. Without the older legitimate list, 6% of its addresses are classified correctly, because no other source has legitimate deep links.

This is why the score does not rely on the model alone. The rules do not depend on the training data.

### Genuine bank alerts

1,093 bank alert formats from an unrelated project measure false alarms on the messages people receive most:

| Low | Medium | High | Critical |
| ---: | ---: | ---: | ---: |
| 78.2% | 20.2% | 1.2% | 0.4% |

An early version trained without modern service messages rated about 94% of these as scams at a probability of 0.5. The results led to the added sources and weights, so this set guided development and is not a blind test.

### Final categories on the test set

| Group | Low | Medium | High | Critical |
| --- | ---: | ---: | ---: | ---: |
| IMC 2025 smishing | 17.9% | 58.1% | 15.4% | 8.5% |
| Nazario phishing email | 8.7% | 37.4% | 24.2% | 29.7% |
| Nigerian Fraud email | 4.0% | 21.4% | 14.8% | 59.8% |
| UCI SMS spam | 36.9% | 51.2% | 10.7% | 1.2% |
| UCI SMS legitimate | 99.4% | 0.6% | 0.0% | 0.0% |
| ExAIS SMS legitimate | 96.5% | 2.8% | 0.5% | 0.3% |

About one in six smishing messages is rated Low. Links in this corpus are anonymised, so the link checks that help in the app could not contribute here.

## False positives

- Service messages that share words with scams: "account", "parcel", "contact", "verify".
- Newsletters and sign-up emails with "click here" or "subscription".
- Legitimate addresses with long paths, digits or endings such as `.top`.

## False negatives

- Family impersonation and "wrong number" openers written like ordinary chat.
- Very short messages, and text with deliberate misspellings.
- Phishing pages on hacked legitimate sites, whose addresses look normal.
- Mislabelled rows. The IMC corpus is built from user reports, and some reported messages look genuine.
