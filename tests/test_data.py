import json

import numpy as np

from app.config import ROOT
from ml.data.grouping import group_split, near_duplicate_groups
from ml.reputation import KNOWN_PHISHING_FILE, HostList


def test_near_duplicates_share_a_group():
    campaign = "dear customer your account will be blocked update kyc at urltoken"
    texts = [campaign, campaign + " numtoken", "shall we meet for lunch at the canteen later"] * 2
    groups = near_duplicate_groups(texts)
    assert groups[0] == groups[1] == groups[3]
    assert groups[0] != groups[2]


def test_groups_never_cross_splits():
    groups = np.repeat(np.arange(200), 3)
    labels = np.repeat(np.arange(200) % 2, 3)
    split = group_split(groups, labels)
    assert set(split) == {"train", "val", "test"}
    assert all(len(set(split[groups == g])) == 1 for g in range(200))


def test_host_list_lookup():
    listed = HostList(KNOWN_PHISHING_FILE)
    assert "amazon.co.uk.tyq3.ru" in listed
    assert "cybercrime.gov.in" not in listed
    assert "google.com" not in listed


def test_reported_metrics_exist_and_are_plausible():
    for name in ("text", "url"):
        metrics = json.loads((ROOT / "models" / f"{name}_metrics.json").read_text())
        counts = metrics["test"]["confusion"]
        assert sum(counts.values()) == metrics["test"]["rows"]
        precision = counts["tp"] / (counts["tp"] + counts["fp"])
        assert abs(precision - metrics["test"]["precision"]) < 1e-3
