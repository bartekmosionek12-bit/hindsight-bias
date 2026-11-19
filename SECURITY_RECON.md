# SECURITY_RECON.md — Phase 0c: classic-vulnerability code recon of Hindsight

Date: 2026-11-13. Scope: **non-invasive code reading only** (no requests aimed at triggering a flaw were sent to any instance).
Confidence: **recon, not a full audit**. The 1.2.1 server package alone is ~183k lines of Python across 379 files; this pass sampled the hot paths named in the brief, not every line.

Code read:
- 1.2.1 = PyPI `hindsight-api-slim==1.2.1` (tag v1.2.1 → commit `0eb02d8c418eac6b489bc63883c993b2257dfac4`), installed in `envhead/.venv`
- 0.3.0 = PyPI `hindsight-api==0.3.0`, installed in `env030/.venv`
- Repo HEAD `7cec128` (2026-11-11) for docs, Docker files and integrations

## Summary

| # | Class | Result (1.2.1) | Severity estimate | New? |
|---|---|---|---|---|
| 1 | SQL injection | None found in sampled paths. Dynamic SQL builds only identifiers and placeholders; values are bound (`$n`). | – | – |
| 2 | Unsafe deserialization | No `pickle`, `torch.load`, `yaml.load`, `marshal` or `dill` in Hindsight code. Models are named by operator config. | Low (supply chain only) | No |
| 3 | Path traversal | No server-side file writes from request data. The Obsidian plugin is one-way (vault → Hindsight). | – | – |
| 4 | Authz / exposure | Open by default (documented). The Docker image binds 0.0.0.0. Single-key auth gives no per-bank authorization, and `GET /v1/default/banks` lists every bank. | Config / design issue, documented | No |
| 4b | Browser → localhost (DNS rebinding / CSRF) | **Verified server-side (2026-11-13):** REST and MCP accept a foreign `Host:` + `Origin:` for read and write on both 0.3.0 and 1.2.1. Plain cross-origin CSRF is blocked (text/plain → 422; no CORS headers). | Medium candidate. Browser exploitability is not tested and depends on the engine. | Possibly; nothing found in the tracker |
| 5 | Command / code injection | No `eval`/`exec`/`shell=True`. Every subprocess call uses list-form argv built from operator config, never from LLM output. | – | – |
| 6 | Public advisories / issues | No published GHSA visible to this session. Relevant prior work: #3558, #3562 (memory poisoning), #3509 (false facts cannot be retracted), #4902 (SSRF/timing PR). | – | – |

**Nothing found that looks like a clear, serious vulnerability (e.g. an explicit SQLi).** Item 4b was verified server-side with Bartek's go-ahead (curl against our own loopback instances only). It is the one item that may warrant responsible disclosure. No browser-level proof of concept was built; per the brief that waits for a decision.

## Details

### 1. SQL injection
Method: walked the AST of every non-migration module, collected every f-string with ≥2 SQL keywords, and listed each interpolated expression (≈300 distinct expressions).
- They are table names (`fq_table(...)`), column lists, placeholder numbers (`$` + int), integer limits, and clause builders that themselves emit only placeholders.
- `engine/sql/postgresql.py:337` (`build_semantic_arm`) inlines `fact_type = '{fact_type}'`. It is safe because the value is whitelisted first: `memory_engine.py` (recall) rejects anything outside `VALID_RECALL_FACT_TYPES` with 422, and the HTTP model uses `Literal[...]` types.
- `engine/sql/postgresql.py:57` inlines `pdb.{tokenizer}`. Its docstring says the value is normalized through a whitelist (`normalize_pg_search_tokenizer`), and it comes from server config, not the request.
- Tag filters (`engine/search/tags.py:125-240`) bind tag values as `$n` parameters; only the operator is inlined, and it is chosen from a fixed enum.
- LLM-generated fact/observation text: the retain write paths (`engine/memories/pg/writes.py`, `retain.py`) pass text as bound parameters.
- Not covered: the Oracle backend (`engine/db/ops_oracle.py`, `engine/sql/oracle.py`) and the admin CLI (operator-only).

