"""Actual Motor read concurrency with scripted replies; not a MongoDB server."""
import asyncio

from mockupdb import MockupDB
from motor.motor_asyncio import AsyncIOMotorClient
import pytest

from app.routes.health import read_health_data
from app.services.integrity_check import _read_releases
from test_health_logging import published


@pytest.mark.parametrize("kind", ["health", "integrity"])
def test_grouped_reads_accept_motor_futures_and_serialize_expected_queries(kind):
    server = MockupDB(auto_ismaster={"ok": 1, "ismaster": True, "isWritablePrimary": True,
                                     "minWireVersion": 0, "maxWireVersion": 17,
                                     "logicalSessionTimeoutMinutes": 30})
    server.run()
    server.autoresponds(lambda req: req.ok() if req.command_name.lower() == "endsessions" else False)

    async def scenario():
        client = AsyncIOMotorClient(server.uri, directConnection=True,
                                    serverSelectionTimeoutMS=2000, socketTimeoutMS=3000)
        db = client["test_fake"]
        task = asyncio.create_task(read_health_data(db) if kind == "health" else _read_releases(db["app_releases"], 5))
        try:
            commands = []
            # Withhold the first response to establish both reads run concurrently.
            for _ in range(2):
                req = await asyncio.to_thread(server.receives, timeout=5)
                assert req.command_name == "find"
                commands.append(req)
            assert not task.done()
            if kind == "health":
                assert {req.doc["find"] for req in commands} == {"app_settings", "app_releases"}
                for req in commands:
                    name = req.doc["find"]
                    doc = {"maintenance": False} if name == "app_settings" else published()
                    req.reply({"ok": 1, "cursor": {"id": 0, "ns": f"test_fake.{name}", "firstBatch": [doc]}})
                assert await asyncio.wait_for(task, timeout=3) == (False, 3)
            else:
                assert all(req.doc["find"] == "app_releases" for req in commands)
                assert {"version_code" in req.doc["filter"] for req in commands} == {True, False}
                for req in commands:
                    current = "version_code" in req.doc["filter"]
                    if current:
                        assert req.doc["filter"]["version_code"] == 5
                    else:
                        assert req.doc["sort"]["version_code"] == -1
                    req.reply({"ok": 1, "cursor": {"id": 0, "ns": "test_fake.app_releases",
                                                   "firstBatch": [{"which": "current" if current else "latest"}]}})
                assert await asyncio.wait_for(task, timeout=3) == ({"which": "current"}, {"which": "latest"})
        finally:
            if not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
            client.close()
    try:
        asyncio.run(scenario())
    finally:
        server.stop()
