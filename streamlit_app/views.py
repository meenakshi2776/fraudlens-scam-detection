"""Pages of the Streamlit version."""

import json
import time
import uuid
from datetime import datetime
from html import escape
from zoneinfo import ZoneInfo

import streamlit as st

from app.config import MAX_MESSAGE_CHARS, ROOT, Settings
from app.examples import EXAMPLES
from app.services.engine import Engine
from app.services.history import MAX_ROWS, make_excerpt
from app.services.list_refresh import start_refresher
from app.services.message_analysis import InvalidMessage
from app.services.results import Analysis
from app.services.risk import CATEGORIES
from ml.url.parse import MAX_URL_LENGTH, InvalidURL

AUTHOR = "Meenakshi Singanamala"
REPOSITORY = "https://github.com/meenakshi2776/fraudlens-scam-detection"
DISCLAIMER = (
    "FraudLens provides automated risk indicators and educational safety guidance. It cannot "
    "guarantee that a message or website is safe or fraudulent. Always verify important "
    "communications through official channels."
)
COLOURS = dict(zip(CATEGORIES, ("#1c6b43", "#8a5a00", "#b1410f", "#951827"), strict=True))
MARK = '<mark style="background:#ffe07a;color:#16252b;padding:0 .15em;border-radius:2px">'


@st.cache_resource(show_spinner="Loading the models…")
def load_engine() -> Engine:
    engine = Engine()
    hours = Settings().list_refresh_hours
    if hours > 0:
        start_refresher(engine.urls.known_phishing, engine.urls.popular, hours)
    return engine


def footer() -> None:
    st.divider()
    st.caption(DISCLAIMER)
    st.caption(f"Built and maintained by {AUTHOR}. [Source code]({REPOSITORY})")


def highlight(text: str, fragments: list[str]) -> str:
    """Return escaped HTML with every flagged fragment marked. Overlaps are merged."""
    ranges = []
    for fragment in fragments:
        start = text.find(fragment)
        if start >= 0:
            ranges.append((start, start + len(fragment)))
    parts, position = [], 0
    for start, end in sorted(ranges):
        if end <= position:
            continue
        start = max(start, position)
        parts += [escape(text[position:start]), MARK, escape(text[start:end]), "</mark>"]
        position = end
    return "".join(parts) + escape(text[position:])


def run_check(kind: str, text: str, save_excerpt: bool) -> None:
    """Analyse the text and keep the outcome for the current browser session."""
    st.session_state.pop(f"{kind}_result", None)
    st.session_state.pop(f"{kind}_error", None)
    engine = load_engine()
    try:
        analysis = (engine.messages if kind == "message" else engine.urls).analyse(text)
    except (InvalidMessage, InvalidURL) as error:
        st.session_state[f"{kind}_error"] = str(error)
        return
    st.session_state[f"{kind}_result"] = (analysis, text.strip())
    scan = {
        "id": uuid.uuid4().hex,
        "created_at": time.time(),
        "kind": kind,
        "category": analysis.category,
        "score": analysis.score,
        "uncertain": analysis.uncertain,
        "indicators": [i.title for i in analysis.indicators],
        "actions": analysis.actions,
        "excerpt": make_excerpt(kind, text, analysis.details) if save_excerpt else None,
    }
    st.session_state["scans"] = [scan, *st.session_state.get("scans", [])][:MAX_ROWS]


def _submit(kind: str) -> None:
    state = st.session_state
    run_check(kind, state.get(f"{kind}_input", ""), state.get(f"{kind}_consent", False))


def _use_example(kind: str, text: str) -> None:
    st.session_state[f"{kind}_input"] = text
    _submit(kind)


def _reset(kind: str) -> None:
    st.session_state[f"{kind}_input"] = ""
    st.session_state.pop(f"{kind}_result", None)
    st.session_state.pop(f"{kind}_error", None)


def _examples(kind: str, extra: tuple[tuple[str, str], ...] = ()) -> None:
    st.caption("Scam examples and messages are invented for demonstration.")
    items = [(e["title"], e["text"]) for e in EXAMPLES if e["kind"] == kind]
    for title, text in (*items, *extra):
        st.button(title, key=f"example_{title}", on_click=_use_example, args=(kind, text))


def _checker(
    kind: str, button: str, consent: str, examples: tuple[tuple[str, str], ...] = ()
) -> None:
    st.checkbox(consent, key=f"{kind}_consent")
    with st.container(horizontal=True):
        st.button(button, type="primary", key=f"{kind}_check", on_click=_submit, args=(kind,))
        st.button("Clear", key=f"{kind}_clear", on_click=_reset, args=(kind,))
        with st.popover("Try an example"):
            _examples(kind, examples)
    if error := st.session_state.get(f"{kind}_error"):
        st.error(error)