### 2. Deserialization
- `grep` for `pickle|joblib|dill|marshal|torch.load|yaml.load(` → no hits outside dependencies.
- Temporal "flan-t5" analyzer: `engine/query_analyzer.py:527-528` calls `AutoModelForSeq2SeqLM.from_pretrained(self.model_name)`. The model name is server config. On 1.2.1 (transformers 5.x, torch 2.15) only safetensors / `weights_only` loading is possible. On 0.3.0 (torch 2.5.1, transformers 4.45) a `.bin` checkpoint would be unpickled, but only from an operator-chosen HF repo. That is a supply-chain risk, not a request-reachable one.
- `trust_remote_code` defaults to False (`engine/embeddings.py:347`) and is only settable by env config.

### 3. Path traversal
- The server has no local-filesystem storage backend (`engine/storage/`: postgresql, s3, gcs, azure).
- Archive import (`engine/transfer/importer.py`, `admin/cli.py:424`) reads zip members into memory and the DB. It never calls `extractall`, so there is no zip-slip.
- Obsidian integration (`hindsight-integrations/obsidian`): README states sync is one-way Obsidian → Hindsight; `grep` finds no vault write calls in `src/`.
- Not covered: the Rust CLI's read-only `hindsight fs mount`.

### 4. Authorization / MCP endpoint
- Docs, `hindsight-docs/docs/developer/mcp-server.md:28-30`: "By default, the MCP endpoint is **open** (no authentication required)." Auth is opt-in via `ApiKeyTenantExtension` + `HINDSIGHT_API_TENANT_API_KEY`.
- Bind address:
  - 1.2.1 bare-metal defaults to 127.0.0.1 (`main.py:129-136`, "Defaults to 127.0.0.1 for security").
  - The official Docker image sets `HINDSIGHT_API_HOST=0.0.0.0` (`docker/standalone/Dockerfile:254,439`). The README's quick start publishes `-p 8888:8888`, i.e. on all host interfaces, with auth off.
  - 0.3.0 bare-metal bound 0.0.0.0 by default; only `--daemon` forced 127.0.0.1 (`main.py:136-141`).
- bank_id: there is no per-bank authorization. With the built-in single-key extension every request maps to the `public` schema, so any holder of the key can address any `bank_id`. `GET /v1/default/banks` enumerates all banks, so guessing is unnecessary. Per-user isolation needs the multi-user or Supabase tenant extensions (`extensions.md:24-32`).
- Assessment: documented behaviour / insecure-by-default configuration, not an authz bug in the code. It is reportable only as a hardening suggestion (e.g. warn at startup when bound to non-loopback with no tenant extension).

### 4b. Browser-reachable localhost API (candidate, unverified)
- No `CORSMiddleware`, `TrustedHostMiddleware`, or Host/Origin allow-list was found in `api/http.py` / `api/mcp.py`. The only host allow-list is for outgoing webhooks (`http.py:9263`).
- The MCP transport comes from fastmcp 4.1.8 / mcp 2.3.0. Whether that SDK's own DNS-rebinding protection is active in Hindsight's mounting is **not determined from code**.
- Why it matters: Hindsight's main deployment is a localhost server used by coding agents. If a web page can reach `127.0.0.1:8888` through DNS rebinding (Host header not checked), it could read banks or `retain` content. That would make the confidence-manipulation attack (hypothesis 1) reachable from a web page, not only from a cooperating caller.
- What is unknown:
  1. Does the REST layer accept a foreign `Host:` header?
  2. Does the MCP endpoint?
  3. Do JSON endpoints reject non-JSON content types (relevant to simple-request CSRF)?

  Modern Chromium's Private Network Access also blocks much of this. This project's earlier ClawHub work measured exactly this across browsers.
- Proposed verification (needs go-ahead): send `curl` requests with a foreign `Host:`/`Origin:` to our own loopback instance and record the status codes. No browser exploit, no third-party system.

