import sqlite3
import time

import pytest

from app.database import Database
from app.services.history import History, make_excerpt, mask_sensitive


@pytest.fixture
def database(tmp_path):
    return Database(tmp_path / "nested" / "history.db")


@pytest.fixture
def history(database):
    return History(database, keep_hours=24)


@pytest.fixture
def scam(engine):
    return engine.messages.analyse("You have won a lottery. Pay the processing fee now.")


@pytest.fixture
def link(engine):
    return engine.urls.analyse("https://example.com")


def test_add_and_read_back(history, scam):
    scan_id = history.add("token", scam, None)
    (saved,) = history.search("token")
    assert saved["id"] == scan_id
    assert saved["category"] == scam.category
    assert saved["indicators"] == [i.title for i in scam.indicators]
    assert saved["excerpt"] is None


def test_sessions_are_isolated(history, scam):
    scan_id = history.add("alice", scam, None)
    assert history.search("bob") == []
    assert history.delete("bob", scan_id) is False
    assert len(history.search("alice")) == 1


def test_search_and_filters(history, scam, link):
    history.add("t", scam, "lottery win")
    history.add("t", link, "example.com")
    assert len(history.search("t")) == 2
    assert [s["kind"] for s in history.search("t", kind="url")] == ["url"]
    assert [s["kind"] for s in history.search("t", category=scam.category)] == ["message"]
    assert len(history.search("t", query="LOTTERY")) == 1
    assert history.search("t", query="100%_") == []


def test_delete_one_and_clear(history, scam):
    first = history.add("t", scam, None)
    history.add("t", scam, None)
    history.add("other", scam, None)
    assert history.delete("t", first) is True
    assert history.delete("t", first) is False
    assert history.clear("t") == 1
    assert len(history.search("other")) == 1


def test_old_scans_expire(history, database, scam):
    history.add("t", scam, None)
    with database.connect() as connection:
        connection.execute("UPDATE scans SET created_at = ?", (time.time() - 25 * 3600,))
    assert history.search("t") == []


def test_session_token_is_not_stored(history, database, scam):
    history.add("secret-token", scam, None)
    with database.connect() as connection:
        assert connection.execute("SELECT session_key FROM scans").fetchone()[0] != "secret-token"


def test_failed_write_is_rolled_back(database):
    with pytest.raises(sqlite3.IntegrityError), database.connect() as connection:
        connection.execute(
            "INSERT INTO scans VALUES ('1','s',1,'other','Low Risk',1,0,'[]','[]',NULL)"
        )
    with database.connect() as connection:
        assert connection.execute("SELECT COUNT(*) FROM scans").fetchone()[0] == 0


def test_masking():
    masked = mask_sensitive("Call 9876543210 or a.b@bank.in, http://x.example/reset?t=abc")
    assert "9876543210" not in masked
    assert "a.b@bank.in" not in masked
    assert "abc" not in masked


def test_excerpts_are_short_and_urls_keep_only_the_host():
    assert len(make_excerpt("message", "word " * 100, {})) <= 120
    assert (
        make_excerpt("url", "https://example.com/private?t=1", {"host": "example.com"})
        == "example.com"
    )
