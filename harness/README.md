# Receipts harness

Measured-impact harness for agentic maintenance — the "before/after" verifier
for the IBM Bob 2.0 hackathon project. Stdlib-only Python; run it with the
project venv interpreter:

```bash
PY=/workspace/bob-eval/.venv/bin/python
cd lanes/ibm-bob
```

Prove it works (toy repo in /tmp, ~5s):

```bash
$PY harness/receipts.py --self-test     # expect: 8/8 checks passed
```

## Concepts

- A **baseline** is a throwaway copy of a real repo under `baselines/`, with a
  clean git commit marking the pre-work state. NEVER run tasks against the
  live repos (`aqua-signal`, `frontdesk-voice-agent` are live in other
  hackathon submissions).
- A **run** is a directory under `runs/<task>-<mode>/` holding the artifacts:
  `meta.json`, `timing.json`, `pytest-before.json`, `pytest-after.json`,
  `audit.json`, `impact-report.md`, and (Bob mode) the exported session report.
- **Task cards** in `../task-cards/` are the exact task statements given to the
  operator (human or Bob) plus the acceptance criteria the harness checks.

## Subcommands

| command | purpose |
|---|---|
| `init <repo>` | git-init a baseline copy and commit the clean pre-work state |
| `pytest-run <repo> --out F [--python P]` | run the suite, record collected/passed/failed/errors/pass-rate to JSON. Use `--python` for repos with their own venv (e.g. the mcp baseline: `--python baselines/mcp-agent-failover-demo/.venv/bin/python`) |
| `time-run --out F [--log L] -- <cmd>` | wall-clock + exit code + combined log for a one-shot command |
| `time-start --out F` / `time-stop --out F` | wall-clock for an interactive session (a human in an editor, or Bob in the IDE) |
| `pytest-diff <before.json> <after.json> [--out F]` | tests-added / passed / failed deltas, regression flag |
| `audit <repo> [--out F]` | git diff vs baseline commit: files touched, lines +/−, new test files, docs changed |
| `report <run-dir> [--print]` | emit `impact-report.md` (task, mode, duration, tests before/after, diff stats, verdict PASS/FAIL) |

## How to run a Bob-mode run (kickoff day)

Do this once per task card (`t1`, `t2`, `t3`). Example: task t1 on aqua-signal.

1. **Fresh baseline copy.** Never reuse a copy that already has a run's work in
   it — re-copy from the live repo (or `git checkout . && git clean -fd` inside
   the baseline), then:
   ```bash
   $PY harness/receipts.py init baselines/aqua-signal
   ```
2. **Before snapshot + open the clock:**
   ```bash
   $PY harness/receipts.py pytest-run baselines/aqua-signal --out runs/t1-bob/pytest-before.json
   $PY harness/receipts.py time-start --out runs/t1-bob/timing.json
   ```
3. **Bob does the task.** Open the baseline repo in Bob IDE, paste the task
   statement from the task card verbatim, Agent mode, subagents on. No human
   edits inside the timed window — that would contaminate the measurement.
4. **Export the session report immediately when Bob finishes** (mandatory
   judging artifact), drop it into the run-dir:
   ```bash
   cp ~/path/to/bob-session-export.md runs/t1-bob/session-report.md
   ```
   (`report` automatically lists any `session-report*` file as the audit chain.)
5. **Close the clock, take the after snapshot, audit, report:**
   ```bash
   $PY harness/receipts.py time-stop --out runs/t1-bob/timing.json
   $PY harness/receipts.py pytest-run baselines/aqua-signal --out runs/t1-bob/pytest-after.json
   $PY harness/receipts.py pytest-diff runs/t1-bob/pytest-before.json runs/t1-bob/pytest-after.json --out runs/t1-bob/pytest-diff.json
   $PY harness/receipts.py audit baselines/aqua-signal --out runs/t1-bob/audit.json
   ```
6. **Write `runs/t1-bob/meta.json`** (copy `runs/t1-manual/meta.json`, set
   `"mode": "bob"`, note Bobcoin spend and any human interventions), then:
   ```bash
   $PY harness/receipts.py report runs/t1-bob --print
   ```
7. **Honesty pass.** Human-audit the diff against the task card's acceptance
   criteria. If Bob introduced a defect the suite caught, record it in
   `meta.json` notes — a caught defect strengthens the story; a hidden one
   kills it.

A run that has to be redone costs Bobcoins: keep the before snapshot and
session exports — a re-record of the demo needs no new Bob session.

## Verdict logic

PASS requires: full suite green after the work (returncode 0, 0 failed, 0
errors) AND no regression vs the before snapshot (passes did not drop,
failures+errors did not rise). Everything else (diff constraints, docs rules,
task-specific checklists) is on the task card and human-audited.

## Layout

```
lanes/ibm-bob/
├── harness/receipts.py     this tool (stdlib only)
├── task-cards/             the 3 fixed task statements + acceptance criteria
├── baselines/              throwaway repo copies (git-init'd per run)
│   ├── aqua-signal/            t1 done (manual baseline recorded)
│   └── mcp-agent-failover-demo/  cloned; .venv installed; 27 tests green
└── runs/
    └── t1-manual/          first recorded baseline (mode=manual, PASS)
```
