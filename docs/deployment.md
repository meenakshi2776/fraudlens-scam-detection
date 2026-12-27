# Deployment

The app runs at https://fraudlens-bxsd.onrender.com, hosted on [Render](https://render.com) as a single Python web service. The settings are in [`render.yaml`](../render.yaml).

| Setting | Value |
| --- | --- |
| Build command | `pip install -r requirements.txt` |
| Start command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT --no-access-log` |
| Health check | `/api/health` |
| Plan and region | Free, Singapore |

| Variable | Production value | Reason |
| --- | --- | --- |
| `PYTHON_VERSION` | `3.13.5` | matches the pinned packages |
| `SECURE_COOKIES` | `true` | the site is served over HTTPS |
| `DATABASE_PATH` | `/tmp/fraudlens.db` | the only data is short-lived history |

## Why Render

The app needs one long-running Python process with about 200 MB of memory. Render's free plan provides 512 MB, HTTPS and deploys from GitHub.

## Limits of the free plan

- The service sleeps after about 15 minutes without traffic. The next visit can take up to a minute.
- The disk is temporary, so a restart clears scan history.

## Deploying your own copy

1. Fork the repository.
2. In Render, choose **New > Blueprint** and select the fork.
3. Open `/api/health` on the new address. It should return `{"status": "ok"}`.

Pushes to `main` deploy automatically only when the Render account is connected to GitHub. Otherwise, choose **Manual Deploy > Deploy latest commit** in the Render dashboard. To update the models, rerun the scripts in [ml_pipeline.md](ml_pipeline.md#reproducing-the-models) and commit the files in `models/`.

## Streamlit version

The Streamlit version runs at https://fraudlens-scam-detection.streamlit.app. `streamlit_app/` deploys separately on [Streamlit Community Cloud](https://share.streamlit.io):

1. Sign in with GitHub and choose **Create app**.
2. Set the repository to `meenakshi2776/fraudlens-scam-detection`, the branch to `main` and the main file to `streamlit_app/main.py`.
3. Under **Advanced settings**, choose Python 3.13.
4. Select **Deploy**.

Dependencies come from `streamlit_app/requirements.txt`. No secrets are needed.

Maintained by Meenakshi Singanamala.
