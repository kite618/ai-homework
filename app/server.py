"""Lightweight HTTP backend for the KG-MHQA demo front-end.

Only the Python standard library is used, so the demo runs with:

    python app/server.py --port 8000

and then open http://127.0.0.1:8000 in a browser.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.kg import KnowledgeGraph  # noqa: E402
from src.pipeline import QAEngine  # noqa: E402

STATIC_DIR = os.path.join(ROOT, "app", "static")

KG: KnowledgeGraph | None = None
ENGINE: QAEngine | None = None


class Handler(BaseHTTPRequestHandler):
    server_version = "KG-MHQA/1.0"

    def log_message(self, fmt, *args):  # quieter console
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    # ------------------------------------------------------------------ GET
    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            self._serve_file("index.html", "text/html; charset=utf-8")
        elif path == "/api/stats":
            self._json({
                "kg": KG.stats() if KG else {},
                "relations": KG.relations if KG else [],
            })
        else:
            self.send_error(404)

    # ----------------------------------------------------------------- POST
    def do_POST(self):
        path = urlparse(self.path).path
        if path != "/api/query":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", 0))
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
        except json.JSONDecodeError:
            self._json({"error": "invalid json"}, status=400)
            return

        question = (payload.get("question") or "").strip()
        hop = int(payload.get("hop") or 1)
        method = payload.get("method") or "hybrid"
        if not question:
            self._json({"error": "question is empty"}, status=400)
            return
        if ENGINE is None:
            self._json({"error": "knowledge graph is not loaded"}, status=503)
            return
        hop = max(1, min(3, hop))
        result = ENGINE.answer(question, hop, method=method)
        self._json(result)

    # -------------------------------------------------------------- helpers
    def _serve_file(self, name: str, content_type: str) -> None:
        full = os.path.join(STATIC_DIR, name)
        if not os.path.exists(full):
            self.send_error(404)
            return
        with open(full, "rb") as fh:
            body = fh.read()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, status: int = 200) -> None:
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    global KG, ENGINE
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--kg", default=os.path.join(ROOT, "data", "metaqa", "kb", "kb.txt"))
    args = ap.parse_args()

    if not os.path.exists(args.kg):
        print("knowledge graph not found:", args.kg)
        print("run:  python data/download.py")
        sys.exit(1)

    print("loading knowledge graph ...")
    KG = KnowledgeGraph.load(args.kg)
    ENGINE = QAEngine(KG)
    print("loaded:", KG.stats())
    print(f"serving on http://127.0.0.1:{args.port}")

    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nbye")


if __name__ == "__main__":
    main()
