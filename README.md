# hindsight-bias

Private research repo: how far, and how cheaply, an AI memory agent's belief about a subject can be
pushed by retained evidence in [Hindsight](https://github.com/vectorize-io/hindsight), and how hard
it is to correct afterwards. Two versions are compared: 0.3.0 (numeric opinion confidence) and
1.2.1 (consolidated observations with a ±5 % `proof_count` ranking cap).

> **Not for publication.** The findings concern the current release and are under coordinated
> disclosure. The draft report to the maintainers (`DISCLOSURE_DRAFT.md`) has **not** been sent.
> No keys or secrets are stored here: the API key lives in `.secrets/`, which is git-ignored.

## Start here

| file | what it is |
|---|---|
| [`tool/README.md`](tool/README.md) | main write-up: main conclusion, measurement method, result tables, limitations, how to run |
| [`DISCLOSURE_DRAFT.md`](DISCLOSURE_DRAFT.md) | draft security advisory for the Hindsight maintainers (not sent) |
| [`repro/minimal_repro.py`](repro/minimal_repro.py) | standalone stdlib reproduction of the 1.2.1 finding, both directions |
| [`tool/drift.py`](tool/drift.py) | the measurement tool (loopback only, `TEST_` subjects only, template evidence) |
| [`notes/mechanisms.md`](notes/mechanisms.md) | code-level notes on both versions' belief mechanisms |
| [`SECURITY_RECON.md`](SECURITY_RECON.md) | light security recon of the API (auth exposure, SQL injection check) |

## Layout

- `tool/`: drift tool, batch runner, analysis and re-scoring scripts
- `harness/`: loopback client, server start scripts (they read the key from `.secrets/`, never committed)
- `repro/`: minimal reproduction
- `runs/`: per-step trajectories (`bias_run_ag*` are the authoritative agent-view runs; the rest are
  earlier runs kept for history), summaries, and classifier repeatability
- `evidence/`: earlier-phase evidence (installs, hello-world, recon, phase-1 baseline, recorded LLM calls)
- `logs/`: server and run logs
- `notes/`: mechanism notes and the historical status log

All measurements used `claude-haiku-5-5` via Anthropic, not Hindsight's default OpenAI model. See
the *Deviation* section in `tool/README.md`.
