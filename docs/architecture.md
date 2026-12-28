# Architecture

FraudLens is one FastAPI process. It serves the pages, the JSON API and the models.

```mermaid
flowchart LR
    B[Browser] -->|pages, JSON| F[FastAPI app]
    F --> M[Message analyser]
    F --> U[URL analyser]
    F --> H[History service]
    M --> TM[(Text model)]
    M --> R[Rule engine]
    M -->|links in message| U
    U --> UM[(URL model)]
    U --> UR[URL rules]
    U --> L[(Phishing and popularity lists)]
    M --> S[Risk score]
    U --> S
    H --> DB[(SQLite)]
```

## Request flow

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as API
    participant E as Analyser
    participant D as SQLite
    B->>A: POST /api/messages/analyze
    A->>E: validate and analyse
    E-->>A: category, score, indicators, advice
    A->>D: store result (excerpt only with consent)
    A-->>B: JSON result
```

## Layout

| Path | Purpose |
| --- | --- |
| `app/main.py` | App factory, security headers, error handling |
| `app/routes/` | Pages and JSON API |
| `app/services/` | Analysers, rules, scoring, advice, history |
| `app/templates/`, `app/static/` | Pages, styles, JavaScript modules |
| `streamlit_app/` | Second interface in Streamlit, using the same analysers |
| `ml/data/` | Dataset download, cleaning, splitting |
| `ml/text/`, `ml/url/` | Preprocessing and features, shared by training and the app |
| `ml/training/` | Training, evaluation, threshold checks |
| `ml/inference.py` | Model wrappers used by the app |
| `models/` | Trained models, host lists, metrics |

## Decisions

- **One service.** Models load in under a second and use about 200 MB, so a separate model server would add cost without benefit.
- **FastAPI with plain templates for the main app.** Highlighting phrases, consent controls and mobile navigation need control over the markup. There is no frontend build step.
- **Streamlit as a second interface.** It calls `app.services.engine` directly, so both versions give the same result. It has no database: history lives in the session.
- **SQLite.** History is short-lived and belongs to one session. The free host has no persistent disk, which suits data that expires in a day.
- **Models in Git.** The two models and two host lists total about 5 MB, so deployment needs no download step.
- **One outbound request.** A background thread downloads the public phishing list once a day and falls back to the bundled snapshot. The analysers never contact submitted addresses. A test blocks the network and checks this.
