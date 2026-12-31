"""Timeout contract of pinned Motor/PyMongo, using a scripted wire server.

Not a profile implementation, actual MongoDB timing guarantee or failover test.
"""
import asyncio
import inspect

import pytest
from mockupdb import MockupDB
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorCollection
from pymongo.errors import ExecutionTimeout
from pymongo.write_concern import WriteConcern


def test_pinned_update_one_does_not_accept_server_maxtimems():
    assert 'maxTimeMS' not in inspect.signature(AsyncIOMotorCollection.update_one).parameters
    async def scenario():
        client = AsyncIOMotorClient('mongodb://127.0.0.1:1', serverSelectionTimeoutMS=200)
        try:
            with pytest.raises(TypeError):
                await client.test.users.update_one({'_id': 'synthetic'}, {'$set': {'name': 'x'}}, maxTimeMS=10)
        finally:
            client.close()
    asyncio.run(scenario())


@pytest.mark.parametrize('mode', ['server_timeout', 'server_replies_after_deadline'])
def test_find_and_modify_maxtimems_is_sent_but_is_not_client_deadline(mode):
    server = MockupDB(auto_ismaster={'ok': 1, 'ismaster': True, 'isWritablePrimary': True,
                                    'minWireVersion': 0, 'maxWireVersion': 17})
    server.run()
    async def scenario():
        client = AsyncIOMotorClient(server.uri, directConnection=True, retryWrites=False,
                                    serverSelectionTimeoutMS=1500, connectTimeoutMS=1500)
        collection = client.test.users.with_options(write_concern=WriteConcern('majority'))
        task = asyncio.ensure_future(collection.find_one_and_update(
            {'_id': 'synthetic'}, {'$set': {'name': 'new'}}, maxTimeMS=20))
        try:
            request = await asyncio.to_thread(server.receives, timeout=5)
            assert request.command_name == 'findAndModify'
            assert request.doc['maxTimeMS'] == 20
            assert request.doc['writeConcern']['w'] == 'majority'
            if mode == 'server_timeout':
                request.reply({'ok': 0, 'code': 50, 'errmsg': 'synthetic time limit'})
                with pytest.raises(ExecutionTimeout):
                    await asyncio.wait_for(task, 3)
            else:
                # A scripted server ignores maxTimeMS. The driver does not
                # itself turn that option into an end-to-end 20ms deadline.
                await asyncio.sleep(0.15)
                assert not task.done()
                request.reply({'ok': 1, 'lastErrorObject': {'n': 1}, 'value': {'_id': 'synthetic'}})
                assert await asyncio.wait_for(task, 3) == {'_id': 'synthetic'}
        finally:
            if not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
            client.close()
    try:
        asyncio.run(scenario())
    finally:
        server.stop()
