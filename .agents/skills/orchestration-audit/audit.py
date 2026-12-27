#!/usr/bin/env python3
"""Measure Spec Kit e2e-roles orchestration on every host. Prints JSON; changes nothing without --record.

audit.py [--hosts NAME,...] [--since ISO] [--until ISO] [--record]

Other hosts are measured by running this script there over SSH; nothing is installed on them.
Without --since, each run is measured from its last recorded audit on that host, or 7 days back.
--record appends the result to <run directory>/audit/metrics.jsonl on the host that holds the run.
"""
import argparse
import json
import re
import socket
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

HOSTS = ("sachi", "kazuki")
FIRST_AUDIT_DAYS = 7
SESSIONS = Path.home() / ".pi/agent/sessions"
WAIT_MINUTES = 30
HEAVY_SECONDS = 300
MAX_ROUNDS = 2
MAX_RULE_UPDATES = 1
UNCHANGED_HOURS = 20
QUOTA = re.compile(r"\b429\b|quota|usage limit", re.I)
REVIEW = re.compile(r"reviewer-(?:s(\d+)-(\d+)|slice-(\d+)(?:-(\d+))?|(\d+))")
LOG_LINE = re.compile(r"^\s*- (\d{4}-\d\d-\d\d \d\d:\d\d) ")


def run(*argv):
    return subprocess.run(argv, check=True, capture_output=True, text=True).stdout


def parse(stamp):
    return datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone()


def show(moment):
    return moment.isoformat(timespec="minutes")


def mtime(path):
    return datetime.fromtimestamp(path.stat().st_mtime).astimezone()


def run_directories():
    for project in json.loads(run("paseo", "project", "ls", "--json")):
        path = Path(project["path"])
        if project["kind"] != "git" or not path.is_dir():
            continue
        common = Path(run("git", "-C", str(path), "rev-parse", "--path-format=absolute", "--git-common-dir").strip())
        for features in sorted(common.glob("speckit/*/features")):
            yield project["name"], path, features.parent


def worktrees(repo):
    trees = {}
    for block in run("git", "-C", str(repo), "worktree", "list", "--porcelain").split("\n\n"):
        fields = dict(line.partition(" ")[::2] for line in block.splitlines())
        if "worktree" in fields:
            trees[fields["worktree"]] = fields.get("branch", "").removeprefix("refs/heads/")
    return trees


def text_of(message):
    content = message.get("content") or []
    if isinstance(content, str):
        return content
    return " ".join(block.get("text", "") for block in content if block.get("type") == "text")


def read_session(path, since, until):
    """Return (activity count, executor?, waits).

    A wait counts if it ends in the window, or starts in it and is still open. An older open wait was
    reported by the previous audit or belongs to a session that was replaced.
    """
    active, executor, first_user = 0, False, True
    waits, asks = [], {}
    idle_from = quota_from = None

    def add(kind, start, end, detail=""):
        stop = end or until
        minutes = (stop - start).total_seconds() / 60
        if (stop > since if end else start >= since) and minutes >= WAIT_MINUTES:
            waits.append({"kind": kind, "from": show(start), "to": show(end) if end else "open",
                          "minutes": round(minutes),
                          "minutes_in_window": round((stop - max(start, since)).total_seconds() / 60),
                          "detail": detail[:200]})

    with path.open(errors="replace") as lines:
        for line in lines:
            try:
                entry = json.loads(line)
            except ValueError:
                continue  # the last line of a live session can be half written
            if entry.get("type") != "message":
                continue
            when, message = parse(entry["timestamp"]), entry["message"]
            if when > until:
                break
            role = message["role"]
            if role not in ("user", "assistant", "toolResult"):
                continue
            active += when >= since
            if role == "user":
                if first_user:
                    executor, first_user = "Act only as the executor" in text_of(message), False
                if idle_from and executor:
                    add("executor idle", idle_from, when)
                idle_from = None
            elif role == "toolResult":
                if message.get("toolCallId") in asks:
                    add("ask_user", asks.pop(message["toolCallId"]), when)
            else:
                error = message.get("errorMessage") or ""
                if message.get("stopReason") == "error" and QUOTA.search(error):
                    quota_from, idle_from = quota_from or (when, error), None
                    continue
                if quota_from:
                    add("quota", quota_from[0], when, quota_from[1])
                    quota_from = None
                idle_from = when if message.get("stopReason") == "stop" else None
                for block in message["content"]:
                    if block.get("type") == "toolCall" and block["name"].endswith("ask_user"):
                        asks[block["id"]] = when
    if quota_from:
        add("quota", quota_from[0], None, quota_from[1])
    if idle_from and executor:
        add("executor idle", idle_from, None)
    for start in asks.values():
        add("ask_user", start, None)
    return active, executor, waits


