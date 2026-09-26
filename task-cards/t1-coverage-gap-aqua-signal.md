# Task card 1 — Close the test-coverage gap in aqua-signal's pipeline + CLI

- **Task ID:** `t1-coverage-gap`
- **Repo:** `baselines/aqua-signal` (copy of github.com/ntoledo319/aqua-signal; NEVER touch the live repo)
- **Suite:** 43 tests, stdlib + pytest, fully offline (network-mocked)
- **Effort class:** small (est. 30–60 min manual)

## Exact task statement (give verbatim to Bob / use for manual run)

> In the repository at `baselines/aqua-signal`, the modules `aquasignal/fetch.py` and `aquasignal/__main__.py` have real coverage gaps. The existing tests cover `parse_time_series`, `fetch_site`, `cache_path`, and `load_cached`, but the following are untested:
>
> 1. `fetch.dv_url` — URL construction for the USGS NWIS daily-values endpoint.
> 2. `fetch.FetchSession.get_json` — retry/backoff behavior on transient failures (mock `urllib.request.urlopen`; do not sleep in tests).
> 3. `fetch.fetch_all` — offline cache mode (`refresh=False`) and the stale-cache fallback when a live fetch raises `FetchError`.
> 4. `__main__.main` / `cmd_build` — the offline `build` CLI path end-to-end: read cached site JSON from `data/`, write the dashboard HTML. Use the repo's checked-in cache and redirect the output directory to a temp path (patch `aquasignal.__main__.OUT_DIR`) so the test leaves the tree clean.
>
> Write tests that close these gaps. Rules:
>
> - **Tests only.** Do not modify anything under `aquasignal/`. If a test exposes a genuine bug in the source, do NOT fix it — record it in the run notes and mark the test xfail with a reason.
> - **No network.** All tests must pass with the network disabled. Follow the existing `FakeSession` pattern in `tests/test_fetch.py`.
> - Put the new tests in a NEW file `tests/test_pipeline.py` (do not edit existing test files).
> - The full suite (`python -m pytest`) must be green when you are done.

## Acceptance criteria (harness-verifiable)

1. `pytest-run` after: returncode 0, 0 failed, 0 errors.
2. `pytest-diff`: `tests_added >= 6`, `regression == false`.
3. `audit`: every touched file is under `tests/`; `new_test_files` contains `tests/test_pipeline.py`; zero modifications under `aquasignal/`; no docs changes required.
4. New tests exercise all four targets above (human-audited checklist):
   - [ ] `dv_url` contains site id, parameter codes, ISO start/end dates
   - [ ] `get_json` retries on URLError then succeeds; raises FetchError after exhausting retries; backoff `time.sleep` is patched out
   - [ ] `fetch_all(refresh=False)` reads cache only; stale-cache fallback path covered
   - [ ] `main(["build"])` (offline) produces dashboard HTML containing a known site name

## Manual baseline definition

Nick writes the four test groups by hand in `baselines/aqua-signal`, timed with
`time-start` / `time-stop` (the clock runs from "start reading the untested
code" to "full suite green"). No AI assistance during the timed window. The
recorded duration is the number Bob must beat.

## Run-dir

`runs/t1-manual/` (baseline, recorded 2026-09-24) and `runs/t1-bob/` (kickoff).
