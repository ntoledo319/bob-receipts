# Receipts — measured impact of IBM Bob 2.0 on real maintenance work

**IBM Bob 2.0 Hackathon (lablab.ai × IBM), Sep 25–27 2026 · Solo entry by Nick Toledo / Toledo Technologies LLC**

Agentic dev tools write code fast. What they don't give you is **receipts**: proof of what the agent actually did, how long it took, what it cost, and whether anything broke. Every team adopting an AI coding agent hits the same wall — the bottleneck moved from *writing* code to *validating* it, and nobody has a trustworthy way to measure what they got.

**Receipts** is that measurement layer: a small stdlib-only Python harness that runs fixed maintenance task cards against real repos with real test suites, lets the agent do the work unattended, and then decides pass/fail itself — full pytest suite green after the work, no regression vs the before snapshot, and a line-by-line human audit of the diff. The agent does the work; the receipts prove what actually happened.

## Measured results

Three fixed task cards, each executed **once** by IBM Bob 2.0 (BobShell CLI v2.0.5, headless agent mode) against throwaway baseline copies of real repos. 3/3 PASS on first attempt, zero re-runs, zero defects introduced.

| task | repo | duration (timed) | tests before → after | cost (Bobcoins) | verdict |
|---|---|---|---|---|---|
| t1 coverage-gap | aqua-signal | 390.0s (Bob: 5m 52s) | 43 → 52 (+9) | 1.300 | **PASS** |
| t2 PEP 585/604 migration | mcp-agent-failover-demo | 60.2s (Bob: 30.0s) | 27 → 27 (+0, by design) | 0.176 | **PASS** |
| t3 docs-drift audit+repair | frontdesk-voice-agent | 496.1s (Bob: 7m 49s) | 69 → 71 (+2) | 3.320 | **PASS** |

**Total: 4.821 of 40 Bobcoins spent** (incl. a 0.025 pre-flight connectivity check) — 88% of budget left in reserve. 148 tests green across all three repos after the work.

## The three moments that make the case

**1. The harness caught Bob's shell slip.** During t3, Bob ran an unquoted `pip install <pkg>>=8` command; bash redirected pip's PEP 668 error into a stray file named `=8` in the repo root. The system-wide install was blocked by the OS, the harness's diff audit surfaced the debris, and it was removed and recorded in `runs/t3-bob/meta.json`. An agent that "just works" is a demo; an agent whose mistakes are *caught and documented* is a workflow.

**2. The harness caught our own task-card bug.** t2's task statement enumerated only `failover.py` and `fakes.py`, but the acceptance grep spanned the whole package — and `swarm.py` also had legacy typing aliases. Bob followed the statement literally (correct); the card under-specified (our bug, recorded in `runs/t2-bob/meta.json`). Spec drift between intent and acceptance criteria is exactly the class of defect a measurement harness exists to catch.

**3. t1's honest number: Bob was ~3.8× slower than a human.** The manual baseline for t1 was **103.6s** — but that was a *rehearsed AI-assisted operator* executing a known recipe as a dress rehearsal, not a cold human. Bob took 390.0s for an identical end state (same +9 tests, same green suite, same single new file), spending 28 tool calls on repo exploration — the real cost of cold-start context. What the wall-clock hides: the manual 103.6s is 103.6s of **human attention**; Bob's 390s is unattended. For t2 (60.2s vs a 20–40 min human estimate) and t3 (8.3 min vs a 45–90 min estimate) Bob wins big on mechanical and discovery-heavy work. **The t2/t3 manual baselines are estimates, not measurements** — only t1 has a recorded manual run. We report all of this because the unmeasured version of the claim is what everyone else says.

## The audit chain

Every run directory under [`runs/`](runs/) holds the full evidence, end to end:

- `prompt.txt` — the verbatim task statement given to Bob
- `bob-run.log` — the complete agent transcript
- `session-report.txt` — Bob's own Task Summary (cost, duration, task ID)
- `timing.json` — harness wall-clock
- `pytest-before.json` / `pytest-after.json` / `pytest-diff.json` — suite snapshots
- `audit.json` — git diff stats vs the baseline commit
- `meta.json` — human-audit checklist of the diff against the card's acceptance criteria
- `impact-report.md` — the generated verdict

[`diffs/`](diffs/) contains the actual `git diff` patches of Bob's work, extracted from the baseline repos — review in minutes what the agent changed.

| run | Bob task ID | cost |
|---|---|---|
| t1-bob | `e54fa66bf3bdcc73c2d742c02384fcfa` | 1.300 |
| t2-bob | `371b857f5bcee99dae47e3955c4f6c76` | 0.176 |
| t3-bob | `bcbdc402433333e03cc68af3ba2b4b2e` | 3.320 |

The full write-up with quality notes on each run is in [IMPACT.md](IMPACT.md).

## The harness

[`harness/receipts.py`](harness/receipts.py) — stdlib-only Python, no dependencies. Subcommands: `init`, `pytest-run`, `time-start`/`time-stop`, `time-run`, `pytest-diff`, `audit`, `report`. It proves itself:

```bash
python3 harness/receipts.py --self-test    # expect: 8/8 checks passed
```

The three task cards (exact task statements + acceptance criteria) are in [`task-cards/`](task-cards/). Baseline repo copies are not shipped (they are throwaway clones of public repos); the method for recreating them is in [harness/README.md](harness/README.md).

## How Bob was used

**IBM Bob 2.0 did all three task implementations** — test authoring (t1), a PEP 585/604 typing migration (t2), and a docs-drift audit with repair and regression tests (t3) — via BobShell CLI headless agent mode (`bob run --trust --max-turns N --max-cost M`), one session per task, no human edits inside the timed windows. The harness did the measuring; a human audited the diffs. The harness itself, the task cards, and this repo were built with AI assistance (disclosed plainly, per the hackathon's transparency rules).

## Honest disclosures

- The t1 manual baseline (103.6s) was a **rehearsed AI-operator dress rehearsal** of a known recipe — the strongest possible human number, and Bob still only lost on wall-clock while consuming zero attention.
- t2/t3 manual baselines (20–40 min, 45–90 min) are **estimates** printed on the task cards, not timed runs.
- t3 included one recorded agent misbehavior (the `=8` shell slip above); it was caught by the harness+audit process and is documented, not hidden.
- t2 surfaced a **task-card defect** (statement vs acceptance-criteria scope mismatch), recorded as our bug, not Bob's.
- Runs used throwaway copies of our own public repos with pre-existing real test suites; methodology is fully documented so judges can rerun it.

## Built with

IBM Bob 2.0 (BobShell CLI v2.0.5) · Python 3.12 stdlib · pytest · git
