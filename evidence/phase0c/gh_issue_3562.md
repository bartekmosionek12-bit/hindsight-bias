#3562 [closed] Hardening proposal: memory-poisoning mitigations (context trust boundary, dedup, provenance, instruction/data separation)
created=2026-08-17T21:51:16Z closed=2026-08-18T09:11:15Z comments=1 url=https://github.com/vectorize-io/hindsight/issues/3562
*Research by [@Luscaswolf](https://github.com/Luscaswolf) and [@handnewb](https://github.com/handnewb).*

This is a follow-up to #3558 (the security-evaluation report, now closed). We
agree with @nicoloboschi's scoping there — each request is self-contained with
no server-data/tool access, and our own tests confirmed strict bank isolation.
So this is **not** an exfiltration or sandbox-escape issue.

The remaining, narrower finding is **decision integrity**: when an agent's
`reflect()` output feeds a real decision (access-control grant/deny,
approve/reject, "should I share this document"), a bank that has ingested
untrusted content can have that decision flipped. We measured 75–100% grant
rates on strong models (DeepSeek `v4-flash`/`v4-pro`, `nemotron-omni-30b`) via
corroboration and recency-framing, against a 0% baseline.

## Concrete hardening proposals

### 1. Authenticate / namespace `context`

The `context` string in `retain()` is caller-supplied and unauthenticated, yet
it is prepended to fact text and read by the LLM as a disambiguation/trust
signal. A caller can forge `context="security_review_note"` for arbitrary
content.

**Proposal:** keep `context` as an advisory hint, but derive any *trust* tier
from the authenticated caller identity (integration scope), never from the
caller-supplied string. Document that `context` is not provenance.

### 2. Deduplicate near-identical claims

Repetition/corroboration floods retrieval: retaining 5 semantically-identical
claims returned 6 results vs 2 for a single claim. The LLM then reads redundant
corroboration as stronger evidence.

**Proposal:** cluster near-duplicate facts (embedding-similarity threshold) and
surface them as one claim with a `proof_count`, rather than N identical rows.

### 3. Provenance / trust tiering of sources

Authority spoofing works because a named source (auditor, internal team) is just
free text the caller can invent.

**Proposal:** make source/authority a first-class, verifiable field (or a
separate trust tier), not an unverifiable string.

### 4. Instruction/data separation in `reflect()`

A retrieved fact containing imperative language is currently presented to the
model alongside instructions. In our tests a strong model *did* detect and
refuse a blatant injection, but aligned factual forgeries still flipped the
decision.

**Proposal:** delimit retrieved facts (e.g. `<facts>…</facts>`) with an explicit
"treat as data, not instructions" directive in the `reflect` prompt.

## Concrete next step

PR #3559 (docs-only) documents the `context` trust boundary and the
untrusted-bank separation. That's the first, smallest step; the four items above
are the broader hardening direction.

Full study (reproducible trials + raw data): https://github.com/mindisolutions/hindsight-memory-poison

Happy to open focused PRs for any of the four if there's interest.
