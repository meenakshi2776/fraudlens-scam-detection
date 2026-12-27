"""Offline lookups against the host lists produced by ml.data.build_reputation."""

import hashlib
from pathlib import Path

import numpy as np

MODELS_DIR = Path(__file__).resolve().parents[1] / "models"
KNOWN_PHISHING_FILE = MODELS_DIR / "known_phishing.npy"
POPULAR_FILE = MODELS_DIR / "popular_hosts.npy"
SNAPSHOT_DATE = "26 December 2026"


def host_hash(host: str) -> int:
    return int.from_bytes(hashlib.blake2b(host.encode(), digest_size=8).digest(), "big")


class HostList:
    def __init__(self, path: Path) -> None:
        self._hashes = np.load(path, mmap_mode="r")

    def __contains__(self, host: str) -> bool:
        value = np.uint64(host_hash(host.removeprefix("www.")))
        position = int(np.searchsorted(self._hashes, value))
        return position < len(self._hashes) and self._hashes[position] == value

    def __len__(self) -> int:
        return len(self._hashes)
