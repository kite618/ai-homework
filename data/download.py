"""Download the MetaQA (WikiMovies) knowledge base and question sets.

Source: https://github.com/yuyuz/MetaQA (mirrored on HuggingFace as
``camazlucas/MetaQA``).  Only the vanilla text questions are needed.

Usage:
    python data/download.py
"""
from __future__ import annotations

import os
import sys
import urllib.request

BASE = "https://huggingface.co/datasets/camazlucas/MetaQA/resolve/main"
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "metaqa")

FILES = {
    "kb/kb.txt": "kb/kb.txt",
    "1-hop/vanilla/qa_test.txt": "1-hop/qa_test.txt",
    "1-hop/vanilla/qa_dev.txt": "1-hop/qa_dev.txt",
    "2-hop/vanilla/qa_test.txt": "2-hop/qa_test.txt",
    "2-hop/vanilla/qa_dev.txt": "2-hop/qa_dev.txt",
    "3-hop/vanilla/qa_test.txt": "3-hop/qa_test.txt",
    "3-hop/vanilla/qa_dev.txt": "3-hop/qa_dev.txt",
}


def download(remote: str, local: str) -> None:
    url = f"{BASE}/{remote}"
    dst = os.path.join(ROOT, local)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        print("skip (exists):", local)
        return
    print("downloading:", url)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as resp, open(dst, "wb") as fh:
        while True:
            chunk = resp.read(1 << 16)
            if not chunk:
                break
            fh.write(chunk)
    print("  ->", dst, os.path.getsize(dst), "bytes")


def main() -> None:
    for remote, local in FILES.items():
        try:
            download(remote, local)
        except Exception as exc:  # pragma: no cover
            print("failed:", remote, exc, file=sys.stderr)
    print("done. data root:", ROOT)


if __name__ == "__main__":
    main()
