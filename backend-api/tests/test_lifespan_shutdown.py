"""Shutdown cleanup fault tests; no live Mongo, SMTP or process-kill guarantees."""
import asyncio

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import _close_services, create_app


def run(coro):
    return asyncio.run(coro)


class Closer:
    def __init__(self, name, calls, error=None):
        self.name, self.calls, self.error = name, calls, error
    async def close(self):
        self.calls.append(self.name)
        if self.error is not None:
            raise self.error


def test_all_closers_attempted_in_order_after_failure_without_exposing_error():
    async def scenario():
        calls = []
        first = Closer("first", calls, RuntimeError("private-db-and-token"))
        second = Closer("second", calls, ValueError("private-mail"))
        third = Closer("third", calls)
        with pytest.raises(RuntimeError) as error:
            await _close_services(first, None, second, third)
        assert calls == ["first", "second", "third"]
        assert str(error.value) == "Application cleanup failed"
        assert "private" not in str(error.value)
    run(scenario())


def test_shutdown_cancellation_propagates_after_other_close_attempts():
    async def scenario():
        calls = []; started = asyncio.Event()
        class Blocker:
            async def close(self):
                calls.append("first")
                started.set()
                await asyncio.Event().wait()
        task = asyncio.create_task(_close_services(Blocker(), Closer("second", calls), Closer("third", calls)))
        await asyncio.wait_for(started.wait(), timeout=1)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await asyncio.wait_for(task, timeout=1)
        assert calls == ["first", "second", "third"]
    run(scenario())


def test_partial_startup_shutdown_continues_and_closes_mongo(monkeypatch):
    calls = []
    class Mongo:
        def __init__(self, uri): self.db = object()
        async def connect(self): calls.append("mongo-connect")
        def close(self): calls.append("mongo-close"); self.db = None
    class Cleanup:
        def __init__(self, db): pass
        def start(self): calls.append("cleanup-start")
        async def close(self):
            calls.append("cleanup-close")
            raise RuntimeError("private cleanup failure")
    class Queue:
        def start(self): calls.append("mail-start")
        async def close(self): calls.append("mail-close")
    monkeypatch.setattr("app.main.MongoDatabase", Mongo)
    monkeypatch.setattr("app.main.SessionCleanup", Cleanup)
    monkeypatch.setattr("app.main.queue_from_settings", lambda settings, **kwargs: Queue())
    app = create_app(Settings(_env_file=None, app_signing_secret="", brevo_smtp_user="", brevo_smtp_pass="", brevo_sender_email=""))
    with pytest.raises(RuntimeError, match="Application cleanup failed") as error:
        with TestClient(app) as client:
            assert client.get("/").status_code == 200
    assert "private" not in str(error.value)
    assert calls == ["mongo-connect", "cleanup-start", "mail-start", "cleanup-close", "mail-close", "mongo-close"]
    assert app.state.mongo is None and app.state.mail_queue is None and app.state.session_cleanup is None


def test_startup_failure_closes_previously_started_services_and_mongo(monkeypatch):
    calls = []
    class Mongo:
        def __init__(self, uri): self.db = object()
        async def connect(self): calls.append("mongo-connect")
        def close(self): calls.append("mongo-close"); self.db = None
    class Cleanup:
        def __init__(self, db): pass
        def start(self): calls.append("cleanup-start")
        async def close(self): calls.append("cleanup-close")
    def queue_failure(settings, **kwargs):
        raise RuntimeError("queue initialization failed")
    monkeypatch.setattr("app.main.MongoDatabase", Mongo)
    monkeypatch.setattr("app.main.SessionCleanup", Cleanup)
    monkeypatch.setattr("app.main.queue_from_settings", queue_failure)
    app = create_app(Settings(_env_file=None, app_signing_secret="", brevo_smtp_user="", brevo_smtp_pass="", brevo_sender_email=""))
    with pytest.raises(RuntimeError, match="queue initialization failed"):
        with TestClient(app):
            pytest.fail("startup should not succeed")
    assert calls == ["mongo-connect", "cleanup-start", "cleanup-close", "mongo-close"]
    assert app.state.mongo is None and app.state.session_cleanup is None


def test_close_success_and_empty_services_are_noops():
    async def scenario():
        calls = []
        await _close_services(None, Closer("one", calls), None, Closer("two", calls))
        await _close_services()
        assert calls == ["one", "two"]
    run(scenario())
