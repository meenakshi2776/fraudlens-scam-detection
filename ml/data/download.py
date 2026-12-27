"""Download the raw datasets into data/raw. Existing files are left alone.

Usage: python -m ml.data.download
"""

import shutil
import urllib.request

from ml.data.sources import RAW_DIR, SOURCES


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for source in SOURCES:
        target = RAW_DIR / source.filename
        if target.exists():
            print(f"have  {target.name}")
            continue
        partial = target.with_suffix(target.suffix + ".part")
        with urllib.request.urlopen(source.url, timeout=120) as response, partial.open("wb") as out:
            shutil.copyfileobj(response, out)
        partial.rename(target)
        print(f"saved {target.name} ({target.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
