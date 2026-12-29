#!/usr/bin/env python3
"""Per-session external watchdog for Spec Kit e2e-roles orchestrators.

Uses a transient per-session systemd --user timer (0 LLM tokens when healthy)
with 5-layer cleanup:
  1. Invoked via a stable installed executable path (e2e-watchdog), not a worktree.
  2. Explicit `stop` on normal orchestrator completion.
  3. Self-stop on tick when run dir is gone, finished, all features integrated,
     or the orchestrator agent is archived/closed/missing in Paseo.
  4. Hard TTL (`expires_at`) and no-progress cap (`stale_after_s`).
  5. Runtime-only transient systemd units under a single `e2e-watchdog-*` prefix.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

UNIT_PREFIX = "e2e-watchdog-"
STATE_FILE = "watchdog.json"
MAX_PASEO_ERRORS = 6
DONE_STAGES = frozenset({"integrated", "closed"})
WAKE_PROMPT = (
    "Watchdog: you are not running while unfinished features remain. "
    "Check status.md and overview.py, respect any user pause, and resume."
)


def parse_duration(spec: str) -> int:
    """Parse a simple duration like '10m', '48h', '90s', '2d' into seconds."""
    m = re.fullmatch(r"\s*(\d+)\s*([smhd]?)\s*", spec)
    if not m:
        raise ValueError(f"invalid duration: {spec!r}")
    val = int(m.group(1))
    unit = m.group(2) or "s"
    mult = {"s": 1, "m": 60, "h": 3600, "d": 86400}[unit]
    if val <= 0:
        raise ValueError(f"duration must be positive: {spec!r}")
    return val * mult


def unit_name(agent_id: str) -> str:
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "-", agent_id).strip("-")
    if not safe:
        raise ValueError(f"invalid agent id: {agent_id!r}")
    return f"{UNIT_PREFIX}{safe[:48]}"


def now_ts() -> float:
    return time.time()


def iso_from_ts(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


def load_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_json(path: Path, data: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    tmp.replace(path)


def read_feature_states(run_dir: Path) -> tuple[list[dict], float]:
    """Return (valid state dicts, latest mtime among state.json files)."""
    features_dir = run_dir / "features"
    if not features_dir.is_dir():
        return [], 0.0
    states: list[dict] = []
    latest_mtime = 0.0
    for folder in sorted(p for p in features_dir.iterdir() if p.is_dir()):
        sf = folder / "state.json"
        if not sf.is_file():
            continue
        try:
            st = sf.stat()
            if st.st_mtime > latest_mtime:
                latest_mtime = st.st_mtime
            data = json.loads(sf.read_text())
            if isinstance(data, dict) and "stage" in data:
                states.append(data)
        except (OSError, ValueError):
            continue
    return states, latest_mtime


def stop_unit(base: str, runner=subprocess.run) -> None:
    for suffix in (".timer", ".service"):
        runner(
            ["systemctl", "--user", "stop", f"{base}{suffix}"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )


def stop_all_units(runner=subprocess.run) -> int:
    proc = runner(
        [
            "systemctl",
            "--user",
            "list-units",
            "--type=timer",
            "--all",
            "--no-legend",
            "--no-pager",
            f"{UNIT_PREFIX}*.timer",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    stopped = 0
    for line in (proc.stdout or "").splitlines():
        parts = line.split()
        if not parts:
            continue
        name = parts[0]
        if name.startswith(UNIT_PREFIX) and name.endswith(".timer"):
            stop_unit(name[: -len(".timer")], runner=runner)
            stopped += 1
    return stopped


def resolve_exec_cmd() -> list[str]:
    installed = shutil.which("e2e-watchdog")
    if installed:
        return [installed]
    return [sys.executable, os.path.realpath(__file__)]


def cmd_start(args: argparse.Namespace, runner=subprocess.run, now=now_ts) -> int:
    run_dir = Path(args.run_dir).resolve()
    if not run_dir.is_dir():
        sys.exit(f"run dir does not exist: {run_dir}")
    interval_s = parse_duration(args.interval)
    min_poke_s = parse_duration(args.min_poke_interval)
    max_age_s = parse_duration(args.max_age)
    stale_after_s = parse_duration(args.stale_after)
    base = unit_name(args.agent)

    state_path = run_dir / STATE_FILE
    state = load_json(state_path)
    ts = now()
    _, latest_mtime = read_feature_states(run_dir)
    state.update(
        {
            "agent_id": args.agent,
            "run_dir": str(run_dir),
            "unit": base,
            "paused": False if args.unpause else bool(state.get("paused", False)),
            "finished": False,
            "interval_s": interval_s,
            "min_poke_interval_s": min_poke_s,
            "max_age_s": max_age_s,
            "stale_after_s": stale_after_s,
            "started_at": state.get("started_at", ts),
            "expires_at": ts + max_age_s,
            "last_progress_at": max(float(state.get("last_progress_at", 0.0)), latest_mtime, ts),
            "consecutive_paseo_errors": 0,
            "stopped_reason": None,
            "updated": iso_from_ts(ts),
        }
    )
    save_json(state_path, state)

    stop_unit(base, runner=runner)
    exec_cmd = resolve_exec_cmd()
    cmd = [
        "systemd-run",
        "--user",
        f"--unit={base}",
        f"--description=e2e-roles watchdog for {args.agent}",
        f"--on-active={interval_s}s",
        f"--on-unit-active={interval_s}s",
        "--property=CollectMode=inactive-or-failed",
        f"--setenv=PATH={os.environ.get('PATH', '')}",
        *exec_cmd,
        "check",
        "--agent",
        args.agent,
        "--run-dir",
        str(run_dir),
    ]
    res = runner(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        sys.stderr.write(res.stderr or res.stdout or "systemd-run failed\n")
        return res.returncode
    print(f"started {base}.timer (interval={interval_s}s, expires={iso_from_ts(state['expires_at'])})")
    return 0


def cmd_pause(args: argparse.Namespace, paused: bool, now=now_ts) -> int:
    run_dir = Path(args.run_dir).resolve()
    state_path = run_dir / STATE_FILE
    state = load_json(state_path)
    ts = now()
    state["paused"] = paused
    if not paused and "max_age_s" in state:
        state["expires_at"] = ts + int(state["max_age_s"])
    state["updated"] = iso_from_ts(ts)
    save_json(state_path, state)
    print(f"{'paused' if paused else 'unpaused'} {state_path}")
    return 0


def cmd_stop(args: argparse.Namespace, runner=subprocess.run, now=now_ts) -> int:
    if args.all:
        n = stop_all_units(runner=runner)
        print(f"stopped {n} watchdog timer(s)")
        return 0
    if not args.agent:
        sys.exit("pass --agent <id> or --all")
    base = unit_name(args.agent)
    if args.run_dir:
        run_dir = Path(args.run_dir).resolve()
        state_path = run_dir / STATE_FILE
        if run_dir.is_dir():
            state = load_json(state_path)
            state["finished"] = True
            state["stopped_reason"] = "explicit_stop"
            state["updated"] = iso_from_ts(now())
            save_json(state_path, state)
    stop_unit(base, runner=runner)
    print(f"stopped {base}.timer")
    return 0


def find_descendants(root_id: str, agents: list[dict]) -> list[dict]:
    """Return all live (non-archived, non-closed) descendants of root_id via parent links
    and any live sibling agents inside a descendant's feature workspace."""
    live = [a for a in agents if not a.get("archivedAt") and a.get("status") != "closed"]
    by_parent: dict[str, list[dict]] = {}
    for a in live:
        parent = (a.get("labels") or {}).get("paseo.parent-agent-id")
        if parent:
            by_parent.setdefault(parent, []).append(a)

    seen: set[str] = {root_id}
    descendants: list[dict] = []
    queue = [root_id]
    while queue:
        cur = queue.pop(0)
        for child in by_parent.get(cur, ()):
            cid = child.get("id")
            if cid and cid not in seen:
                seen.add(cid)
                descendants.append(child)
                queue.append(cid)

    # Also include live agents sharing a descendant's feature workspace (excluding root's own workspace).
    root = next((a for a in agents if a.get("id") == root_id), None)
    root_ws = root.get("workspaceId") if root else None
    desc_workspaces = {
        a.get("workspaceId")
        for a in descendants
        if a.get("workspaceId") and a.get("workspaceId") != root_ws
    }
    if desc_workspaces:
        for a in live:
            aid = a.get("id")
            if aid and aid not in seen and a.get("workspaceId") in desc_workspaces:
                seen.add(aid)
                descendants.append(a)

    return descendants


