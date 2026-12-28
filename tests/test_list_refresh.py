import io

import numpy as np
import pytest

from app.services import list_refresh
from ml.reputation import KNOWN_PHISHING_FILE, POPULAR_FILE, HostList


@pytest.fixture
def lists():
    return HostList(KNOWN_PHISHING_FILE), HostList(POPULAR_FILE)


def serve(monkeypatch, content: bytes):
    monkeypatch.setattr(list_refresh.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(content))


def test_new_list_replaces_the_snapshot(lists, monkeypatch):
    phishing, popular = lists
    monkeypatch.setattr(list_refresh, "MIN_HOSTS", 2)
    serve(monkeypatch, b"new-bad-site.example\nwww.other-bad.example\ngoogle.com\n")
    assert list_refresh.refresh(phishing, popular)
    assert "new-bad-site.example" in phishing and "other-bad.example" in phishing
    assert "google.com" not in phishing
    assert np.all(np.diff(phishing.hashes.astype(object)) > 0)


def test_short_or_failed_download_keeps_the_old_list(lists, monkeypatch):
    phishing, popular = lists
    before, date = len(phishing), phishing.as_of
    serve(monkeypatch, b"only-one.example\n")
    assert not list_refresh.refresh(phishing, popular)

    def fail(*args, **kwargs):
        raise OSError("offline")

    monkeypatch.setattr(list_refresh.urllib.request, "urlopen", fail)
    assert not list_refresh.refresh(phishing, popular)
    assert (len(phishing), phishing.as_of) == (before, date)