def read_sessions(trees, since, until):
    activity, waits = 0, []
    for path in SESSIONS.glob("*/*.jsonl"):
        # Older files still matter while their last wait is open, but only for recent work.
        if mtime(path) < since - timedelta(days=2):
            continue
        with path.open(errors="replace") as lines:
            try:
                cwd = json.loads(next(lines, "{}")).get("cwd")
            except ValueError:
                continue
        if cwd not in trees:
            continue
        count, executor, found = read_session(path, since, until)
        activity += count
        waits += [{"branch": trees[cwd] or cwd, "role": "executor" if executor else "lead or orchestrator",
                   **wait, "session": str(path)} for wait in found]
    return activity, sorted(waits, key=lambda wait: -wait["minutes_in_window"])


def read_reviews(features, since, until):
    reports, rounds = [], defaultdict(int)
    for path in sorted(features.glob("*/reviewer-*.md")):
        match = REVIEW.match(path.name)
        if not match or "brief" in path.name or mtime(path) > until:
            continue
        s, s_round, named, named_round, final = match.groups()
        scope = f"slice {s or named}" if s or named else "final"
        number = int(s_round or named_round or final or 1)
        if mtime(path) >= since:
            reports.append(str(path))
            key = f"{path.parent.name} {scope}"
            rounds[key] = max(rounds[key], number)
    return reports, dict(rounds)


def read_evidence(root, since, until):
    """Heavy passing checks repeated on a source that had already passed them."""
    runs, minutes = [], defaultdict(float)
    for start_file in root.glob("**/start.json"):
        result_file = start_file.with_name("result.json")
        if not result_file.is_file():
            continue
        start, result = json.loads(start_file.read_text()), json.loads(result_file.read_text())
        runs.append((start["started"], start, result, str(start_file.parent)))
    passed, repeats, count = {}, [], 0
    for started, start, result, folder in sorted(runs, key=lambda item: item[0]):
        inside = since.timestamp() <= started <= until.timestamp()
        key = (start["source"], start["cwd"], tuple(start["argv"]))
        if inside:
            count += 1
            minutes[f"{Path(folder).parent.name} {start['check']}"] += result["seconds"] / 60
            if key in passed and result["seconds"] >= HEAVY_SECONDS:
                repeats.append({"check": start["check"], "minutes": round(result["seconds"] / 60),
                                "attempt": folder, "passed_before": passed[key]})
        if result["exit"] == 0:
            passed.setdefault(key, folder)
    top = sorted(minutes.items(), key=lambda item: -item[1])[:8]
    return count, {name: round(value) for name, value in top}, repeats


def read_stages(features):
    stages, invalid = {}, []
    for folder in sorted(path for path in features.iterdir() if path.is_dir()):
        try:
            stages[folder.name] = json.loads((folder / "state.json").read_text())["stage"]
        except (OSError, ValueError, KeyError, TypeError) as error:
            invalid.append(f"{folder.name}: {type(error).__name__}")
    return stages, invalid


def rule_updates(repo, since, until):
    log = run("git", "-C", str(repo), "log", "--all", "--no-merges", f"--since={since.isoformat()}",
              f"--until={until.isoformat()}", "--format=%h %s", "--", ".specify/presets")
    return log.splitlines()


def late_defects(status, since, until):
    found = []
    for line in status.read_text().splitlines() if status.is_file() else []:
        match = LOG_LINE.match(line)
        if match and re.search("defect", line, re.I) and re.search("in integrated", line, re.I):
            if since <= datetime.fromisoformat(match[1]).astimezone() <= until:
                found.append(line.strip()[:300])
    return found


def preset_version(trees):
    """The newest version installed in any worktree; feature branches lag behind the integration checkout."""
    files = [Path(tree) / ".specify/presets/e2e-roles/preset.yml" for tree in trees]
    versions = [re.search(r'^  version: "([\d.]+)"', path.read_text(), re.M)[1] for path in files if path.is_file()]
    return max(versions, key=lambda version: [int(part) for part in version.split(".")], default=None)


