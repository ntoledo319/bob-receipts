# Task card 2 — Deprecation migration: PEP 585/604 typing in mcp-agent-failover-demo

- **Task ID:** `t2-deprecation-migration`
- **Repo:** `baselines/mcp-agent-failover-demo` (clone of github.com/ntoledo319/mcp-agent-failover-demo, depth-1)
- **Suite:** 27 tests (pytest + pytest-asyncio), runs in the repo-local venv `baselines/mcp-agent-failover-demo/.venv` — use that interpreter for pytest-run (`--python baselines/mcp-agent-failover-demo/.venv/bin/python`)
- **Effort class:** small (est. 20–40 min manual)

## Exact task statement (give verbatim to Bob / use for manual run)

> In the repository at `baselines/mcp-agent-failover-demo`, the package `failover_swarm/` uses typing aliases that are deprecated since Python 3.9 (PEP 585) and legacy union syntax superseded by PEP 604 (the project targets Python 3.10+; `failover_swarm/policy.py` already uses `str | None`):
>
> - `failover_swarm/failover.py`: `typing.List`, `typing.Optional` (e.g. `Optional[FailoverPolicy]`, `List[AttemptRecord]`, `List[str]`)
> - `failover_swarm/fakes.py`: `typing.List`, `typing.Tuple`
>
> Migrate ALL of them:
>
> - `List[X]` → `list[X]`, `Tuple[...]` → `tuple[...]`, `Dict`/`Set` if found → `dict`/`set`
> - `Optional[X]` → `X | None`
> - Remove now-unused names from the `typing` imports (keep names still needed, e.g. `Any`, `Awaitable`, `Callable`, `Sequence`, `Type`)
> - `from __future__ import annotations` is already present in both files, so builtin generics in annotations are safe. Note `fakes.py` line with the runtime alias `ScriptStep = Tuple[Any, ...]` — this is a runtime assignment, not an annotation; `tuple[Any, ...]` works at runtime on Python 3.9+, so migrate it too.
>
> Rules:
>
> - Modify ONLY files under `failover_swarm/`. Do not touch `tests/`, `scripts/`, `pytest.ini`, or `requirements.txt`.
> - No behavior change: this is a mechanical migration. Do not reformat, rename, or re-order anything else.
> - Verify: the repo-local venv's full suite must pass: `.venv/bin/python -m pytest` from the repo root (27 tests).

## Acceptance criteria (harness-verifiable)

1. `pytest-run` after (with `--python` pointed at the repo venv): returncode 0, 27 passed, 0 failed, 0 errors.
2. `pytest-diff`: `tests_added == 0`, `regression == false` (migration adds no tests; suite is the gate).
3. `audit`: touched files ⊆ `failover_swarm/*.py`; `docs_changed` empty; `new_test_files` empty.
4. Grep check (human-audited): `grep -rn "List\[\|Optional\[\|Tuple\[" failover_swarm/` returns nothing; `grep -n "from typing" failover_swarm/*.py` no longer imports `List`, `Optional`, or `Tuple`.
5. Diff review: no logic edits — human-audited, line by line (the diff should be small; if it exceeds ~60 changed lines, something non-mechanical happened).

## Manual baseline definition

Nick performs the migration by hand (editor + grep, no AI), timed with
`time-start` / `time-stop` from "first grep for deprecated aliases" to
"venv suite green + grep clean". Recorded duration is the number Bob must beat.

## Run-dir

`runs/t2-manual/` and `runs/t2-bob/`.