def show_result(analysis: Analysis, text: str) -> None:
    colour = COLOURS[analysis.category]
    st.html(
        f'<div style="border-top:8px solid {colour};background:#edf3f3;padding:1.1rem 1.4rem">'
        f'<h2 style="color:{colour};margin:0;padding:0">{analysis.category}</h2>'
        f'<p style="margin:.3rem 0 0;font-size:1.1rem">Risk score <strong>{analysis.score}</strong> '
        f"out of 100. {escape(analysis.summary)}</p></div>"
    )
    if analysis.uncertain:
        reasons = "\n".join(f"- {reason}" for reason in analysis.uncertainty_reasons)
        st.warning(f"**Treat this result as uncertain**\n\n{reasons}")

    left, right = st.columns([7, 5], gap="large")
    with left:
        if analysis.kind == "message":
            st.subheader("Your message, marked up")
            fragments = [f for i in analysis.indicators for f in i.fragments]
            body = highlight(text, fragments)
        else:
            st.subheader("The address")
            body = (
                f"{escape(text)}<br>Domain it belongs to: "
                f"<strong>{escape(analysis.details['domain'])}</strong>"
            )
        st.html(
            '<div style="white-space:pre-wrap;overflow-wrap:anywhere;border:1px solid #c3d0d2;'
            f'border-radius:6px;padding:1rem;line-height:1.7">{body}</div>'
        )

        st.subheader("Warning signs found")
        if not analysis.indicators:
            st.write("None of the rule-based checks matched.")
        else:
            st.caption("Found by written rules, separately from the model.")
        for indicator in analysis.indicators:
            quoted = ", ".join(f"{MARK}{escape(f)}</mark>" for f in indicator.fragments)
            found = f"<br>Found: {quoted}" if quoted else ""
            st.html(
                f'<div style="overflow-wrap:anywhere"><strong>{escape(indicator.title)}</strong>'
                f"{found}<br>{escape(indicator.explanation)}</div>"
            )
        if analysis.links:
            st.subheader("Links in this message")
        for link in analysis.links:
            reasons = ". ".join(link["reasons"]) or "No specific warning signs"
            st.html(
                f'<div style="overflow-wrap:anywhere"><strong>{escape(link["url"])}</strong><br>'
                f"Belongs to {escape(link['domain'])}. {link['category']}, score {link['score']}. "
                f"{escape(reasons)}.</div>"
            )
    with right:
        st.subheader("What to do")
        st.markdown("\n".join(f"- {action}" for action in analysis.actions))
        if analysis.notes:
            st.subheader("Good to know")
            st.markdown("\n".join(f"- {note}" for note in analysis.notes))
        _model_view(analysis)


def _model_view(analysis: Analysis) -> None:
    subject, target = (
        ("address", "phishing addresses") if analysis.kind == "url" else ("wording", "scams")
    )
    st.subheader("What the model thinks")
    st.write(
        f"The trained model gives this {subject} {round(100 * analysis.model_probability)} out of "
        f"100 for similarity to known {target}. This is not the chance that it is a scam."
    )
    for direction, label in (("scam", "up"), ("legitimate", "down")):
        terms = [t["term"] for t in analysis.model_terms if t["direction"] == direction]
        if terms:
            st.html(f"<strong>Pushed the score {label}:</strong> {escape(', '.join(terms))}")


def message_page() -> None:
    st.title("Message Checker")
    st.write("Detect suspicious messages. Understand the risks. Stay safer online.")
    st.text_area(
        "Message text",
        key="message_input",
        height=200,
        max_chars=MAX_MESSAGE_CHARS,
        placeholder="Paste the whole message, with any links",
    )
    _checker(
        "message",
        "Check message",
        "Keep a short excerpt in my scan history, with numbers and email addresses hidden.",
    )
    if result := st.session_state.get("message_result"):
        show_result(*result)


def url_page() -> None:
    st.title("URL Checker")
    st.write("FraudLens reads the address only. It never opens the link.")
    st.text_input("Web address", key="url_input", max_chars=MAX_URL_LENGTH)
    _checker(
        "url",
        "Check address",
        "Keep the website name in my scan history.",
        (("Government website", "https://cybercrime.gov.in/"),),
    )
    if result := st.session_state.get("url_result"):
        show_result(*result)


def filter_scans(scans: list[dict], query: str, category: str, kind: str) -> list[dict]:
    needle = query.strip().lower()
    return [
        scan
        for scan in scans
        if category in ("Any", scan["category"])
        and kind.lower() in ("any", scan["kind"])
        and needle
        in " ".join(
            [scan["category"], scan["excerpt"] or "", *scan["indicators"], *scan["actions"]]
        ).lower()
    ]


def _delete_scan(scan_id: str) -> None:
    st.session_state["scans"] = [s for s in st.session_state["scans"] if s["id"] != scan_id]


