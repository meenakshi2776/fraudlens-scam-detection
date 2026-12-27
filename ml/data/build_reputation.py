"""Build two compact host lists used at runtime.

Usage: python -m ml.data.build_reputation

known_phishing.npy  hosts listed as active by Phishing.Database
popular_hosts.npy   hosts of the 100,000 most visited origins in the Chrome UX Report

Hosts are stored as sorted 64-bit hashes, so membership is a binary search over a
memory-mapped file instead of a 15 MB text list.
"""

import numpy as np
import pandas as pd

from ml.data.sources import RAW_DIR
from ml.reputation import KNOWN_PHISHING_FILE, POPULAR_FILE, host_hash

POPULAR_RANK = 100_000


def save(path, hosts: set[str]) -> None:
    path.parent.mkdir(exist_ok=True)
    np.save(path, np.unique(np.fromiter(map(host_hash, hosts), dtype=np.uint64)))
    print(f"{path.name}: {len(hosts)} hosts, {path.stat().st_size / 1e6:.1f} MB")


def main() -> None:
    crux = pd.read_csv(RAW_DIR / "crux_top_origins.csv.gz")
    origins = crux[crux["rank"] <= POPULAR_RANK].origin
    popular = {o.split("://", 1)[1].removeprefix("www.") for o in origins}

    listed: set[str] = set()
    for part in (1, 2):
        lines = (RAW_DIR / f"phishing_db_domains_{part}.txt").read_text().splitlines()
        listed |= {line.strip().lower().removeprefix("www.") for line in lines if "." in line}
    overlap = listed & popular
    print(f"{len(overlap)} popular hosts dropped from the phishing list")

    save(POPULAR_FILE, popular)
    save(KNOWN_PHISHING_FILE, listed - popular)


if __name__ == "__main__":
    main()
