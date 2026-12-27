#!/usr/bin/env python3
"""Print the state of every feature: overview.py <run directory>

Reads features/<FID>/state.json, which each feature lead writes. Exits 1 if one is missing or invalid.
"""
import json
import sys
from pathlib import Path

STAGES = ("design", "execute", "review", "candidate", "ready", "integrating", "integrated")
FIELDS = ("feature", "stage", "head", "decision", "blocked_on", "next", "updated")
GROUPS = ("Decision needed", "Blocked", "Ready to integrate", "In progress", "Integrated")


def load(folder):
    state = json.loads((folder / "state.json").read_text())
    if not isinstance(state, dict):
        raise ValueError("not an object")
    missing = [field for field in FIELDS if field not in state]
    if missing:
        raise ValueError("missing " + ", ".join(missing))
    if state["feature"] != folder.name:
        raise ValueError(f"feature is {state['feature']!r}")
    if state["stage"] not in STAGES:
        raise ValueError(f"unknown stage {state['stage']!r}")
    return state


def group(state):
    if state["decision"]:
        return "Decision needed"
    if state["blocked_on"]:
        return "Blocked"
    if state["stage"] == "ready":
        return "Ready to integrate"
    return "Integrated" if state["stage"] == "integrated" else "In progress"


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    features = Path(sys.argv[1]) / "features"
    if not features.is_dir():
        sys.exit(f"no such directory: {features}")
    groups = {name: [] for name in GROUPS}
    invalid = []
    for folder in sorted(path for path in features.iterdir() if path.is_dir()):
        try:
            state = load(folder)
        except (OSError, ValueError) as error:
            invalid.append(f"- {folder.name}: {error}")
            continue
        detail = state["decision"] or state["blocked_on"] or state["next"]
        groups[group(state)].append(
            f"- {state['feature']} [{state['stage']}] {str(state['head'])[:12]}: {detail} ({state['updated']})"
        )
    for name, lines in [*groups.items(), ("Missing or invalid state", invalid)]:
        if lines:
            print(f"## {name}\n\n" + "\n".join(lines) + "\n")
    return 1 if invalid else 0


if __name__ == "__main__":
    sys.exit(main())