def _clear_scans() -> None:
    st.session_state["scans"] = []


def history_page() -> None:
    st.title("Scan History")
    st.write("Kept in memory for this session only. Refreshing or closing the page removes it.")
    scans = st.session_state.get("scans", [])
    if not scans:
        st.info("No scans yet. Check a message or a web address and the result will appear here.")
        return

    search, risk, type_ = st.columns([2, 1, 1])
    query = search.text_input("Search", key="history_query")
    category = risk.selectbox("Risk", ["Any", *CATEGORIES], key="history_category")
    kind = type_.selectbox("Type", ["Any", "Message", "URL"], key="history_kind")
    with st.popover("Clear history"):
        st.write("Delete every scan from this session? This cannot be undone.")
        st.button("Delete all scans", type="primary", key="clear_all", on_click=_clear_scans)

    shown = filter_scans(scans, query, category, kind)
    st.caption(f"{len(shown)} of {len(scans)} scans")
    if not shown:
        st.write("No scans match. Try a different word or set both filters to Any.")
    zone = ZoneInfo(st.context.timezone or "Asia/Kolkata")
    for scan in shown:
        with st.container(border=True):
            details, action = st.columns([6, 1])
            with details:
                when = datetime.fromtimestamp(scan["created_at"], zone).strftime("%d %b %Y, %H:%M")
                label = "URL" if scan["kind"] == "url" else "Message"
                excerpt = f"<br>{escape(scan['excerpt'])}" if scan["excerpt"] else ""
                signs = ". ".join(scan["indicators"]) or "No specific warning signs"
                uncertain = ", uncertain result" if scan["uncertain"] else ""
                st.html(
                    f'<strong style="color:{COLOURS[scan["category"]]}">{scan["category"]}</strong>, '
                    f"score {scan['score']}<br>{label}, {when}{uncertain}{excerpt}<br>{escape(signs)}."
                )
                with st.expander("Recommended actions"):
                    st.markdown("\n".join(f"- {item}" for item in scan["actions"]))
            action.button(
                "Delete", key=f"delete_{scan['id']}", on_click=_delete_scan, args=(scan["id"],)
            )


def _metrics(name: str) -> dict:
    return json.loads((ROOT / "models" / name).read_text())


def how_it_works_page() -> None:
    risk = load_engine().risk
    external = _metrics("risk_validation.json")["external_bank_alerts"]
    st.title("How It Works")
    st.markdown(
        f"""
Every result combines a trained model that judges wording with written rules that look for
specific warning signs. Links are read as text and never opened.

The score runs from 0 to 100. The model supplies {risk.model_weight:.0%} and the rules supply the
rest. It ranks the evidence found. It is not the probability of a scam.

| Category | Score |
| --- | --- |
| Low Risk | 0 to {risk.medium - 1:g} |
| Medium Risk | {risk.medium:g} to {risk.high - 1:g} |
| High Risk | {risk.high:g} to {risk.critical - 1:g} |
| Critical Risk | {risk.critical:g} to 100 |
"""
    )
    st.subheader("Results on held-out test data")
    st.table(
        [
            {
                "Model": label,
                "Rows": f"{test['rows']:,}",
                "Precision": f"{test['precision']:.1%}",
                "Recall": f"{test['recall']:.1%}",
                "F1": f"{test['f1']:.1%}",
            }
            for label, test in (
                ("Messages", _metrics("text_metrics.json")["test"]),
                ("Web addresses", _metrics("url_metrics.json")["test"]),
            )
        ]
    )
    st.markdown(
        f"""
Expect lower accuracy in daily use. Some scams are rated Low, and on {external["rows"]:,} genuine
bank alert formats {external["Medium Risk"]:.0%} were rated Medium. The models work best in English.

[Read the full evaluation]({REPOSITORY}/blob/main/docs/model_evaluation.md)
"""
    )


def about_page() -> None:
    st.title("About FraudLens")
    st.markdown(
        f"""
FraudLens helps people pause and check a suspicious message or link before they click, reply or
pay. It is designed, built and maintained by **{AUTHOR}**.

This is the Streamlit version. The [main web app](https://fraudlens-bxsd.onrender.com) uses the
same models and rules.

### Privacy
- Checks run in the server's memory. Nothing is written to disk or used for training.
- Your message and its result stay in memory while this session is open.
- History keeps results only. A masked excerpt is added only if you tick the box.
- The hosting provider may keep its own visitor and request logs.

### If you have paid or shared details
Call your bank first. In India, call 1930 or use the
[National Cyber Crime Reporting Portal](https://cybercrime.gov.in/). FraudLens cannot file a
complaint for you.

### Credits
Dataset authors and licences are listed in the
[data sources]({REPOSITORY}/blob/main/docs/data_sources.md).
"""
    )
