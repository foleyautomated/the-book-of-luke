"""Download the raw public-domain sources listed in sources.tsv into archive/_raw/.

Run from the repo root:  python tools/archive/fetch.py
Files that already exist are skipped. Then run build.py to regenerate the archive.
"""
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "archive" / "_raw"

for line in (Path(__file__).parent / "sources.tsv").read_text(encoding="utf-8").splitlines():
    if not line.strip():
        continue
    dest, url = line.split("\t")
    path = RAW / dest
    if path.exists():
        continue
    path.parent.mkdir(parents=True, exist_ok=True)
    print("fetching", dest)
    req = urllib.request.Request(url, headers={"User-Agent": "luke-study-archive/1.0"})
    with urllib.request.urlopen(req, timeout=300) as r:
        path.write_bytes(r.read())
