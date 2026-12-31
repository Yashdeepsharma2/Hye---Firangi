"""Actual Motor command over a scripted server, not a MongoDB replica."""
import asyncio
from datetime import datetime, timezone

import pytest
from mockupdb import MockupDB
from motor.motor_asyncio import AsyncIOMotorClient

from app.core.rate_limiter import MongoWindowStore, RateLimitUnavailable, Rule


@pytest.mark.parametrize('with_error', [False, True])
def test_limiter_writes_majority_and_write_concern_error_fails_closed(with_error):
    server = MockupDB(auto_ismaster={'ok': 1, 'ismaster': True, 'isWritablePrimary': True,
                                     'minWireVersion': 0, 'maxWireVersion': 17})
    server.run()
    async def scenario():
        client = AsyncIOMotorClient(server.uri, directConnection=True, retryWrites=False, tz_aware=True,
                                    serverSelectionTimeoutMS=1500, connectTimeoutMS=1500)
        task = asyncio.create_task(MongoWindowStore(client.test).hit('synthetic-bucket', Rule(2, 60)))
        try:
            req = await asyncio.to_thread(server.receives, timeout=5)
            assert req.command_name == 'findAndModify'
            assert req.doc['findAndModify'] == 'rate_limit_windows'
            assert req.doc['writeConcern']['w'] == 'majority'
            assert req.doc['query'] == {'_id': 'synthetic-bucket'}
            assert req.doc['upsert'] is True and isinstance(req.doc['update'], list)
            now = datetime.now(timezone.utc)
            reply = {'ok': 1, 'lastErrorObject': {'n': 1}, 'value': {
                'last_allowed': True, 'events': [now], 'observed_at': now}}
            if with_error:
                reply['writeConcernError'] = {'code': 64, 'errmsg': 'synthetic private failure'}
            req.reply(reply)
            if with_error:
                with pytest.raises(RateLimitUnavailable) as exc:
                    await asyncio.wait_for(task, 3)
                assert 'synthetic private failure' not in str(exc.value)
            else:
                assert (await asyncio.wait_for(task, 3)).allowed
        finally:
            if not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
            client.close()
    try:
        asyncio.run(scenario())
    finally:
        server.stop()
