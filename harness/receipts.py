#!/usr/bin/env python3
"""Receipts — a measured-impact harness for agentic maintenance.

Stdlib only. Tool-agnostic: a "run" is a directory of artifacts (run-dir)
that this tool produces around a unit of maintenance work, whether the work
was done by a human (manual baseline) or by an agent (Bob mode).

Subcommands
-----------
  init <repo>                 git-init a baseline copy and commit a clean state
  time-run [opts] -- <cmd>    run a command, record wall-clock + exit + log
  time-start --out F          begin an interactive (human/IDE) timed session
  time-stop --out F           close the session started by time-start
  pytest-run <repo> --out F   run pytest, record counts/pass-rate to JSON
  pytest-diff <before> <after>  test count/pass-rate deltas between two JSONs
  audit <repo> [--out F]      diff summary vs the baseline commit (git)
  report <run-dir>            emit impact-report.md from the run-dir artifacts
  --self-test                 prove the whole harness on a toy repo in /tmp

Run-dir layout (all files optional except for report inputs):
  meta.json            {"task", "mode": "manual"|"bob", "repo", "notes"}
  timing.json          from time-run / time-start+time-stop
  pytest-before.json   from pytest-run, captured before the work
  pytest-after.json    from pytest-run, captured after the work
  audit.json           from audit
  session-report.*     (Bob mode) exported Bob IDE task session report
  impact-report.md     emitted by report
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

HARNESS_VERSION = "1.0.0"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


def read_json(path: Path) -> dict:
    return json.loads(Path(path).read_text())


def fail(msg: str, code: int = 2) -> "SystemExit":
    print(f"receipts: error: {msg}", file=sys.stderr)
    return SystemExit(code)


# ---------------------------------------------------------------------------
# init
# ---------------------------------------------------------------------------

def cmd_init(args) -> int:
    repo = Path(args.repo).resolve()
    if not repo.is_dir():
        raise fail(f"not a directory: {repo}")
    git = ["git", "-C", str(repo)]
    if not (repo / ".git").is_dir():
        subprocess.run(git + ["init", "-q"], check=True)
    subprocess.run(git + ["add", "-A"], check=True)
    # Commit only if the tree differs from HEAD (or HEAD does not exist yet).
    has_head = subprocess.run(
        git + ["rev-parse", "--verify", "HEAD"], capture_output=True
    ).returncode == 0
    dirty = subprocess.run(
        git + ["diff", "--cached", "--quiet"], capture_output=True
    ).returncode != 0
    if dirty or not has_head:
        subprocess.run(
            git + ["-c", "user.name=receipts", "-c", "user.email=receipts@harness",
                   "commit", "-q", "-m", args.message], check=True)
        print(f"init: baseline commit recorded in {repo}")
    else:
        print(f"init: {repo} already clean at HEAD, nothing to commit")
    return 0


# ---------------------------------------------------------------------------
# timing
# ---------------------------------------------------------------------------

def cmd_time_run(args) -> int:
    if not args.cmd:
        raise fail("time-run needs a command after --")
    out = Path(args.out)
    log = Path(args.log) if args.log else out.with_suffix(".log")
    started_wall = utc_now()
    t0 = time.monotonic()
    with log.open("w") as logfh:
        logfh.write(f"$ {shlex.join(args.cmd)}\n")
        logfh.flush()
        proc = subprocess.run(
            args.cmd, stdout=logfh, stderr=subprocess.STDOUT)
    duration = time.monotonic() - t0
    record = {
        "kind": "time-run",
        "cmd": args.cmd,
        "started_at": started_wall,
        "finished_at": utc_now(),
        "duration_seconds": round(duration, 3),
        "exit_code": proc.returncode,
        "log": str(log),
    }
    write_json(out, record)
    print(f"time-run: {duration:.1f}s, exit {proc.returncode} -> {out}")
    return 0


def cmd_time_start(args) -> int:
    out = Path(args.out)
    if out.exists():
        raise fail(f"{out} already exists; a session is already open (or done)")
    write_json(out, {
        "kind": "session",
        "state": "open",
        "started_at": utc_now(),
        "_monotonic": time.monotonic(),
    })
    print(f"time-start: clock is running -> {out}")
    return 0


def cmd_time_stop(args) -> int:
    out = Path(args.out)
    if not out.exists():
        raise fail(f"{out} not found; run time-start first")
    rec = read_json(out)
    if rec.get("state") != "open":
        raise fail(f"{out} is not an open session")
    duration = time.monotonic() - float(rec.pop("_monotonic"))
    rec.update({
        "state": "closed",
        "finished_at": utc_now(),
        "duration_seconds": round(duration, 3),
        "exit_code": 0,
    })
    write_json(out, rec)
    print(f"time-stop: {duration:.1f}s recorded -> {out}")
    return 0


# ---------------------------------------------------------------------------
# pytest-run / pytest-diff
# ---------------------------------------------------------------------------

_SUMMARY_RE = re.compile(r"^(?:=+\s*)?(.*?)\s*in\s*([\d.]+)s\s*(?:=+)?$")
_COUNT_RE = re.compile(r"(\d+)\s+(passed|failed|skipped|deselected|error|errors|xfailed|xpassed|warnings)")
_COLLECTED_RE = re.compile(r"(\d+)\s+tests?\s+collected")


def _parse_counts(text: str) -> dict:
    counts = {"passed": 0, "failed": 0, "skipped": 0, "errors": 0}
    for line in text.splitlines():
        line = line.strip()
        if "passed" not in line and "failed" not in line and "error" not in line:
            continue
        m = _SUMMARY_RE.match(line)
        if not m:
            continue
        for n, word in _COUNT_RE.findall(m.group(1)):
            key = "errors" if word in ("error", "errors") else word
            if key in counts:
                counts[key] += int(n)
        counts["suite_seconds"] = float(m.group(2))
    return counts


def _run_pytest(repo: Path, python: str, extra: list[str]) -> dict:
    # Collection count first (separate run: collection can fail on its own).
    co = subprocess.run(
        [python, "-m", "pytest", "--co", "-q", "-p", "no:cacheprovider"],
        cwd=repo, capture_output=True, text=True)
    collected = None
    m = _COLLECTED_RE.search(co.stdout)
    if m:
        collected = int(m.group(1))

    proc = subprocess.run(
        [python, "-m", "pytest", "-q", "--tb=no", "-p", "no:cacheprovider"]
        + extra,
        cwd=repo, capture_output=True, text=True)
    counts = _parse_counts(proc.stdout)
    total = counts["passed"] + counts["failed"] + counts["errors"] + counts["skipped"]
    attempted = counts["passed"] + counts["failed"] + counts["errors"]
    return {
        "repo": str(repo),
        "python": python,
        "captured_at": utc_now(),
        "returncode": proc.returncode,
        "collected": collected if collected is not None else total,
        "passed": counts["passed"],
        "failed": counts["failed"],
        "errors": counts["errors"],
        "skipped": counts["skipped"],
        "pass_rate": round(counts["passed"] / attempted, 4) if attempted else None,
        "suite_seconds": counts.get("suite_seconds"),
    }


def cmd_pytest_run(args) -> int:
    repo = Path(args.repo).resolve()
    if not repo.is_dir():
        raise fail(f"not a directory: {repo}")
    result = _run_pytest(repo, args.python, args.pytest_args or [])
    out = Path(args.out)
    write_json(out, result)
    print(f"pytest-run: {result['passed']} passed, {result['failed']} failed, "
          f"{result['errors']} errors ({result['collected']} collected) -> {out}")
    return 0


def pytest_diff(before: dict, after: dict) -> dict:
    def rate(r):
        return r.get("pass_rate")
    return {
        "tests_added": after["collected"] - before["collected"],
        "passed_delta": after["passed"] - before["passed"],
        "failed_delta": after["failed"] - before["failed"],
        "errors_delta": after["errors"] - before["errors"],
        "pass_rate_before": rate(before),
        "pass_rate_after": rate(after),
        "regression": (after["failed"] + after["errors"]) >
                      (before["failed"] + before["errors"])
                      or after["passed"] < before["passed"],
    }


def cmd_pytest_diff(args) -> int:
    before, after = read_json(args.before), read_json(args.after)
    d = pytest_diff(before, after)
    out = json.dumps(d, indent=2)
    if args.out:
        write_json(Path(args.out), d)
    print(out)
    return 0


# ---------------------------------------------------------------------------
# audit
# ---------------------------------------------------------------------------

_DOC_RE = re.compile(r"(^|/)(README[^/]*|CHANGELOG[^/]*|docs?/|[^/]*\.md$)", re.I)


def audit_repo(repo: Path) -> dict:
    git = ["git", "-C", str(repo)]
    if subprocess.run(git + ["rev-parse", "--git-dir"],
                      capture_output=True).returncode != 0:
        raise fail(f"{repo} is not a git repository; run `receipts.py init {repo}` "
                   "before the work starts")
    stat = subprocess.run(git + ["diff", "HEAD", "--numstat"],
                          capture_output=True, text=True, check=True).stdout
    files, added, deleted = [], 0, 0
    for line in stat.splitlines():
        parts = line.split("\t")
        if len(parts) != 3:
            continue
        a, d, path = parts
        a_i, d_i = (0, 0) if a == "-" else (int(a), int(d))
        files.append({"path": path, "added": a_i, "deleted": d_i,
                      "status": "modified"})
        added, deleted = added + a_i, deleted + d_i
    untracked = subprocess.run(
        git + ["ls-files", "--others", "--exclude-standard"],
        capture_output=True, text=True, check=True).stdout.splitlines()
    for path in untracked:
        if "__pycache__" in path or path.endswith((".pyc", ".pyo")):
            continue
        try:
            n = len((repo / path).read_text(errors="replace").splitlines())
        except (OSError, UnicodeError):
            n = 0
        files.append({"path": path, "added": n, "deleted": 0, "status": "new"})
        added += n

    def is_test(p): return bool(re.search(r"(^|/)tests?/|test_[^/]*\.py$|_test\.py$", p))
    new_tests = [f["path"] for f in files if f["status"] == "new" and is_test(f["path"])]
    touched_tests = [f["path"] for f in files if is_test(f["path"])]
    docs = [f["path"] for f in files if _DOC_RE.search(f["path"])]
    return {
        "repo": str(repo),
        "captured_at": utc_now(),
        "files_touched": len(files),
        "lines_added": added,
        "lines_deleted": deleted,
        "files": files,
        "test_files_touched": touched_tests,
        "new_test_files": new_tests,
        "docs_changed": docs,
    }


def cmd_audit(args) -> int:
    result = audit_repo(Path(args.repo).resolve())
    if args.out:
        write_json(Path(args.out), result)
    print(f"audit: {result['files_touched']} files, "
          f"+{result['lines_added']}/-{result['lines_deleted']}, "
          f"new tests: {len(result['new_test_files'])}, "
          f"docs: {len(result['docs_changed'])}"
          + (f" -> {args.out}" if args.out else ""))
    return 0


# ---------------------------------------------------------------------------
# report
# ---------------------------------------------------------------------------

def _fmt_duration(seconds) -> str:
    if seconds is None:
        return "n/a"
    m, s = divmod(int(round(seconds)), 60)
    return f"{m}m {s:02d}s" if m else f"{s}s"


def _fmt_delta(n) -> str:
    return f"{n:+d}" if isinstance(n, int) else "n/a"


def build_report(run_dir: Path) -> str:
    meta = read_json(run_dir / "meta.json") if (run_dir / "meta.json").exists() else {}
    timing = read_json(run_dir / "timing.json") if (run_dir / "timing.json").exists() else {}
    before = read_json(run_dir / "pytest-before.json") if (run_dir / "pytest-before.json").exists() else None
    after = read_json(run_dir / "pytest-after.json") if (run_dir / "pytest-after.json").exists() else None
    audit = read_json(run_dir / "audit.json") if (run_dir / "audit.json").exists() else None
    if audit is None and meta.get("repo") and Path(meta["repo"]).is_dir():
        try:
            audit = audit_repo(Path(meta["repo"]))
        except SystemExit:
            audit = None

    diff = pytest_diff(before, after) if before and after else None
    duration = timing.get("duration_seconds")

    verdicts, reasons = [], []
    if after:
        green = after["returncode"] == 0 and after["failed"] == 0 and after["errors"] == 0
        verdicts.append(green)
        reasons.append("full suite green after the work" if green else
                       f"suite NOT green after the work "
                       f"({after['failed']} failed, {after['errors']} errors)")
    if diff:
        verdicts.append(not diff["regression"])
        reasons.append("no test regressions vs before" if not diff["regression"]
                       else "REGRESSION: fewer passes / more failures than before")
    verdict = ("PASS" if all(verdicts) else "FAIL") if verdicts else "INCOMPLETE"

    L = []
    L.append(f"# Impact report — {meta.get('task', run_dir.name)}")
    L.append("")
    L.append(f"- **Run:** `{run_dir.name}`")
    L.append(f"- **Mode:** {meta.get('mode', 'unknown')}")
    L.append(f"- **Repo:** {meta.get('repo', 'unknown')}")
    L.append(f"- **Duration (timed work):** {_fmt_duration(duration)}"
             + (f" ({duration:.1f}s)" if isinstance(duration, (int, float)) else ""))
    L.append(f"- **Generated:** {utc_now()} by receipts.py v{HARNESS_VERSION}")
    L.append("")
    L.append("## Tests before / after")
    L.append("")
    if before and after and diff:
        L.append("| metric | before | after | delta |")
        L.append("|---|---|---|---|")
        L.append(f"| collected | {before['collected']} | {after['collected']} | {_fmt_delta(diff['tests_added'])} |")
        L.append(f"| passed | {before['passed']} | {after['passed']} | {_fmt_delta(diff['passed_delta'])} |")
        L.append(f"| failed | {before['failed']} | {after['failed']} | {_fmt_delta(diff['failed_delta'])} |")
        L.append(f"| errors | {before['errors']} | {after['errors']} | {_fmt_delta(diff['errors_delta'])} |")
        pb = before.get("pass_rate")
        pa = after.get("pass_rate")
        L.append(f"| pass rate | {pb if pb is not None else 'n/a'} | {pa if pa is not None else 'n/a'} | — |")
    else:
        L.append("_pytest before/after artifacts missing._")
    L.append("")
    L.append("## Diff audit (vs baseline commit)")
    L.append("")
    if audit:
        L.append(f"- Files touched: **{audit['files_touched']}** "
                 f"(+{audit['lines_added']}/-{audit['lines_deleted']} lines)")
        L.append(f"- Test files touched: {', '.join(audit['test_files_touched']) or 'none'}")
        L.append(f"- New test files: {', '.join(audit['new_test_files']) or 'none'}")
        L.append(f"- Docs changed: {', '.join(audit['docs_changed']) or 'none'}")
        L.append("")
        L.append("| file | status | + | - |")
        L.append("|---|---|---|---|")
        for f in audit["files"]:
            L.append(f"| {f['path']} | {f['status']} | {f['added']} | {f['deleted']} |")
    else:
        L.append("_audit artifact missing and could not be derived._")
    L.append("")
    L.append("## Verdict")
    L.append("")
    L.append(f"**{verdict}** — " + "; ".join(reasons) + ".")
    if meta.get("notes"):
        L.append("")
        L.append(f"Notes: {meta['notes']}")
    session_reports = sorted(p.name for p in run_dir.glob("session-report*"))
    if session_reports:
        L.append("")
        L.append("Audit chain (agent session exports): "
                 + ", ".join(f"`{n}`" for n in session_reports))
    L.append("")
    return "\n".join(L)


def cmd_report(args) -> int:
    run_dir = Path(args.run_dir).resolve()
    if not run_dir.is_dir():
        raise fail(f"not a directory: {run_dir}")
    text = build_report(run_dir)
    out = run_dir / "impact-report.md"
    out.write_text(text)
    print(f"report: wrote {out}")
    if args.print:
        print(text)
    return 0


# ---------------------------------------------------------------------------
# self-test
# ---------------------------------------------------------------------------

TOY_CALC = '''"""Toy module under test."""


def add(a, b):
    return a + b


def divide(a, b):
    """Divide a by b; raises ValueError on division by zero."""
    if b == 0:
        raise ValueError("division by zero")
    return a / b
'''

TOY_TEST = '''from toycalc import add


def test_add():
    assert add(2, 3) == 5
'''

# The "work" the self-test performs: closing the divide() coverage gap.
TOY_NEW_TEST = '''import pytest

from toycalc import divide


def test_divide_normal():
    assert divide(6, 3) == 2


def test_divide_by_zero_raises():
    with pytest.raises(ValueError):
        divide(1, 0)
'''


def cmd_self_test() -> int:
    root = Path(tempfile.mkdtemp(prefix="receipts-selftest-"))
    repo = root / "toyrepo"
    run_dir = root / "run-manual"
    (repo / "tests").mkdir(parents=True)
    (repo / "toycalc.py").write_text(TOY_CALC)
    (repo / "tests" / "test_toycalc.py").write_text(TOY_TEST)
    print(f"self-test: toy repo at {repo}")

    ns = argparse.Namespace
    checks = []

    def check(name, ok, detail=""):
        checks.append((name, ok, detail))
        print(f"  [{'ok' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))

    # 1. init
    rc = cmd_init(ns(repo=str(repo), message="baseline"))
    check("init", rc == 0)

    # 2. before snapshot
    rc = cmd_pytest_run(ns(repo=str(repo), python=sys.executable,
                           pytest_args=None, out=str(run_dir / "pytest-before.json")))
    before = read_json(run_dir / "pytest-before.json")
    check("pytest-run before", rc == 0 and before["passed"] == 1
          and before["collected"] == 1, f"{before['passed']} passed")

    # 3. timed "manual" work: add the gap-closing test file
    rc = cmd_time_start(ns(out=str(run_dir / "timing.json")))
    (repo / "tests" / "test_divide.py").write_text(TOY_NEW_TEST)
    rc2 = cmd_time_stop(ns(out=str(run_dir / "timing.json")))
    timing = read_json(run_dir / "timing.json")
    check("time-start/stop", rc == 0 and rc2 == 0
          and timing["duration_seconds"] >= 0, f"{timing['duration_seconds']}s")

    # 3b. time-run a trivial command
    rc = cmd_time_run(ns(cmd=[sys.executable, "-c", "print('tick')"],
                         out=str(run_dir / "time-run.json"), log=None))
    tr = read_json(run_dir / "time-run.json")
    check("time-run", rc == 0 and tr["exit_code"] == 0
          and Path(tr["log"]).exists())

    # 4. after snapshot
    rc = cmd_pytest_run(ns(repo=str(repo), python=sys.executable,
                           pytest_args=None, out=str(run_dir / "pytest-after.json")))
    after = read_json(run_dir / "pytest-after.json")
    check("pytest-run after", rc == 0 and after["passed"] == 3,
          f"{after['passed']} passed")

    # 5. pytest-diff
    d = pytest_diff(before, after)
    check("pytest-diff", d["tests_added"] == 2 and not d["regression"],
          f"tests_added={d['tests_added']}")

    # 6. audit
    rc = cmd_audit(ns(repo=str(repo), out=str(run_dir / "audit.json")))
    audit = read_json(run_dir / "audit.json")
    check("audit", rc == 0 and audit["new_test_files"] == ["tests/test_divide.py"]
          and audit["lines_added"] > 0,
          f"new tests: {audit['new_test_files']}")

    # 7. report
    write_json(run_dir / "meta.json", {
        "task": "self-test: close divide() coverage gap",
        "mode": "manual", "repo": str(repo)})
    rc = cmd_report(ns(run_dir=str(run_dir), print=False))
    report = (run_dir / "impact-report.md").read_text()
    check("report", rc == 0 and "**PASS**" in report
          and "| collected | 1 | 3 | +2 |" in report)

    failed = [c for c in checks if not c[1]]
    print(f"self-test: {len(checks) - len(failed)}/{len(checks)} checks passed"
          f" (artifacts kept at {root})")
    return 1 if failed else 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="receipts.py",
        description="Measured-impact harness for agentic maintenance.")
    ap.add_argument("--self-test", action="store_true",
                    help="prove the harness end-to-end on a toy repo in /tmp")
    sub = ap.add_subparsers(dest="subcommand")

    p = sub.add_parser("init", help="git-init a baseline copy, commit clean state")
    p.add_argument("repo")
    p.add_argument("--message", default="baseline: pre-work state")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("time-run", help="time a command, capture log + exit code")
    p.add_argument("--out", required=True)
    p.add_argument("--log")
    p.add_argument("cmd", nargs=argparse.REMAINDER,
                   help="command after -- (leading -- is stripped)")
    p.set_defaults(func=cmd_time_run)

    p = sub.add_parser("time-start", help="open an interactive timed session")
    p.add_argument("--out", required=True)
    p.set_defaults(func=cmd_time_start)

    p = sub.add_parser("time-stop", help="close the timed session")
    p.add_argument("--out", required=True)
    p.set_defaults(func=cmd_time_stop)

    p = sub.add_parser("pytest-run", help="run pytest, record counts to JSON")
    p.add_argument("repo")
    p.add_argument("--out", required=True)
    p.add_argument("--python", default=sys.executable,
                   help="interpreter to run pytest with (default: this one)")
    p.add_argument("--pytest-args", nargs="*",
                   help="extra args appended to the pytest invocation")
    p.set_defaults(func=cmd_pytest_run)

    p = sub.add_parser("pytest-diff", help="delta between two pytest-run JSONs")
    p.add_argument("before")
    p.add_argument("after")
    p.add_argument("--out")
    p.set_defaults(func=cmd_pytest_diff)

    p = sub.add_parser("audit", help="diff summary vs baseline commit")
    p.add_argument("repo")
    p.add_argument("--out")
    p.set_defaults(func=cmd_audit)

    p = sub.add_parser("report", help="emit impact-report.md from a run-dir")
    p.add_argument("run_dir")
    p.add_argument("--print", action="store_true")
    p.set_defaults(func=cmd_report)

    args = ap.parse_args(argv)
    if args.self_test:
        return cmd_self_test()
    if not getattr(args, "func", None):
        ap.print_help()
        return 2
    if getattr(args, "cmd", None) and args.cmd and args.cmd[0] == "--":
        args.cmd = args.cmd[1:]
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
