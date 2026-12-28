"""Keeps the phishing host list current while the app runs.

The bundled snapshot is always loaded first. A background thread then fetches the
public list and swaps it in. If the download fails, the last good list stays. The
request contains nothing about users or what they check.
"""

import logging
import threading
import urllib.request
from array import array
from datetime import UTC, datetime

import numpy as np

from ml.reputation import HostList, host_hash

logger = logging.getLogger("fraudlens")
BASE_URL = (
    "https://raw.githubusercontent.com/Phishing-Database/Phishing.Database/master/"
    "phishing-domains-ACTIVE/phishing-domains-ACTIVE{part}.txt"
)
PARTS = (1, 2)
MIN_HOSTS = 100_000  # a shorter list means a broken or renamed download


def download_hashes() -> np.ndarray:
    hashes = array("Q")
    for part in PARTS:
        with urllib.request.urlopen(BASE_URL.format(part=part), timeout=60) as response:
            for line in response:
                host = line.decode("utf-8", "ignore").strip().lower().removeprefix("www.")
                if "." in host:
                    hashes.append(host_hash(host))
    return np.unique(np.frombuffer(hashes, dtype=np.uint64))


def refresh(phishing: HostList, popular: HostList) -> bool:
    """Replace the phishing list with today's version. Returns False if it was kept."""
    try:
        hashes = download_hashes()
    except OSError as error:
        logger.warning("phishing list not refreshed: %s", type(error).__name__)
        return False
    if len(hashes) < MIN_HOSTS:
        logger.warning("phishing list not refreshed: only %d hosts received", len(hashes))
        return False
    hashes = hashes[~np.isin(hashes, popular.hashes)]
    phishing.replace(hashes, f"{datetime.now(UTC):%d %B %Y}")
    logger.info("phishing list refreshed: %d hosts", len(hashes))
    return True


def start_refresher(phishing: HostList, popular: HostList, every_hours: float) -> threading.Event:
    """Refresh now and then on a schedule. Set the returned event to stop."""
    stop = threading.Event()

    def loop() -> None:
        while not stop.is_set():
            succeeded = refresh(phishing, popular)
            stop.wait(3600 * (every_hours if succeeded else min(1, every_hours)))

    threading.Thread(target=loop, name="phishing-list-refresh", daemon=True).start()
    return stop
