"""Check recorded gate evidence against the lead's gate list. Exit 1 if any gate is not proven.

Gate list (JSON):
  {"source": "<tree hash>", "cwd": "<worktree>", "checks": {
    "<check-id>": {"argv": ["go", "test", "-v", ...],
                   "tests": ["TestThatMustPass"],
                   "allowed_skips": ["TestOptIn"]}}}
"tests" and "allowed_skips" are optional. Test results are parsed from go test output.
"""
import argparse
import json
from pathlib import Path
import re

RESULT = re.compile(r"^\s*--- (PASS|FAIL|SKIP): (\S+)")
PACKAGE = re.compile(r"^ok\s+(\S+)\s")


def log_problems(path, tests, allowed_skips):
    problems = []
    passed = set()
    named = False
    with path.open(errors="replace") as log:
        for line in log:
            if match := RESULT.match(line):
                named = True
                status, name = match.groups()
                if status == "PASS":
                    passed.add(name)
                elif status == "FAIL":
                    problems.append(f"failed test {name}")
                elif name not in allowed_skips:
                    problems.append(f"skipped test {name}")
            elif match := PACKAGE.match(line):
                package = match.group(1)
                if "(cached)" in line:
                    problems.append(f"cached result for {package}")
                if "[no tests to run]" in line:
                    problems.append(f"no tests ran in {package}")
                elif not named:
                    problems.append(f"no test names for {package}; run with -v")
                named = False
    problems += [f"required test did not pass: {name}" for name in tests if name not in passed]
    return problems


def attempt_problems(attempt, start, gates, check):
    problems = []
    if start["source"] != gates["source"]:
        problems.append(f"source is {start['source']}")
    if start["cwd"] != gates["cwd"]:
        problems.append(f"cwd is {start['cwd']}")
    if start["argv"] != check["argv"]:
        problems.append(f"argv is {json.dumps(start['argv'])}")
    result = attempt / "result.json"
    if not result.exists():
        return problems + ["incomplete: no result.json"]
    code = json.loads(result.read_text())["exit"]
    if code != 0:
        problems.append(f"exit {code}")
    return problems + log_problems(
        attempt / "output.log", check.get("tests", []), check.get("allowed_skips", []))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("gates", type=Path, help="gate list JSON")
    parser.add_argument("evidence", type=Path, help="directory holding attempt-*")
    args = parser.parse_args()
    gates = json.loads(args.gates.read_text())
    if not gates["checks"]:
        parser.error("gate list has no checks")

    attempts = {}
    for path in args.evidence.glob("attempt-*/start.json"):
        start = json.loads(path.read_text())
        attempts.setdefault(start["check"], []).append((start["started"], path.parent, start))

    proven = True
    for name, check in gates["checks"].items():
        passing = False
        print(f"{name}:")
        for _, attempt, start in sorted(attempts.pop(name, []), key=lambda item: item[0]):
            problems = attempt_problems(attempt, start, gates, check)
            passing = passing or not problems
            print(f"  {attempt.name}: {'; '.join(problems) or 'ok'}")
        print(f"  {'PROVEN' if passing else 'NOT PROVEN'}")
        proven = proven and passing
    for name, extra in attempts.items():
        print(f"not in gate list: {name} ({len(extra)} attempts)")
    return 0 if proven else 1


if __name__ == "__main__":
    raise SystemExit(main())
