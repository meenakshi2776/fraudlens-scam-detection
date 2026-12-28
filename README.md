# FraudLens: Everyday Scam & Fraud Detection Assistant

**Detect suspicious messages. Understand the risks. Stay safer online.**

- **Live application:** https://fraudlens-bxsd.onrender.com
- **Streamlit version:** https://fraudlens-scam-detection.streamlit.app

Both run on free hosting that sleeps when idle, so the first visit can take a minute.

![FraudLens home page](screenshots/home.png)

## Problem

Fake job offers, KYC warnings, UPI requests, parcel texts and lottery messages reach people every day. Many look convincing, and the cost of one mistake can be a drained bank account. Most people have no quick way to get a second opinion before they click, reply or pay.

## Objectives

- Give anyone a fast, understandable check of a message or link.
- Show which phrases raised concern, so users learn to spot the next one.
- Say clearly when the result is unreliable.
- Keep private messages private.

## Features

- **Message Checker** for SMS, WhatsApp, email, job offers, bank alerts and payment requests.
- **URL Checker** that examines an address without opening it.
- **Explanations** that separate the model's view from rule-based warning signs and highlight the exact text.
- **Safety advice** for each result, including India's [National Cyber Crime Reporting Portal](https://cybercrime.gov.in/).
- **Scan History** for the session, with search, filters and deletion.
- **Examples** of scams and genuine messages, all written for demonstration.

## Screenshots

| Message result | URL result |
| --- | --- |
| ![Message result](screenshots/message-result.png) | ![URL result](screenshots/url-result.png) |

| Scan history | Mobile |
| --- | --- |
| ![Scan history](screenshots/history.png) | ![Mobile result](screenshots/mobile-result.png) |

## Technology

Python 3.13, scikit-learn, pandas, NumPy, FastAPI, Jinja templates, plain JavaScript and CSS, SQLite, Streamlit (second interface), Pytest. Hosted on Render.

## How it works

```mermaid
flowchart LR
    I[Message or URL] --> C[Validate and clean]
    C --> M[Trained model]
    C --> R[Rule-based indicators]
    M --> S[Risk score 0-100]
    R --> S
    S --> K[Category, reasons, advice]
    K --> H[(Session history)]
```

The full design is in [docs/architecture.md](docs/architecture.md).

### Data

About 51,500 messages and 78,700 URLs from public sources, after cleaning.

| Data | Main sources |
| --- | --- |
| Scam messages | IMC 2025 smishing corpus (CC BY 4.0), SMS Spam Collection (CC BY 4.0), Nazario and Nigerian Fraud email |
| Legitimate messages | SMS Spam Collection, SpamAssassin, CEAS 2008, Enron, ExAIS, India and Philippines SMS, Dak corpus (MIT) |
| URLs | PDD, Phishing.Database (MIT), Chrome UX Report top sites |

Some sources state no licence, and the Dak messages are composed rather than collected. Details and credits are in [docs/data_sources.md](docs/data_sources.md).

### Preprocessing and features

- Links, numbers, amounts and dates are normalised so that anonymisation tags in the scam data do not give away the label.
- Near-duplicate messages, and URLs from the same domain, always stay in the same split.
- Messages use TF-IDF over words and word pairs. URLs use 30 lexical features such as length, digits, subdomains and imitated brands.

### Models

Logistic regression, naive Bayes and a linear SVM were compared for messages. Logistic regression, a random forest and gradient boosting were compared for URLs. Selection used validation PR-AUC. See [docs/ml_pipeline.md](docs/ml_pipeline.md).

### Results on held-out test data

| Model | Precision | Recall | F1 | PR-AUC |
| --- | ---: | ---: | ---: | ---: |
| Messages, logistic regression | 93.5% | 94.2% | 93.8% | 0.980 |
| URLs, gradient boosting | 90.6% | 86.5% | 88.5% | 0.959 |

These figures overstate everyday accuracy. With the main smishing corpus left out of training, the model catches only 39% of it. On 1,093 genuine bank alert formats, 19% are rated Medium and 1.8% High or Critical. [docs/model_evaluation.md](docs/model_evaluation.md) covers this in full.

## Project structure

```
app/            web application
  routes/       pages and JSON API
  services/     analysers, rules, scoring, advice, history
  templates/    HTML pages
  static/       styles, scripts, fonts
streamlit_app/  Streamlit version of the interface
ml/
  data/         download, cleaning, grouping, splitting
  text/, url/   preprocessing and features
  training/     training, evaluation, threshold checks
  inference.py  model wrappers used by the app
models/         trained models, host lists, metrics
notebooks/      exploratory data analysis
data/           dataset instructions (data is not committed)
docs/           technical documentation
tests/          Pytest suite
```

## Run it locally

Requires Python 3.12 or newer. The trained models are included.

```bash
git clone https://github.com/meenakshi2776/fraudlens-scam-detection.git
cd fraudlens-scam-detection
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000.

### Environment variables

All are optional. [.env.example](.env.example) lists them with their defaults: `DATABASE_PATH`, `HISTORY_HOURS`, `SECURE_COOKIES`, `PHISHING_LIST_REFRESH_HOURS`, `RISK_MODEL_WEIGHT` and three `RISK_THRESHOLD_*` values.

### Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

See [docs/testing.md](docs/testing.md).

### Deployment

`render.yaml` describes the hosted service. See [docs/deployment.md](docs/deployment.md).

### Streamlit version

`streamlit_app/` is a second interface written entirely in Python. It uses the same models, rules and scoring as the main app.

Open it at https://fraudlens-scam-detection.streamlit.app, or run it locally:

```bash
pip install -r streamlit_app/requirements.txt
streamlit run streamlit_app/main.py
```

![Streamlit version](screenshots/streamlit.png)

## Privacy and security

- Messages and links are checked in memory. The full text is never stored.
- A masked excerpt is kept only if the user ticks a box, and history is deleted after 24 hours.
- Links are never opened. There are no accounts, analytics or adverts.

See [docs/privacy.md](docs/privacy.md).

## Limitations

- The model reads English only. Hindi, Hinglish, Telugu and Tamil are covered by written rules for common scam phrases, with an uncertainty warning.
- About 13% of smishing messages in the test set are rated Low, especially short or friendly openers.
- About 19% of genuine bank alert formats are rated Medium.
- The phishing list is refreshed daily while the app runs, but brand-new sites may not be listed yet.
- The page behind a link is not inspected, so a hacked legitimate site can look fine.

> FraudLens provides automated risk indicators and educational safety guidance. It cannot guarantee that a message or website is safe or fraudulent. Always verify important communications through official channels.

## Future improvements

- Hindi, Telugu and Tamil training data, and a review of those rules by fluent speakers.
- A larger set of real service messages, collected with consent.

## Author

Designed, developed and maintained by **Meenakshi Singanamala** ([@meenakshi2776](https://github.com/meenakshi2776)).

The code is available under the [MIT License](LICENSE). Datasets, libraries and the Atkinson Hyperlegible font belong to their respective authors and keep their own licences.
