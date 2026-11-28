"""Fixed-input probe contracts; all upstream calls are simulated."""
import asyncio
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from api.synthetic_kilo import SyntheticProbeQuota, _reserve_quota, router
from core.config import settings
from core.database import get_db
from core.security import create_access_token
from models.medical import User

class SyntheticKiloTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.engine = create_async_engine("sqlite+aiosqlite:///" + str(Path(cls.tmp.name) / "probe.db"))
        cls.sessions = async_sessionmaker(cls.engine, expire_on_commit=False)
        async def setup():
            async with cls.engine.begin() as conn:
                await conn.run_sync(User.__table__.create, checkfirst=True)
                await conn.run_sync(SyntheticProbeQuota.__table__.create, checkfirst=True)
            async with cls.sessions() as db:
                db.add_all([User(id=11, email="admin@example.test", hashed_password="test", full_name="Admin", role="admin", is_active=True), User(id=12, email="patient@example.test", hashed_password="test", full_name="Patient", role="patient", is_active=True)])
                await db.commit()
        asyncio.run(setup())
        app = FastAPI()
        async def override_db():
            async with cls.sessions() as db:
                yield db
        app.dependency_overrides[get_db] = override_db
        app.include_router(router, prefix="/api/v1")
        cls.client = TestClient(app)
        cls.admin = {"Authorization": "Bearer " + create_access_token("11")}
        cls.patient = {"Authorization": "Bearer " + create_access_token("12")}
    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        asyncio.run(cls.engine.dispose())
        cls.tmp.cleanup()
    def setUp(self):
        async def clear():
            async with self.engine.begin() as conn:
                await conn.execute(SyntheticProbeQuota.__table__.delete())
        asyncio.run(clear())
        env = patch.dict(os.environ, {"SYNTHETIC_KILO_ENABLED": "1", "SYNTHETIC_KILO_ISOLATED_DB": "1", "VERCEL": "", "VERCEL_ENV": ""})
        env.start()
        self.addCleanup(env.stop)
        prod = patch.object(settings, "ENVIRONMENT", "test")
        prod.start()
        self.addCleanup(prod.stop)
    def test_auth_gate_and_forbidden_body(self):
        url = "/api/v1/research/synthetic-kilo"
        self.assertEqual(self.client.post(url).status_code, 401)
        self.assertEqual(self.client.post(url, headers=self.patient).status_code, 403)
        with patch("api.synthetic_kilo.LocalLLMClient") as upstream:
            self.assertEqual(self.client.post(url, headers=self.admin, json={"query": "private text"}).status_code, 400)
            upstream.assert_not_called()
        os.environ["SYNTHETIC_KILO_ENABLED"] = "0"
        self.assertEqual(self.client.post(url, headers=self.admin).status_code, 404)
        os.environ["SYNTHETIC_KILO_ENABLED"] = "1"
        os.environ["VERCEL_ENV"] = "production"
        self.assertEqual(self.client.post(url, headers=self.admin).status_code, 404)
    def test_synthetic_only_request_and_durable_limit(self):
        url = "/api/v1/research/synthetic-kilo"
        with patch("api.synthetic_kilo.LocalLLMClient") as upstream:
            upstream.return_value.complete.return_value = "4"
            first = self.client.post(url, headers=self.admin)
            second = self.client.post(url, headers=self.admin)
        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(set(first.json()), {"provider", "status", "latency_ms"})
        self.assertEqual(first.json()["status"], "ok")
        self.assertEqual(second.status_code, 429)
        upstream.assert_called_once_with(endpoint="https://ai-gateway.kilo.ai/api/v1/chat/completions", model="baidu/ernie-5.5-flash-preview:free", timeout=30)
        upstream.return_value.complete.assert_called_once_with([{"role": "user", "content": "What is 2 plus 2? Reply only with one number."}], max_tokens=350)
    def test_concurrent_reservations_do_not_bypass_limit(self):
        async def claim():
            async with self.sessions() as db:
                return await _reserve_quota(db, 11)
        async def race():
            return await asyncio.gather(claim(), claim())
        self.assertEqual(sorted(asyncio.run(race())), [False, True])
    def test_serverless_requires_shared_postgresql(self):
        os.environ["VERCEL"] = "1"
        os.environ["VERCEL_ENV"] = "preview"
        response = self.client.post("/api/v1/research/synthetic-kilo", headers=self.admin)
        self.assertEqual(response.status_code, 503)

if __name__ == "__main__":
    unittest.main()
