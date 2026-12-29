#!/usr/bin/env python3
"""Unit tests for e2e-roles watchdog.py."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import watchdog


def make_run_dir(tmp: Path, features: dict[str, dict]) -> Path:
    run_dir = tmp / "run"
    for fid, st in features.items():
        d = run_dir / "features" / fid
        d.mkdir(parents=True, exist_ok=True)
        (d / "state.json").write_text(json.dumps({"feature": fid, **st}))
    return run_dir


class WatchdogTests(unittest.TestCase):
    def test_stops_when_run_dir_missing(self):
        action, reason = watchdog.evaluate_tick(
            agent_id="orch-1",
            run_dir=Path("/nonexistent/e2e-watchdog-test"),
            state={},
            feature_states=[],
            latest_mtime=0.0,
            agents=[],
            paseo_ok=True,
            ts=1000.0,
        )
        self.assertEqual((action, reason), ("stop", "run_dir_missing"))

    def test_stops_when_all_features_integrated_or_closed(self):
        with tempfile.TemporaryDirectory() as td:
            rd = make_run_dir(Path(td), {"F01": {"stage": "integrated"}, "F02": {"stage": "closed"}})
            states, mtime = watchdog.read_feature_states(rd)
            action, reason = watchdog.evaluate_tick(
                "orch-1", rd, {}, states, mtime, [{"id": "orch-1", "status": "idle"}], True, 1000.0
            )
            self.assertEqual((action, reason), ("stop", "all_done"))

    def test_stops_when_agent_archived_or_missing(self):
        with tempfile.TemporaryDirectory() as td:
            rd = make_run_dir(Path(td), {"F01": {"stage": "execute"}})
            states, mtime = watchdog.read_feature_states(rd)
            for agents in ([], [{"id": "orch-1", "status": "closed"}], [{"id": "orch-1", "status": "idle", "archivedAt": "2026-12-29T00:00:00Z"}]):
                action, reason = watchdog.evaluate_tick("orch-1", rd, {}, states, mtime, agents, True, 1000.0)
                self.assertEqual((action, reason), ("stop", "agent_gone"))

    def test_noop_when_paused(self):
        with tempfile.TemporaryDirectory() as td:
            rd = make_run_dir(Path(td), {"F01": {"stage": "execute"}})
            states, mtime = watchdog.read_feature_states(rd)
            action, reason = watchdog.evaluate_tick(
                "orch-1", rd, {"paused": True}, states, mtime, [{"id": "orch-1", "status": "idle"}], True, 1000.0
            )
            self.assertEqual((action, reason), ("noop", "paused"))

    def test_noop_when_idle_but_lead_running(self):
        with tempfile.TemporaryDirectory() as td:
            rd = make_run_dir(Path(td), {"F01": {"stage": "execute"}})
            states, mtime = watchdog.read_feature_states(rd)
            agents = [
                {"id": "orch-1", "status": "idle", "archivedAt": None, "labels": {}},
                {"id": "lead-1", "status": "running", "archivedAt": None, "labels": {"paseo.parent-agent-id": "orch-1"}},
            ]
            action, reason = watchdog.evaluate_tick("orch-1", rd, {}, states, mtime, agents, True, 1000.0)
            self.assertEqual((action, reason), ("noop", "descendants_running"))

    def test_noop_when_orch_and_lead_idle_but_executor_descendant_running(self):
        with tempfile.TemporaryDirectory() as td:
            rd = make_run_dir(Path(td), {"F01": {"stage": "execute"}})
            states, mtime = watchdog.read_feature_states(rd)
            agents = [
                {"id": "orch-1", "status": "idle", "archivedAt": None, "workspaceId": "ws-orch", "labels": {}},
                {"id": "lead-1", "status": "idle", "archivedAt": None, "workspaceId": "ws-f01", "labels": {"paseo.parent-agent-id": "orch-1"}},
                {"id": "exec-1", "status": "running", "archivedAt": None, "workspaceId": "ws-f01", "labels": {"paseo.parent-agent-id": "lead-1"}},
            ]
            action, reason = watchdog.evaluate_tick("orch-1", rd, {}, states, mtime, agents, True, 1000.0)
            self.assertEqual((action, reason), ("noop", "descendants_running"))

    def test_noop_when_unfinished_waiting_on_user_and_others_closed(self):
        with tempfile.TemporaryDirectory() as td:
            rd = make_run_dir(
                Path(td),
                {"F01": {"stage": "closed"}, "F02": {"stage": "execute", "decision": "user: pick option"}},
            )
            states, mtime = watchdog.read_feature_states(rd)
            agents = [{"id": "orch-1", "status": "idle", "archivedAt": None, "labels": {}}]
            action, reason = watchdog.evaluate_tick("orch-1", rd, {}, states, mtime, agents, True, 1000.0)
            self.assertEqual((action, reason), ("noop", "waiting_on_user"))

    def test_pokes_when_idle_and_feature_ready(self):
        with tempfile.TemporaryDirectory() as td:
            rd = make_run_dir(Path(td), {"F01": {"stage": "ready"}, "F02": {"stage": "execute"}})
            states, mtime = watchdog.read_feature_states(rd)
            agents = [
                {"id": "orch-1", "status": "idle", "archivedAt": None, "labels": {}},
                {"id": "lead-2", "status": "running", "archivedAt": None, "labels": {"paseo.parent-agent-id": "orch-1"}},
            ]
            action, reason = watchdog.evaluate_tick("orch-1", rd, {}, states, mtime, agents, True, 1000.0)
            self.assertEqual((action, reason), ("poke", "orchestrator_idle"))

    def test_noop_when_all_waiting_on_user(self):
        with tempfile.TemporaryDirectory() as td:
            rd = make_run_dir(Path(td), {"F01": {"stage": "execute", "decision": "user: pick option"}})
            states, mtime = watchdog.read_feature_states(rd)
            agents = [{"id": "orch-1", "status": "idle", "archivedAt": None, "labels": {}}]
            action, reason = watchdog.evaluate_tick("orch-1", rd, {}, states, mtime, agents, True, 1000.0)
            self.assertEqual((action, reason), ("noop", "waiting_on_user"))

    def test_rate_limits_pokes(self):
        with tempfile.TemporaryDirectory() as td:
            rd = make_run_dir(Path(td), {"F01": {"stage": "execute"}})
            states, mtime = watchdog.read_feature_states(rd)
            agents = [{"id": "orch-1", "status": "idle", "archivedAt": None, "labels": {}}]
            st = {"last_poke_at": 1000.0, "min_poke_interval_s": 900, "last_progress_at": 1000.0, "expires_at": 99999.0}
            self.assertEqual(
                watchdog.evaluate_tick("orch-1", rd, st, states, mtime, agents, True, 1500.0),
                ("noop", "rate_limited"),
            )
            self.assertEqual(
                watchdog.evaluate_tick("orch-1", rd, st, states, mtime, agents, True, 2000.0),
                ("poke", "orchestrator_idle"),
            )

    def test_paseo_errors_tolerate_transient_then_stop(self):
        with tempfile.TemporaryDirectory() as td:
            rd = make_run_dir(Path(td), {"F01": {"stage": "execute"}})
            states, mtime = watchdog.read_feature_states(rd)
            st = {"last_progress_at": 1000.0, "expires_at": 99999.0}
            for i in range(1, watchdog.MAX_PASEO_ERRORS):
                action, reason = watchdog.evaluate_tick("orch-1", rd, st, states, mtime, None, False, 1000.0 + i)
                self.assertEqual((action, reason), ("noop", f"paseo_error_{i}"))
            action, reason = watchdog.evaluate_tick("orch-1", rd, st, states, mtime, None, False, 2000.0)
            self.assertEqual((action, reason), ("stop", "paseo_unreachable"))

    def test_stops_on_ttl_and_stale_no_progress(self):
        with tempfile.TemporaryDirectory() as td:
            rd = make_run_dir(Path(td), {"F01": {"stage": "execute"}})
            states, mtime = watchdog.read_feature_states(rd)
            st_ttl = {"last_progress_at": mtime + 10, "expires_at": 5000.0}
            self.assertEqual(
                watchdog.evaluate_tick("orch-1", rd, st_ttl, states, mtime, [], True, 6000.0),
                ("stop", "ttl_expired"),
            )
            st_stale = {"last_progress_at": mtime + 10, "last_poke_at": mtime + 20, "stale_after_s": 100, "expires_at": mtime + 99999}
            self.assertEqual(
                watchdog.evaluate_tick("orch-1", rd, st_stale, states, mtime, [], True, mtime + 200),
                ("stop", "stale_no_progress"),
            )

    def test_cmd_check_invokes_stop_unit_when_run_dir_gone(self):
        calls = []
        def fake_run(cmd, **kw):
            calls.append(cmd)
            return SimpleNamespace(returncode=0, stdout="", stderr="")
        rc = watchdog.cmd_check(SimpleNamespace(agent="abc-123", run_dir="/nonexistent/watchdog-dir"), runner=fake_run)
        self.assertEqual(rc, 0)
        self.assertTrue(any(c[:3] == ["systemctl", "--user", "stop"] and "e2e-watchdog-abc-123.timer" in c for c in calls))


if __name__ == "__main__":
    unittest.main()
