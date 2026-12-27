"""Build data/processed/urls.csv.gz from the raw URL lists.

Usage: python -m ml.data.build_url

Both classes mix bare addresses with deep links. If every legitimate URL were a
bare homepage, a model would learn "has a path" instead of "is phishing".
"""

import json

import numpy as np
import pandas as pd

from ml.data.grouping import group_split
from ml.data.sources import PROCESSED_DIR, RAW_DIR
from ml.url.parse import InvalidURL, parse_url

SEED = 42
PER_SOURCE = 20_000
MAX_PER_DOMAIN = 10


def load_sources() -> pd.DataFrame:
    crux = pd.read_csv(RAW_DIR / "crux_top_origins.csv.gz")
    lists = {
        ("pdd_legitimate", 0): json.loads((RAW_DIR / "pdd_legitimate.json").read_text()),
        ("crux_top_sites", 0): crux["origin"].tolist(),
        ("pdd_phishing", 1): json.loads((RAW_DIR / "pdd_phishing.json").read_text()),
        ("phishing_database", 1): (RAW_DIR / "phishing_db_links.txt").read_text().splitlines(),
    }
    frames = [
        pd.DataFrame({"url": urls, "source": source, "label": label})
        for (source, label), urls in lists.items()
    ]
    return pd.concat(frames, ignore_index=True)


def describe(url: str) -> tuple[str, str] | None:
    """Return (registered domain, canonical form), or None when not a web address."""
    try:
        parsed = parse_url(url)
    except InvalidURL:
        return None
    host = parsed.host.removeprefix("www.")
    canonical = f"{host}{parsed.path.rstrip('/')}?{parsed.query}".rstrip("?")
    return parsed.registered_domain, canonical


def main() -> None:
    data = load_sources()
    print("raw rows\n", data.groupby(["source", "label"]).size(), sep="")
    data = data.sample(frac=1, random_state=SEED).groupby("source").head(PER_SOURCE * 3)

    details = data.url.map(describe)
    data = data[details.notna()].copy()
    data["domain"], data["canonical"] = zip(*details.dropna(), strict=True)

    conflicting = data.groupby("canonical").label.transform("nunique") > 1
    data = data[~conflicting].drop_duplicates("canonical")
    data = data.groupby(["domain", "label"]).head(MAX_PER_DOMAIN)
    data = data.groupby("source").head(PER_SOURCE).reset_index(drop=True)

    groups = data.groupby("domain").ngroup().to_numpy()
    data["split"] = group_split(groups, data.label.to_numpy(), SEED)
    print("\nfinal rows\n", data.groupby(["source", "label", "split"]).size().unstack(), sep="")
    has_path = data.canonical.str.contains("/")
    print("\nshare with a path\n", has_path.groupby(data.source).mean().round(3), sep="")
    assert np.all(data.groupby("domain").split.nunique() == 1)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    data.drop(columns="canonical").to_csv(PROCESSED_DIR / "urls.csv.gz", index=False)


if __name__ == "__main__":
    main()
