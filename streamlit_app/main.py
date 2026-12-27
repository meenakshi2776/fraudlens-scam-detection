"""Streamlit version of FraudLens. It shares models, rules and scoring with the main app.

Run from the repository root with: streamlit run streamlit_app/main.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

import streamlit as st  # noqa: E402
import views  # noqa: E402  (sits next to this file)

st.set_page_config(page_title="FraudLens", page_icon="🔍", layout="wide")
st.logo(str(ROOT / "streamlit_app" / "logo.svg"), size="large")
page = st.navigation(
    [
        st.Page(views.message_page, title="Message Checker", url_path="message", default=True),
        st.Page(views.url_page, title="URL Checker", url_path="url"),
        st.Page(views.history_page, title="Scan History", url_path="history"),
        st.Page(views.how_it_works_page, title="How It Works", url_path="how-it-works"),
        st.Page(views.about_page, title="About", url_path="about"),
    ],
    position="top",
)
page.run()
views.footer()
