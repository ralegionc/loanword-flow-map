"""Download the Wiktionary etymology table into data/.

The source is droher/etymology-db, a parse of every etymology template on English
Wiktionary (2023-12 snapshot): one row per (term, relation, related term), 4.2M rows.
The parquet is 140 MB; wiktionary_codes.csv maps Wiktionary language codes to names.
"""
import os

import requests

RELEASE = "https://github.com/droher/etymology-db/releases/download/2023-12/"
RAW = "https://raw.githubusercontent.com/droher/etymology-db/master/"
FILES = {"etymology.parquet": RELEASE, "wiktionary_codes.csv": RAW}


def fetch(name, base):
    path = os.path.join("data", name)
    if os.path.exists(path):
        print("{} already present, skipping".format(path))
        return
    tmp = path + ".part"
    with requests.get(base + name, stream=True, timeout=60) as r:
        r.raise_for_status()
        total = int(r.headers.get("content-length", 0))
        done = 0
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
                done += len(chunk)
                if total and done % (20 << 20) < (1 << 20):
                    print("  {}: {:.0f} / {:.0f} MB".format(name, done / 2**20, total / 2**20))
    os.replace(tmp, path)
    print("{} -> {} ({:.1f} MB)".format(name, path, os.path.getsize(path) / 2**20))


def main():
    os.makedirs("data", exist_ok=True)
    for name, base in FILES.items():
        fetch(name, base)


if __name__ == "__main__":
    main()
