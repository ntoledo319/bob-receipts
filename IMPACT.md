# Receipts — measured impact of IBM Bob 2.0 on real maintenance work

**Event:** IBM Bob 2.0 Hackathon (lablab.ai × IBM), 48h build ending Sep 27, 2026 11:00 AM ET
**Runs recorded:** 2026-09-26, harness `receipts.py` v1.0.0 (stdlib-only verifier)
**Method:** 3 fixed maintenance task cards, each executed once by Bob (BobShell CLI v2.0.5 headless agent mode) against throwaway baseline copies of real repos with real test suites. The harness — not Bob — decides pass/fail: full pytest suite green after the work AND no regression vs the before snapshot. Diffs human-audited line-by-line against each card's acceptance criteria.

## Headline numbers

| task | repo (suite) | mode | duration | tests before → after | cost (Bobcoins) | verdict |
|---|---|---|---|---|---|---|
| t1 coverage-gap | aqua-signal | **manual** | **103.6s** | 43 → 52 (+9) | — | PASS |
| t1 coverage-gap | aqua-signal | **bob** | **390.0s** (Bob: 5m 52s) | 43 → 52 (+9) | 1.300 | PASS |
| t2 PEP 585/604 migration | mcp-agent-failover-demo | **bob** | **60.2s** (Bob: 30.0s) | 27 → 27 (+0, by design) | 0.176 | PASS |
| t3 docs-drift audit+repair | frontdesk-voice-agent | **bob** | **496.1s** (Bob: 7m 49s) | 69 → 71 (+2) | 3.320 | PASS |

**Totals:** 3/3 Bob runs PASS on first attempt, zero re-runs, zero defects introduced (verified by full suites: 148 tests green across all three repos after the work). **Bobcoins spent: 4.821 of 40** (incl. 0.025 pre-flight connectivity check). **Remaining ≈ 35.18**, well above the ≥8 demo reserve.

## Manual baseline vs Bob (the honest comparison)

Only t1 has a recorded manual baseline so far (t2/t3 manual runs are pending; cards estimate 20–40 min and 45–90 min respectively).

- **t1 wall-clock: Bob was ~3.8× SLOWER than the manual operator** (390.0s vs 103.6s) for an identical end state (same +9 tests, same green suite, same single new file `tests/test_pipeline.py`). The manual baseline was a rehearsed operator executing a known recipe; Bob spent its turns on repo exploration (28 tool calls) — the realistic cost of cold-start context.
- **What the wall-clock hides:** the manual 103.6s is 103.6s of *human attention*; Bob's 390s is unattended. For t2, Bob's 60.2s vs a 20–40 min human estimate is a ~20–40× speedup on mechanical migration work. For t3 (discovery-heavy audit), Bob's 8.3 min vs a 45–90 min human estimate is ~5–10×.
- **Honest takeaway:** Bob wins big on mechanical and discovery-heavy tasks and loses wall-clock on small tasks where a rehearsed human already knows exactly what to write. Receipts reports both, because the unmeasured version of this claim is what every other submission will say.

## Quality notes (human-audited)

**t1 — coverage-gap (PASS, 1.30 coins).** Bob wrote 9 tests covering all 4 card targets (dv_url construction, get_json retry/backoff with patched sleep, fetch_all cache-only + stale-cache fallback, offline CLI build) plus 3 bonus tests (User-Agent header, refresh write-through, `fetch --offline`). Constraint compliance perfect: only `tests/test_pipeline.py` touched, nothing under `aquasignal/`. Minor deviation: used `unittest.TestCase` + FetchSession subclasses instead of literally reusing the existing `FakeSession` helper — functionally equivalent, arguably stronger (a bomb session that fails the test if any network call happens).

**t2 — PEP 585/604 migration (PASS, 0.176 coins).** Textbook mechanical migration: +12/−12 lines, imports pruned correctly, runtime alias `ScriptStep = tuple[Any, ...]` handled, suite green. **The run caught a spec defect in our own task card:** the statement enumerated only `failover.py` and `fakes.py`, but the acceptance grep spans the whole package and `swarm.py` also has legacy aliases. Bob followed the statement literally (correct); the card under-specified (our bug, recorded in meta.json). This is exactly the class of drift a measurement harness exists to catch.

**t3 — docs-drift audit (PASS, 3.32 coins).** The strongest output. Bob audited 9 claims across the 6 card groups with file:line evidence, found **1 genuine drift** (README claimed "consume unformatted turns for low latency"; code opens the stream with `format_turns=True` at connect time — verified independently at `src/frontdesk/stt.py:138`), repaired exactly that paragraph and nothing else, wrote a 182-line findings list, and added two docs-lock regression tests that *parse the README* (Apps Script column order ↔ `CSV_HEADER`; stated test count ↔ live `pytest --co`) instead of hard-coding expectations. Correct restraint: `src/` untouched, no gratuitous rewording. **One misbehavior, recorded:** an unquoted `pip install pkg>=8` shell slip redirected pip's PEP 668 error into a stray file named `=8` (system-wide install blocked by the OS; file removed as debris, noted in meta.json).

## Audit chain

Every run directory holds the full evidence: `prompt.txt` (verbatim task statement), `bob-run.log` (complete agent transcript), `session-report.txt` (Task Summary: cost, duration, task ID), `timing.json`, `pytest-before/after.json`, `pytest-diff.json`, `audit.json`, `meta.json` (human-audit checklist), `impact-report.md`.

| run | Bob task ID | cost |
|---|---|---|
| t1-bob | `e54fa66bf3bdcc73c2d742c02384fcfa` | 1.300 |
| t2-bob | `371b857f5bcee99dae47e3955c4f6c76` | 0.176 |
| t3-bob | `bcbdc402433333e03cc68af3ba2b4b2e` | 3.320 |

## Is Bob's output submission-worthy?

**Yes, with the honesty framing intact.** All three runs produced mergeable-quality work on the first attempt: constraints respected, suites green, diffs clean and reviewable in minutes. The two imperfections (t2 card-scope gap, t3 stray file) were both *caught by the harness+audit process* — which is the product's thesis: the agent does the work, the receipts prove what actually happened. Total cost of the evidence: 4.8 Bobcoins, leaving 88% of budget for demo re-records.