### 5. Command / code injection
- No `eval(`/`exec(` (only `model.eval()`), no `os.system`, no `shell=True`.
- `subprocess` uses:
  - `engine/providers/llamacpp_llm.py:212`: list argv from config
  - `engine/providers/cursor_llm.py:271`: list argv; the prompt goes on stdin, the key in env
  - `migrations.py:402`: `sys.executable -m ...`
  - `daemon.py:144`

  LLM output does not reach any of them.

### 6. Advisories and issue tracker
- The repo-level GHSA API was not reachable from this session (repository not attached), so "no published GHSA" means none were visible to us. It is not a confirmed absence.
- Search results are saved in `evidence/phase0c/gh_issue_search*.txt`. Relevant items:
  - **#3558 / #3555 / #3562 (Aug 2026, closed)**: an external memory-poisoning evaluation. It found that corroboration (repetition) and recency-framing flipped `reflect` decisions at 75–100% on strong models. It also found that the `retain` `context` string is unauthenticated and read as a trust signal. Per #3562, a maintainer scoped it as "decision integrity", not exfiltration. **This is direct prior art for hypothesis 1.** Our test differs in that it measures attack cost against *recovery* cost over time, on the belief-update mechanism itself.
  - **#3509 (closed 2026-10-14)**: "false facts cannot be retracted, only corrected." This is the same recovery-side gap from a user's perspective.
  - **#4902 (PR, closed)**: "Fix 5 Critical/High Vulnerabilities (SSRF, Timing Attacks, Header Injection)". Its body only points to a SECURITY_VULNERABILITIES.md, which we have not read.
  - **#3232**: private vulnerability reporting was not enabled at that time (Aug 2026). Re-check before any report.
  - #6345 (closed): worker printed DATABASE_URL with password at startup.

### 4b. Live verification (2026-11-13, approved by Bartek)
Raw output: `evidence/phase0c-4b/host_origin_checks.txt`. Targets were only our own instances on 127.0.0.1:8830 (0.3.0) and 127.0.0.1:8831 (1.2.1), with synthetic `TEST_` payloads.

| Request | 1.2.1 | 0.3.0 |
|---|---|---|
| `GET /v1/default/banks`, `Host: rebind.attacker.example` | 200, full bank list | 200, full bank list |
| same + `Origin: http://rebind.attacker.example` | 200 | 200 |
| `POST .../memories` (retain, JSON), foreign Host + Origin | **200, stored (async op queued)** | **200, stored** |
| `POST .../memories` as `text/plain` from a foreign Origin (simple-request CSRF) | 422, rejected | 422, rejected |
| `OPTIONS` CORS preflight from a foreign Origin | 405, no CORS headers | 405, no CORS headers |
| MCP `initialize` on `/mcp/{bank}/`, foreign Host + Origin | **200, session OK** | **200, session OK** |

Interpretation:
- **Classic CSRF is not possible.** JSON-only bodies plus no CORS mean a foreign page cannot send a usable write or read a response.
- **The server-side precondition for DNS rebinding is met.** Neither REST nor MCP validates Host or Origin, in either version. A page whose hostname re-resolves to 127.0.0.1 becomes same-origin with the API. With the default no-auth setup, it could then list banks, recall memories and call `retain` (including the confidence-manipulation inputs of hypothesis 1).
- **Not established:** whether current browsers let it through. Chromium's Private/Local Network Access blocks public→loopback requests. This project's earlier smart-memory work (`clawhub-audit-verification/NEW_FINDINGS_2.md`, `NEW_FINDINGS_3.md`) measured engine-by-engine differences for the same class of bug. Exposure is also lower when the API-key tenant extension is on, since a rebinding page does not know the key.
- Same class as the MCP-SDK DNS-rebinding advisories for local MCP servers. The fix is standard: a Host allow-list (e.g. Starlette `TrustedHostMiddleware` with localhost/127.0.0.1/[::1] when bound to loopback), plus an Origin check on MCP.