def evaluate_tick(
    agent_id: str,
    run_dir: Path,
    state: dict,
    feature_states: list[dict],
    latest_mtime: float,
    agents: list[dict] | None,
    paseo_ok: bool,
    ts: float,
) -> tuple[str, str]:
    """Pure decision function returning (action, reason).

    action is one of: 'stop', 'noop', 'poke'.
    """
    if not run_dir.is_dir():
        return "stop", "run_dir_missing"
    if state.get("finished"):
        return "stop", "finished"
    if feature_states and all(f.get("stage") in DONE_STAGES for f in feature_states):
        return "stop", "all_done"

    last_progress = max(float(state.get("last_progress_at", 0.0)), latest_mtime)
    max_age_s = int(state.get("max_age_s", 48 * 3600))
    if latest_mtime > float(state.get("last_progress_at", 0.0)):
        state["last_progress_at"] = latest_mtime
        state["expires_at"] = ts + max_age_s
    elif not state.get("last_progress_at"):
        state["last_progress_at"] = ts

    expires_at = float(state.get("expires_at", ts + max_age_s))
    if ts > expires_at:
        return "stop", "ttl_expired"

    stale_after_s = int(state.get("stale_after_s", 24 * 3600))
    if state.get("last_poke_at") and (ts - last_progress) > stale_after_s:
        return "stop", "stale_no_progress"

    if state.get("paused"):
        return "noop", "paused"

    if not paseo_ok or agents is None:
        errs = int(state.get("consecutive_paseo_errors", 0)) + 1
        state["consecutive_paseo_errors"] = errs
        if errs >= MAX_PASEO_ERRORS:
            return "stop", "paseo_unreachable"
        return "noop", f"paseo_error_{errs}"
    state["consecutive_paseo_errors"] = 0

    orch = next((a for a in agents if a.get("id") == agent_id), None)
    if orch is None or orch.get("archivedAt") or orch.get("status") == "closed":
        return "stop", "agent_gone"

    if orch.get("status") == "running":
        return "noop", "orchestrator_running"

    unfinished = [f for f in feature_states if f.get("stage") not in DONE_STAGES]
    has_ready = any(f.get("stage") == "ready" for f in unfinished)
    all_waiting_on_user = bool(unfinished) and all(
        isinstance(f.get("decision"), str) and f["decision"].startswith("user:")
        for f in unfinished
    )

    descendants = find_descendants(agent_id, agents)
    any_descendant_running = any(a.get("status") == "running" for a in descendants)

    if all_waiting_on_user and not has_ready:
        return "noop", "waiting_on_user"

    if orch.get("status") == "idle" and any_descendant_running and not has_ready:
        return "noop", "descendants_running"

    min_poke_s = int(state.get("min_poke_interval_s", 15 * 60))
    last_poke = float(state.get("last_poke_at", 0.0))
    if last_poke and (ts - last_poke) < min_poke_s:
        return "noop", "rate_limited"

    return "poke", f"orchestrator_{orch.get('status') or 'stopped'}"


