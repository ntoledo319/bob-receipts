# Impact report — t2-deprecation-migration: PEP 585/604 typing migration in mcp-agent-failover-demo

- **Run:** `t2-bob`
- **Mode:** bob
- **Repo:** /workspace/bob-eval/lanes/ibm-bob/baselines/mcp-agent-failover-demo
- **Duration (timed work):** 1m 00s (60.2s)
- **Generated:** 2026-09-26T00:04:56+00:00 by receipts.py v1.0.0

## Tests before / after

| metric | before | after | delta |
|---|---|---|---|
| collected | 27 | 27 | +0 |
| passed | 27 | 27 | +0 |
| failed | 0 | 0 | +0 |
| errors | 0 | 0 | +0 |
| pass rate | 1.0 | 1.0 | — |

## Diff audit (vs baseline commit)

- Files touched: **2** (+12/-12 lines)
- Test files touched: none
- New test files: none
- Docs changed: none

| file | status | + | - |
|---|---|---|---|
| failover_swarm/failover.py | modified | 8 | 8 |
| failover_swarm/fakes.py | modified | 4 | 4 |

## Verdict

**PASS** — full suite green after the work; no test regressions vs before.

Notes: One primary Bob run, no re-run (harness verdict PASS). Bob self-reports 30.0s; harness-timed window 60.2s (includes CLI startup/license overhead). Cost 0.176 Bobcoins - remarkably cheap for a correct mechanical migration. Honesty note: the run surfaced a real spec defect (task statement vs acceptance grep disagree on swarm.py) - exactly the kind of drift the Receipts harness exists to catch. Verdict PASS per harness logic; card criterion 4 recorded as PARTIAL with root cause on the card, not the agent.

Audit chain (agent session exports): `session-report.txt`
