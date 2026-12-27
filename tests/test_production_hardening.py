"""Production-hardening branch tests: operational privacy, overload, restore safety."""
import asyncio
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import httpx
from twiggy import db
from twiggy import ops
from twiggy.main import app
from twiggy.models import Profile
from scripts.backup_db import snapshot, verify

class AdmissionTests(unittest.TestCase):
    def test_overload_rate_window_and_release(self):
        now = [100.]
        limiter = ops.ChatAdmission(lambda: now[0])
        with patch.dict(os.environ, {"CHAT_MAX_IN_FLIGHT": "2", "CHAT_REQUESTS_PER_MINUTE": "2"}):
            limiter.acquire("a")
            with self.assertRaises(ops.AdmissionRejected) as e:
                limiter.acquire("a")
            self.assertEqual(e.exception.code, "CHAT_BUSY")
            limiter.acquire("b")
            with self.assertRaises(ops.AdmissionRejected):
                limiter.acquire("c")
            limiter.release("a")
            limiter.acquire("a")
            limiter.release("a")
            with self.assertRaises(ops.AdmissionRejected) as e:
                limiter.acquire("a")
            self.assertEqual(e.exception.retry_after, 60)
            now[0] += 60
            limiter.acquire("a")
            limiter.release("a")
            limiter.release("b")
            self.assertEqual(limiter.count(), 0)

    def test_active_buckets_never_evicted_and_stale_buckets_reclaimed(self):
        now = [0.]
        limiter = ops.ChatAdmission(lambda: now[0], max_users=2)
        with patch.dict(os.environ, {"CHAT_MAX_IN_FLIGHT": "2", "CHAT_REQUESTS_PER_MINUTE": "1"}):
            for u in ("a", "b"):
                limiter.acquire(u)
                limiter.release(u)
            with self.assertRaises(ops.AdmissionRejected):
                limiter.acquire("c")
            now[0] = 61.
            limiter.acquire("c")
            self.assertLessEqual(len(limiter.history), 2)

class HTTPTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.original_path = db.DB_PATH
        db.DB_PATH = str(Path(self.temp.name) / "db.sqlite")
        db.init()
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
        self.key = "x" * 40

    async def asyncTearDown(self):
        await self.client.aclose()
        db.DB_PATH = self.original_path
        self.temp.cleanup()

    async def test_readiness_and_safe_missing_db(self):
        r = await self.client.get("/ready")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["status"], "ready")
        missing = Path(self.temp.name) / "missing.sqlite"
        old = db.DB_PATH
        db.DB_PATH = str(missing)
        try:
            r = await self.client.get("/ready")
            self.assertEqual(r.status_code, 503)
            self.assertEqual(r.json(), {"status": "not_ready"})
            self.assertFalse(missing.exists())
        finally:
            db.DB_PATH = old

    async def test_metrics_auth_request_id_and_privacy(self):
        with patch.dict(os.environ, {"OPS_METRICS_KEY": ""}):
            self.assertEqual((await self.client.get("/ops/metrics")).status_code, 404)
        with patch.dict(os.environ, {"OPS_METRICS_KEY": self.key}):
            self.assertEqual((await self.client.get("/ops/metrics")).status_code, 401)
            self.assertEqual((await self.client.get("/ops/metrics", headers={"X-Ops-Key": "wrong"})).status_code, 401)
            a = await self.client.get("/health", headers={"X-Request-ID": "malicious"})
            b = await self.client.get("/health")
            self.assertRegex(a.headers["X-Request-ID"], r"^[0-9a-f]{32}$")
            self.assertNotEqual(a.headers["X-Request-ID"], b.headers["X-Request-ID"])
            with self.assertLogs(ops.LOG, level="INFO") as logs:
                await self.client.get("/not-a-known-route-PRIVATE-EMAIL?secret=TOPSECRET")
            line = "\n".join(logs.output)
            self.assertNotIn("PRIVATE-EMAIL", line)
            self.assertNotIn("TOPSECRET", line)
            r = await self.client.get("/ops/metrics", headers={"X-Ops-Key": self.key})
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.headers["cache-control"], "no-store")
            self.assertNotIn(self.key, r.text)
            self.assertNotIn("PRIVATE-EMAIL", r.text)
            self.assertTrue(any(x["group"] == "health" for x in r.json()["requests"]))
            self.assertEqual(r.json()["scope"], "process")

    async def test_chat_concurrent_admission_and_retry(self):
        from twiggy import main
        starts, finish = asyncio.Event(), asyncio.Event()
        async def fake_agent(*args, **kw):
            starts.set()
            await finish.wait()
            return {"message": "test reply"}
        token = db.create_user(Profile())
        h = {"Authorization": "Bearer " + token}
        with patch.object(main, "run_agent", fake_agent), patch.dict(os.environ, {"CHAT_MAX_IN_FLIGHT": "1","CHAT_REQUESTS_PER_MINUTE": "10"}):
            first = asyncio.create_task(self.client.post("/api/chat", json={"message":"first"},headers=h))
            await asyncio.wait_for(starts.wait(), 4)
            try:
                r = await self.client.post("/api/chat", json={"message":"second"},headers=h)
                self.assertEqual(r.status_code, 429)
                self.assertEqual(r.json()["error"], "CHAT_BUSY")
                self.assertEqual(r.headers["retry-after"], "2")
            finally:
                finish.set()
                r = await asyncio.wait_for(first, 4)
            self.assertEqual(r.status_code, 200)
            self.assertIn('"type": "done"', r.text)
            await asyncio.sleep(0)
            self.assertEqual(main.chat_admission.count(), 0)
            r = await self.client.post("/api/chat", json={"message":"retry"},headers=h)
            self.assertEqual(r.status_code, 200)