def cmd_check(args: argparse.Namespace, runner=subprocess.run, now=now_ts) -> int:
    run_dir = Path(args.run_dir).resolve()
    base = unit_name(args.agent)
    if not run_dir.is_dir():
        stop_unit(base, runner=runner)
        return 0

    state_path = run_dir / STATE_FILE
    state = load_json(state_path)
    ts = now()
    feature_states, latest_mtime = read_feature_states(run_dir)

    paseo_ok = False
    agents = None
    proc = runner(
        ["paseo", "ls", "-g", "-a", "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode == 0:
        try:
            parsed = json.loads(proc.stdout)
            if isinstance(parsed, list):
                agents = parsed
                paseo_ok = True
        except ValueError:
            pass

    action, reason = evaluate_tick(
        agent_id=args.agent,
        run_dir=run_dir,
        state=state,
        feature_states=feature_states,
        latest_mtime=latest_mtime,
        agents=agents,
        paseo_ok=paseo_ok,
        ts=ts,
    )

    state["last_check_at"] = ts
    state["last_check_result"] = f"{action}:{reason}"
    state["updated"] = iso_from_ts(ts)

    if action == "stop":
        state["finished"] = True
        state["stopped_reason"] = reason
        save_json(state_path, state)
        stop_unit(base, runner=runner)
        return 0

    if action == "poke":
        send = runner(
            [
                "paseo",
                "send",
                "--no-wait",
                "--behavior",
                "queue",
                args.agent,
                WAKE_PROMPT,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        state["last_poke_at"] = ts
        state["last_poke_rc"] = send.returncode

    save_json(state_path, state)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Per-session watchdog for e2e-roles orchestrators")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("start", help="Start or refresh a per-session watchdog timer")
    s.add_argument("--agent", required=True)
    s.add_argument("--run-dir", required=True)
    s.add_argument("--interval", default="10m")
    s.add_argument("--min-poke-interval", default="15m")
    s.add_argument("--max-age", default="48h")
    s.add_argument("--stale-after", default="24h")
    s.add_argument("--unpause", action="store_true")

    c = sub.add_parser("check", help="Run one watchdog tick (called by systemd timer)")
    c.add_argument("--agent", required=True)
    c.add_argument("--run-dir", required=True)

    pa = sub.add_parser("pause", help="Mark run owner-paused (suppresses pokes)")
    pa.add_argument("--run-dir", required=True)

    up = sub.add_parser("unpause", help="Clear owner-pause and refresh TTL")
    up.add_argument("--run-dir", required=True)

    st = sub.add_parser("stop", help="Stop one or all watchdog timers")
    st.add_argument("--agent")
    st.add_argument("--run-dir")
    st.add_argument("--all", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.cmd == "start":
        return cmd_start(args)
    if args.cmd == "check":
        return cmd_check(args)
    if args.cmd == "pause":
        return cmd_pause(args, paused=True)
    if args.cmd == "unpause":
        return cmd_pause(args, paused=False)
    if args.cmd == "stop":
        return cmd_stop(args)
    return 2


if __name__ == "__main__":
    sys.exit(main())
