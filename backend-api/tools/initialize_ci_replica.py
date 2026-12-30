"""Initialize only the disposable, loopback-bound MongoDB container used by CI.

Never point this script at an existing or production database. It deliberately
accepts no URI or credentials and must be run only on an isolated CI runner.
"""
import time

from pymongo import MongoClient
from pymongo.errors import PyMongoError

URI = "mongodb://127.0.0.1:27017/?directConnection=true"
REPLICA_URI = "mongodb://127.0.0.1:27017/?replicaSet=rs0"


def wait_for_ping(client, *, timeout=60):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if client.admin.command("ping").get("ok") == 1:
                return
        except PyMongoError:
            pass
        time.sleep(0.5)
    raise RuntimeError("Disposable MongoDB did not become reachable")


def wait_for_primary(client, *, timeout=60):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            status = client.admin.command("hello")
            if status.get("setName") == "rs0" and status.get("isWritablePrimary") is True:
                return
        except PyMongoError:
            pass
        time.sleep(0.5)
    raise RuntimeError("Disposable replica set did not elect a primary")


def main():
    with MongoClient(URI, serverSelectionTimeoutMS=1000, connectTimeoutMS=1000,
                     socketTimeoutMS=3000) as client:
        wait_for_ping(client)
        # Run exactly once: an uncertain result or existing set fails the job.
        client.admin.command({"replSetInitiate": {"_id": "rs0", "members": [
            {"_id": 0, "host": "127.0.0.1:27017"},
        ]}})
        wait_for_primary(client)
    with MongoClient(REPLICA_URI, serverSelectionTimeoutMS=3000, connectTimeoutMS=1000,
                     socketTimeoutMS=3000) as client:
        wait_for_primary(client, timeout=10)
    print("Disposable CI replica set is ready")


if __name__ == "__main__":
    main()
