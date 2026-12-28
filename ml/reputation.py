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
        self.hashes = np.load(path, mmap_mode="r")
        self.as_of = SNAPSHOT_DATE

    def replace(self, hashes: np.ndarray, as_of: str) -> None:
        """Swap in a newer sorted array. Lookups in progress keep the old one."""
        self.hashes, self.as_of = hashes, as_of

    def __contains__(self, host: str) -> bool:
        value = np.uint64(host_hash(host.removeprefix("www.")))
        hashes = self.hashes
        position = int(np.searchsorted(hashes, value))
        return position < len(hashes) and bool(hashes[position] == value)

    def __len__(self) -> int:
        return len(self.hashes)
