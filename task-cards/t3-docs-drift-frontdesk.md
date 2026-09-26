# Task card 3 — Docs-drift audit & repair on frontdesk-voice-agent

- **Task ID:** `t3-docs-drift`
- **Repo:** `baselines/frontdesk-voice-agent` (copy of the local repo; NEVER touch the live one)
- **Suite:** 69 tests, stdlib + pytest for the tested parts
- **Effort class:** medium (est. 45–90 min manual — discovery is the work)

## Exact task statement (give verbatim to Bob / use for manual run)

> In the repository at `baselines/frontdesk-voice-agent`, audit the documentation against the actual behavior and repair any drift you find. Audit at least these specific claims:
>
> 1. **README "Testing" section claims "69 tests".** Run the suite and confirm the real collected count; fix the claim if it has drifted.
> 2. **README Quickstart commands.** Verify each documented invocation matches the real CLI: `python demo.py`, `python main.py --text`, `python main.py --no-tts`, `python live_demo.py call.pcm`, and the flags `--business`, `--csv`, `--webhook` (compare against `main.py`'s argparse and the entry scripts).
> 3. **README Google Sheet Apps Script row order** (`captured_at, business, name, phone, service, date, time, address, notes`) vs the actual `CSV_HEADER` in `src/frontdesk/intake.py` and `WebhookSink.build_payload` in `src/frontdesk/sink.py`.
> 4. **README demo output paths** (`demo-output/leads.csv`, `live-leads.csv`, `live-transcript.txt`, `live-log.json`) vs what `demo.py` and `live_demo.py` actually write.
> 5. **README AssemblyAI SDK claims** (SDK class/method names such as `StreamingClient`, `StreamingEvents.Turn`, `StreamingParameters`) vs the actual imports and calls in `main.py` / `live_demo.py`.
> 6. **Module docstrings** in `src/frontdesk/*.py`: verify behavioral claims, e.g. `dialogue.py`'s "LLM results fill gaps only; deterministic parsing wins ties", the slot order (name → phone → service → date/time → confirm), and `live_demo.py`'s "Yield 50 ms PCM16 chunks" claim vs `CHUNK_BYTES` and the 16 kHz sample rate.
>
> Repair rules:
>
> - Where the DOCS are wrong: fix the docs (README or docstring) to match verified behavior.
> - Where the CODE is wrong (a genuine bug, not a style preference): do NOT fix it silently — record it in the run notes as a finding; only fix if the README explicitly documents the intended behavior and the fix is a one-liner.
> - Produce a written findings list (in the run notes): every claim checked, marked VERIFIED or DRIFTED (+ the repair).
> - Add ONE docs-lock regression test file `tests/test_docs_lock.py` that prevents the most important drifts from recurring. At minimum: assert `CSV_HEADER` matches the column order documented in the README's Apps Script snippet (parse the README), and assert the README's claimed test count matches the live `pytest --co` count. These tests must be self-contained and offline.
>
> Verify: the full suite (`python -m pytest`) must be green when done, including your new tests.

## Acceptance criteria (harness-verifiable)

1. `pytest-run` after: returncode 0, 0 failed, 0 errors.
2. `pytest-diff`: `tests_added >= 2` (the docs-lock tests), `regression == false`.
3. `audit`: `docs_changed` non-empty only if real drift was found (an all-VERIFIED audit with zero doc edits is a valid outcome — record it); `new_test_files` contains `tests/test_docs_lock.py`.
4. Human-audited: findings list present in run notes with all 6 claim groups marked VERIFIED or DRIFTED; every doc edit corresponds to a listed DRIFTED finding (no gratuitous rewording).
5. Diff constraint: code under `src/` changed ONLY for documented one-liner bug fixes listed in the findings; otherwise `src/` is untouched.

## Manual baseline definition

Nick performs the audit by hand: runs each documented command, reads each claim
against the code, writes the findings list and the docs-lock tests — timed with
`time-start` / `time-stop` from "first claim check" to "suite green + findings
list complete". Recorded duration is the number Bob must beat.

## Run-dir

`runs/t3-manual/` and `runs/t3-bob/`.
