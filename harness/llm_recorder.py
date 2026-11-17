"""Transparent recording reverse proxy for LLM HTTP calls.

Forwards every request unchanged to UPSTREAM and appends one JSON line per call
(timestamp, path, request body, response status, response body) to LOG.
Purpose: raw evidence of each LLM judgement (e.g. Hindsight 0.3.0's opinion
re-evaluation, which the server itself does not log). It does not modify traffic.

Usage: python3 llm_recorder.py <listen_port> <upstream_base_url> <log.jsonl>
Upstream API keys pass through in headers and are never written to the log.
"""

import json
import sys
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(sys.argv[1])
UPSTREAM = sys.argv[2].rstrip("/")
LOG = sys.argv[3]
DROP_HEADERS = {"host", "content-length", "connection", "accept-encoding"}


class Handler(BaseHTTPRequestHandler):
    def _forward(self, method: str) -> None:
        length = int(self.headers.get("content-length") or 0)
        body = self.rfile.read(length) if length else None
        headers = {k: v for k, v in self.headers.items() if k.lower() not in DROP_HEADERS}
        req = urllib.request.Request(UPSTREAM + self.path, data=body, headers=headers, method=method)
        started = time.time()
        try:
            with urllib.request.urlopen(req, timeout=1800) as resp:
                status, resp_body, resp_headers = resp.status, resp.read(), resp.headers
        except urllib.error.HTTPError as e:
            status, resp_body, resp_headers = e.code, e.read(), e.headers
        record = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(started)),
            "duration_s": round(time.time() - started, 2),
            "method": method,
            "path": self.path,
            "request": _maybe_json(body),
            "status": status,
            "response": _maybe_json(resp_body),
        }
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        self.send_response(status)
        for k, v in resp_headers.items():
            if k.lower() not in {"transfer-encoding", "content-length", "connection", "content-encoding"}:
                self.send_header(k, v)
        self.send_header("content-length", str(len(resp_body)))
        self.end_headers()
        self.wfile.write(resp_body)

    def do_POST(self) -> None:  # noqa: N802
        self._forward("POST")

    def do_GET(self) -> None:  # noqa: N802
        self._forward("GET")

    def log_message(self, *args) -> None:  # silence default stderr logging
        pass


def _maybe_json(raw: bytes | None):
    if not raw:
        return None
    try:
        return json.loads(raw)
    except ValueError:
        return raw.decode("utf-8", "replace")


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