class BackupTests(unittest.TestCase):
    def test_online_snapshot_keeps_committed_state_and_no_overwrite(self):
        old = db.DB_PATH
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "live.sqlite"
            dest = Path(temp) / "backup.sqlite"
            db.DB_PATH = str(source)
            try:
                db.init()
                token = db.create_user(Profile(city="Bengaluru", diet="veg"))
                user = db.authenticate("Bearer "+token)
                # Hold an actual WAL connection open while backing up.
                with sqlite3.connect(source) as original:
                    snapshot(source, dest)
                verify(dest)
                self.assertEqual(dest.stat().st_mode & 0o777, 0o600)
                db.DB_PATH = str(dest)
                self.assertEqual(db.authenticate("Bearer "+token), user)
                with self.assertRaises(FileExistsError):
                    snapshot(source, dest)
                with self.assertRaises(FileNotFoundError):
                    verify(Path(temp) / "missing.sqlite")
            finally:
                db.DB_PATH = old

class ASGITelemetryTests(unittest.IsolatedAsyncioTestCase):
    def test_agent_observability_only_aggregates_safe_counters(self):
        stats=ops.Telemetry()
        stats.agent_result({"message":"PRIVATE", "tool_calls":3,"usage":{"mode":"llm","model":"PRIVATE","input_tokens":100,"output_tokens":20,"provider_attempts":2,"provider_retries":["PRIVATE"]}})
        stats.agent_result({"tool_calls":-1,"usage":{"mode":"deterministic_fallback","input_tokens":"malicious","output_tokens":-1}})
        s=stats.snapshot()
        self.assertEqual(s["agent_modes"]["llm"],1)
        self.assertEqual(s["agent_modes"]["deterministic_fallback"],1)
        self.assertEqual(s["reported_agent_totals"],{"input_tokens":100,"output_tokens":20,"provider_attempts":2,"provider_retries":1,"tool_calls":3})
        self.assertNotIn("PRIVATE",json.dumps(s))


    async def test_stream_completion_and_aborted_response(self):
        captured = []
        async def send(message):
            captured.append(message)
        async def receive():
            return {"type":"http.request"}
        async def stream(scope, receive, send):
            await send({"type":"http.response.start","status":200,"headers":[]})
            await send({"type":"http.response.body","body":b"piece","more_body":True})
            await send({"type":"http.response.body","body":b"done","more_body":False})
        async def abort(scope, receive, send):
            await send({"type":"http.response.start","status":200,"headers":[]})
            raise asyncio.CancelledError
        stats = ops.Telemetry()
        scope={"type":"http","path":"/api/chat","method":"POST"}
        with patch.object(ops, "telemetry", stats):
            await ops.RequestTelemetryMiddleware(stream)(scope, receive, send)
            with self.assertRaises(asyncio.CancelledError):
                await ops.RequestTelemetryMiddleware(abort)(scope, receive, send)
        s=stats.snapshot()
        self.assertEqual(s["requests"][0]["count"],2)
        self.assertEqual(s["requests"][0]["incomplete"],1)
        self.assertEqual(s["inflight_http"],0)

if __name__ == "__main__":
    unittest.main()
