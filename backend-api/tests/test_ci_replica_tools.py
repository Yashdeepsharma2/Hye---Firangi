"""Offline checks of CI replica bootstrap; these never contact MongoDB."""
import importlib.util
from pathlib import Path

import pytest
from pymongo.errors import AutoReconnect

path = Path(__file__).resolve().parents[1] / "tools" / "initialize_ci_replica.py"
spec = importlib.util.spec_from_file_location("ci_replica", path)
ci_replica = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ci_replica)


class FakeClient:
    def __init__(self, *, responses=None, initiate_error=None):
        self.admin = self
        self.calls = []
        self.responses = list(responses or [])
        self.initiate_error = initiate_error
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.closed = True

    def command(self, query):
        self.calls.append(query)
        if isinstance(query, dict):
            if self.initiate_error:
                raise self.initiate_error
            return {"ok": 1}
        result = self.responses.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


def test_initializes_once_and_verifies_primary_with_replica_uri(monkeypatch):
    direct = FakeClient(responses=[AutoReconnect("private"), {"ok": 1},
                                   {"setName": "rs0", "isWritablePrimary": False},
                                   {"setName": "rs0", "isWritablePrimary": True}])
    replica = FakeClient(responses=[{"setName": "rs0", "isWritablePrimary": True}])
    clients = [direct, replica]
    calls = []
    def factory(uri, **kwargs):
        calls.append((uri, kwargs))
        return clients.pop(0)
    monkeypatch.setattr(ci_replica, "MongoClient", factory)
    monkeypatch.setattr(ci_replica.time, "sleep", lambda _: None)
    ci_replica.main()
    assert [uri for uri, _ in calls] == [ci_replica.URI, ci_replica.REPLICA_URI]
    assert direct.calls.count({"replSetInitiate": {"_id": "rs0", "members": [
        {"_id": 0, "host": "127.0.0.1:27017"}]}}) == 1
    assert direct.closed and replica.closed


def test_initiation_failure_is_not_retried(monkeypatch):
    direct = FakeClient(responses=[{"ok": 1}], initiate_error=AutoReconnect("uncertain"))
    monkeypatch.setattr(ci_replica, "MongoClient", lambda *args, **kwargs: direct)
    with pytest.raises(AutoReconnect):
        ci_replica.main()
    assert sum(isinstance(call, dict) for call in direct.calls) == 1
    assert direct.closed


@pytest.mark.parametrize("waiter", [ci_replica.wait_for_ping, ci_replica.wait_for_primary])
def test_bootstrap_timeout_is_bounded_and_sanitized(monkeypatch, waiter):
    client = FakeClient(responses=[AutoReconnect("private-uri")])
    clock = iter([0, 0, 61])
    monkeypatch.setattr(ci_replica.time, "monotonic", lambda: next(clock))
    monkeypatch.setattr(ci_replica.time, "sleep", lambda _: None)
    with pytest.raises(RuntimeError) as error:
        waiter(client)
    assert "private-uri" not in str(error.value)
    assert len(client.calls) == 1
