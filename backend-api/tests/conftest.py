"""Common synthetic fixtures; do not represent a real MongoDB deployment."""
from types import SimpleNamespace

import pytest


@pytest.fixture
def healthy_maintenance_mongo():
    class Collection:
        def with_options(self, **options):
            return self

        async def find_one(self, *args, **kwargs):
            return {"maintenance": False}

    class Database:
        def __getitem__(self, name):
            assert name == "app_settings"
            return Collection()

    return SimpleNamespace(db=Database())
