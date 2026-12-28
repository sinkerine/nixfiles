import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), Path(__file__).with_name(f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


watchdog = load("hk-watchdog")
state = load("proxy-state")


class Stop(Exception):
    pass


def up(cloudflare, sachi, us):
    return {"cloudflare": cloudflare, "sachi": sachi, "us": us}


HEALTHY = up(True, True, True)
DIRECT_STUCK = up(False, False, True)
US_STUCK = up(True, True, False)
ALL_DOWN = up(False, False, False)


class WatchdogTests(unittest.TestCase):
    def test_stuck_path(self):
        for result, expected in (
            (HEALTHY, None), (ALL_DOWN, None),
            (DIRECT_STUCK, "hk-direct"), (US_STUCK, "hk-us"),
            (up(False, True, True), None),   # Cloudflare outage
            (up(True, False, True), None),   # sachi's web server down
            (up(True, False, False), None),  # sachi down, taking hk-us with it
        ):
            with self.subTest(result=result):
                self.assertEqual(watchdog.stuck_path(result), expected)

    def recoveries(self, results):
        """Feed one result per 30s check; return the checks that recovered."""
        clock = {"now": 1000, "check": 0}
        recovered = []

        def sleep(seconds):
            if clock["check"] == len(results):
                raise Stop
            clock["now"] += seconds
            clock["check"] += 1

        def run(command, **_):
            if command[0] == watchdog.SYSTEMCTL:
                recovered.append(clock["check"])
            return subprocess.CompletedProcess(command, 0)

        with tempfile.TemporaryDirectory() as temp, \
                patch.object(watchdog, "STAMP", Path(temp) / "stamp"), \
                patch.object(watchdog, "probe_all", lambda: results[clock["check"] - 1]), \
                patch.object(watchdog.time, "sleep", sleep), \
                patch.object(watchdog.time, "monotonic", lambda: clock["now"]), \
                patch.object(watchdog.subprocess, "run", run), \
                patch("builtins.print"), self.assertRaises(Stop):
            watchdog.main()
        return recovered

    def test_needs_three_consecutive_failures_of_one_path(self):
        self.assertEqual(self.recoveries([DIRECT_STUCK] * 3), [3])
        self.assertEqual(self.recoveries([DIRECT_STUCK, DIRECT_STUCK, HEALTHY] * 3), [])
        self.assertEqual(self.recoveries([DIRECT_STUCK, DIRECT_STUCK, US_STUCK, US_STUCK]), [])
        self.assertEqual(self.recoveries([ALL_DOWN] * 10), [])

    def test_cooldown_limits_recoveries(self):
        self.assertEqual(self.recoveries([DIRECT_STUCK] * 24), [3, 23])


class RecoverTests(unittest.TestCase):
    def recover(self, choice, active, select_results=(None,), on_sleep=lambda directory: None):
        calls, sleeps, results = [], [], iter(select_results)

        def run(command, **_):
            calls.append(command[1])
            return subprocess.CompletedProcess(command, 0 if active.pop(0) else 3)

        def select(selected):
            calls.append(selected)
            error = next(results)
            if error:
                raise error

        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            (directory / "state").write_text(choice + "\n")

            def sleep(seconds):
                sleeps.append(seconds)
                on_sleep(directory)

            with patch.object(state, "STATE_DIR", directory), \
                    patch.object(state, "STATE_FILE", directory / "state"), \
                    patch.object(state.subprocess, "run", run), \
                    patch.object(state, "systemctl", lambda action, unit: calls.append(action)), \
                    patch.object(state, "select", select), \
                    patch.object(state.time, "sleep", sleep), patch("builtins.print"):
                state.main(["recover"])
        return calls, sleeps

    def test_restarts_and_reselects(self):
        self.assertEqual(self.recover("michiru", [True]), (["is-active", "stop", "michiru"], []))

    def test_leaves_other_selections_alone(self):
        for choice in ("off", "on", "sachi"):
            self.assertEqual(self.recover(choice, []), ([], []))

    def test_retries_until_selected(self):
        calls, sleeps = self.recover("michiru", [True, False, False], [RuntimeError(), RuntimeError(), None])
        self.assertEqual(calls.count("michiru"), 3)
        self.assertEqual(sleeps, [15, 30])

    def test_retry_yields_to_user(self):
        calls, _ = self.recover("michiru", [True], [RuntimeError()],
                                lambda directory: (directory / "state").write_text("off\n"))
        self.assertEqual(calls.count("michiru"), 1)
        calls, _ = self.recover("michiru", [True, True], [RuntimeError()])
        self.assertEqual(calls.count("michiru"), 1)


if __name__ == "__main__":
    unittest.main()
