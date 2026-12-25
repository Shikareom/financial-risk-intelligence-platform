"""Run on demand using the suite Python. All API tests use a temporary SQLite DB."""
from pathlib import Path
import os
import tempfile
import time
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from . import instrumentation as watch
from .exporter import read_snapshot


class MonitoringTests(unittest.TestCase):
    def test_unchanged_output(self):
        result = {"status":"metric_found","value": 2.31}
        original = SimpleNamespace(TASKS=["current_ratio"], call=lambda *args: result)
        tools = watch.MeasuredTools(original)
        self.assertIs(result, tools.call("india", "current_ratio"))
        self.assertIn('risk_tool_last_seconds{task="current_ratio"}', tools.render())

    def test_unknown_and_sensitive_strings(self):
        original = SimpleNamespace(TASKS=[], call=lambda *args: {"status":"PRIVATE"})
        tools = watch.MeasuredTools(original)
        tools.call("india","PRIVATE","PRIVATE",True)
        self.assertNotIn("PRIVATE", tools.render())

    def test_errors_propagate(self):
        def fail(*args):
            raise ValueError("PRIVATE")
        tools = watch.MeasuredTools(SimpleNamespace(TASKS=["planner"], call=fail))
        with self.assertRaises(ValueError):
            tools.call("india","planner","PRIVATE",True)
        self.assertIn('outcome="exception"', tools.render())
        self.assertNotIn("PRIVATE", tools.render())

    def test_stale_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "live.prom"
            self.assertIsNone(read_snapshot(p))
            p.write_text("risk_live_snapshot_unixtime 100\n")
            self.assertIsNone(read_snapshot(p))
            p.write_text("invalid\n")
            self.assertIsNone(read_snapshot(p))

    def test_live_api(self):
        from fastapi.testclient import TestClient
        from risk_suite import service, config
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, RISK_DATABASE_URL=""), \
                patch.object(config, "STATE", Path(d)), patch.object(service,"tools_enabled",True), \
                patch.object(service.bridge,"call", return_value={"status":"metric_found","value":2.31}), \
                patch.object(service,"bridge",service.bridge), \
                patch.object(service.app.router,"lifespan_context",service.app.router.lifespan_context):
            path=Path(d)/"live.prom"
            with TestClient(watch.instrument(service,path)) as c:
                self.assertEqual(c.get("/ready").status_code,200)
                body = {"market":"india","task":"current_ratio","question":"PRIVATE"}
                self.assertEqual(c.post("/api/tools",json=body).status_code,403)
                r=c.post("/api/tools",json=body,headers={"X-Review":"local"})
                self.assertEqual(r.json()["result"]["value"],2.31)
                self.assertEqual(c.get("/api/jobs/india").json()[0]["id"],r.json()["id"])
                for _ in range(70):
                    if path.exists() and "metric_found" in path.read_text():
                        break
                    time.sleep(.1)
                text=read_snapshot(path).decode()
                self.assertIn('financial_p95_ms',text)
                self.assertIn('outcome="metric_found"',text)
                self.assertNotIn("PRIVATE",text)


if __name__=="__main__":
    unittest.main()
