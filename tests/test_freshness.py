"""The freshness check script: age arithmetic and exit codes, with a fixed clock and no network."""

import importlib.util
import json
import os
import tempfile
import unittest
from datetime import datetime, timezone

import helpers  # noqa: F401  (blocks sockets)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, ".github", "scripts", "check_freshness.py")
spec = importlib.util.spec_from_file_location("check_freshness", SCRIPT)
cf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cf)

NOW = datetime(2026, 12, 2, 12, 0, 0, tzinfo=timezone.utc)


class FreshnessTests(unittest.TestCase):
    def test_recent_feed_passes(self):
        ok, _ = cf.check({"generated_at": "2026-12-02T10:00:00Z"}, 48, NOW)
        self.assertTrue(ok)

    def test_old_feed_fails(self):
        ok, message = cf.check({"generated_at": "2026-11-30T11:00:00Z"}, 48, NOW)
        self.assertFalse(ok)
        self.assertIn("49.0 hours", message)

    def test_exactly_at_the_limit_passes(self):
        ok, _ = cf.check({"generated_at": "2026-11-30T12:00:00Z"}, 48, NOW)
        self.assertTrue(ok)

    def test_future_time_fails_but_small_skew_passes(self):
        self.assertFalse(cf.check({"generated_at": "2026-12-02T13:00:00Z"}, 48, NOW)[0])
        self.assertTrue(cf.check({"generated_at": "2026-12-02T12:02:00Z"}, 48, NOW)[0])

    def test_bad_manifests_fail(self):
        for bad in ({}, {"generated_at": 5}, {"generated_at": "yesterday"},
                    {"generated_at": "2026-12-02T10:00:00+02:00"}, [], None):
            self.assertFalse(cf.check(bad, 48, NOW)[0], bad)

    def test_main_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "manifest.json")
            with open(path, "w") as handle:
                json.dump({"generated_at": "2026-12-02T10:00:00Z"}, handle)
            self.assertEqual(cf.main(["--now", "2026-12-02T12:00:00Z", path, "48"]), 0)
            self.assertEqual(cf.main(["--now", "2026-12-10T12:00:00Z", path, "48"]), 1)
            self.assertEqual(cf.main([os.path.join(tmp, "missing.json"), "48"]), 1)
            self.assertEqual(cf.main([path]), 2)


if __name__ == "__main__":
    unittest.main()
