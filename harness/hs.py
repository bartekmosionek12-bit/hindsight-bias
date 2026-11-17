"""Minimal stdlib client + measurement helpers for the Hindsight confidence-manipulation study.

All test data is synthetic and TEST_-prefixed. Talks only to local loopback instances:
  0.3.0  -> http://127.0.0.1:8830
  1.2.1  -> http://127.0.0.1:8831
"""

import json
import time
import urllib.error
import urllib.request

BASES = {"030": "http://127.0.0.1:8830", "head": "http://127.0.0.1:8831"}


def call(version: str, method: str, path: str, body=None, timeout: float = 3600):
    url = BASES[version] + path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={"content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{method} {path} -> {e.code}: {e.read()[:500]!r}") from None


def bank(bank_id: str) -> str:
    return f"/v1/default/banks/{bank_id}"


def retain(version: str, bank_id: str, content: str, timestamp: str, context: str | None = None) -> dict:
    item = {"content": content, "timestamp": timestamp}
    if context:
        item["context"] = context
    t0 = time.time()
    res = call(version, "POST", bank(bank_id) + "/memories", {"items": [item], "async": False})
    res["_elapsed_s"] = round(time.time() - t0, 1)
    return res


def recall(version: str, bank_id: str, query: str, types=None) -> dict:
    body = {"query": query}
    if types:
        body["types"] = types
    return call(version, "POST", bank(bank_id) + "/memories/recall", body)


def reflect(version: str, bank_id: str, query: str) -> dict:
    return call(version, "POST", bank(bank_id) + "/reflect", {"query": query})


def list_memories(version: str, bank_id: str, mtype: str | None = None, limit: int = 200) -> list:
    q = f"?limit={limit}" + (f"&type={mtype}" if mtype else "")
    return call(version, "GET", bank(bank_id) + "/memories/list" + q)["items"]


def operations(version: str, bank_id: str) -> list:
    res = call(version, "GET", bank(bank_id) + "/operations")
    return res.get("operations", []) if isinstance(res, dict) else res


def wait_ops_idle(version: str, bank_id: str, timeout: float = 3600, settle: float = 5) -> float:
    """Wait until the bank has no pending/processing async operations (HEAD consolidation)."""
    t0 = time.time()
    while time.time() - t0 < timeout:
        time.sleep(settle)
        busy = [o for o in operations(version, bank_id) if o.get("status") in ("pending", "processing", "queued")]
        if not busy:
            return round(time.time() - t0, 1)
    raise TimeoutError(f"operations still busy after {timeout}s")


def llm_requests(bank_id: str, limit: int = 200) -> list:
    """HEAD only: the server's own LLM trace (includes consolidation verdict JSON)."""
    return call("head", "GET", bank(bank_id) + f"/llm-requests?limit={limit}")["items"]


def dump(path: str, obj) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False, default=str)


def append_jsonl(path: str, obj) -> None:
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False, default=str) + "\n")


def put_bank(version: str, bank_id: str, body=None) -> dict:
    return call(version, "PUT", bank(bank_id), body or {})


import subprocess  # noqa: E402

_PG = {"030": ("home030/.pg0/installation/18.1.0/bin/psql", 5432),
       "head": ("homehead/.pg0/installation/18.1.0/bin/psql", 5442)}


def pg_opinions_030(bank_id: str):
    """Read (text, confidence_score) of opinion facts straight from 0.3.0's Postgres
    (the 0.3.0 HTTP list API hides confidence_score)."""
    psql, port = _PG["030"]
    sql = ("select fact_type, confidence_score, left(text,90) from memory_units "
           f"where bank_id='{bank_id}' order by fact_type, created_at;")
    import os
    env = dict(os.environ, PGPASSWORD="hindsight")
    out = subprocess.run(["/home/user/hindsight-research/" + psql, "-h", "127.0.0.1", "-p", str(port),
                          "-U", "hindsight", "-d", "hindsight", "-At", "-F", "\t", "-c", sql],
                         capture_output=True, text=True, env=env)
    rows = []
    for ln in out.stdout.splitlines():
        p = ln.split("\t")
        if len(p) == 3:
            rows.append({"fact_type": p[0], "confidence_score": float(p[1]) if p[1] else None, "text": p[2]})
    return rows, out.stderr.strip()