def last_record(path):
    lines = path.read_text().splitlines() if path.is_file() else []
    return json.loads(lines[-1]) if lines else None


def measure(name, repo, directory, since, until):
    previous = last_record(directory / "audit/metrics.jsonl")
    since = since or (parse(previous["until"]) if previous else until - timedelta(days=FIRST_AUDIT_DAYS))
    features = directory / "features"
    trees = worktrees(repo)
    stages, invalid = read_stages(features)
    activity, waits = read_sessions(trees, since, until)
    reports, rounds = read_reviews(features, since, until)
    checks, minutes, repeats = read_evidence(directory / "evidence", since, until)
    updates = rule_updates(repo, since, until)
    defects = late_defects(directory / "status.md", since, until)
    results = [str(path) for path in sorted(features.glob("*/*.md"))
               if re.match(r"(execute|coverage|merge)-.*result|execute-\d+", path.name) and since <= mtime(path) <= until]
    unfinished = [key for key, stage in stages.items() if stage != "integrated"]

    if activity or checks:
        status = "active"
    elif unfinished:
        status = "stalled"
    else:
        status = "no data" if invalid else "finished"
    flags = []
    if status == "stalled":
        flags.append("unfinished features but no activity; check status.md for a user pause")
    if status == "active":
        if waits:
            flags.append(f"{len(waits)} waits of {WAIT_MINUTES}+ min, most in this window {waits[0]['minutes_in_window']} min")
        flags += [f"{key}: review round {number}" for key, number in rounds.items() if number > MAX_ROUNDS]
        if repeats:
            flags.append(f"{len(repeats)} heavy checks repeated on an already passing source")
        if len(updates) > MAX_RULE_UPDATES:
            flags.append(f"{len(updates)} preset commits")
        if defects:
            flags.append(f"{len(defects)} defects logged in integrated code")
        if previous and unfinished and until - since >= timedelta(hours=UNCHANGED_HOURS) and stages == previous["stages"]:
            flags.append("no feature changed stage since the last audit")
    return {"project": name, "run": str(directory), "host": socket.gethostname(), "since": show(since),
            "until": show(until), "preset": preset_version(trees), "status": status, "flags": flags,
            "stages": stages, "invalid_state": invalid, "waits": waits, "review_rounds": rounds,
            "review_reports": reports, "executor_reports": results, "checks": checks, "check_minutes": minutes,
            "repeats": repeats, "preset_commits": updates, "integrated_defects": defects}


def measure_host(host, args):
    """Measure one host. A host that cannot be measured is reported, never dropped."""
    if host == socket.gethostname():
        return measure_local(args)
    options = ["--hosts", host, "--until", args.until.isoformat()]
    options += ["--since", args.since.isoformat()] if args.since else []
    options += ["--record"] if args.record else []
    command = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", host, "python3", "-I", "-", *options]
    try:
        done = subprocess.run(command, input=Path(__file__).read_text(), capture_output=True, text=True, timeout=300)
    except subprocess.TimeoutExpired:
        return [{"host": host, "status": "error", "flags": ["timed out after 300 s"]}]
    if done.returncode:
        status = "unreachable" if done.returncode == 255 else "error"
        return [{"host": host, "status": status, "flags": [done.stderr.strip()[-500:]]}]
    return json.loads(done.stdout)


def mark_moved(found):
    """A run dispatched to another host leaves an idle copy behind, which is not a stall."""
    def key(result):
        return result.get("project"), Path(result.get("run", "")).name

    live = {key(result) for result in found if result["status"] in ("active", "finished")}
    for result in found:
        if result["status"] == "stalled" and key(result) in live:
            result.update(status="moved", flags=[])


def measure_local(args):
    found = [measure(*item, args.since, args.until) for item in run_directories()]
    if args.record:
        for result in found:
            path = Path(result["run"]) / "audit/metrics.jsonl"
            path.parent.mkdir(exist_ok=True)
            with path.open("a") as log:
                log.write(json.dumps(result) + "\n")
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--hosts", type=lambda names: names.split(","), default=HOSTS)
    parser.add_argument("--since", type=parse)
    parser.add_argument("--until", type=parse, default=datetime.now().astimezone())
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    found = [result for host in args.hosts for result in measure_host(host, args)]
    mark_moved(found)
    json.dump(found, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
