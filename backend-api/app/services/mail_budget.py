"""Shared budget for this installation's SMTP attempts, not a provider quota API."""
from typing import Any

from app.core.rate_limiter import MongoWindowStore, Rule


class MailSendBudget:
    """Two Mongo majority-write windows; consumption is conservative and non-transactional.

    Every application worker using these credentials MUST share this database.
    External senders, other databases and provider-side traffic are not controlled.
    """
    def __init__(self, db: Any, *, per_hour: int, per_day: int):
        if type(per_hour) is not int or type(per_day) is not int or per_hour > per_day:
            raise ValueError("Invalid mail budget")
        self._hour = Rule(per_hour, 3600)
        self._day = Rule(per_day, 86400)
        self._store = MongoWindowStore(db)

    async def acquire(self) -> bool:
        # Never undo an hourly reservation if the daily window denies or fails;
        # on unknown writes no SMTP attempt may occur.
        hourly = await self._store.hit("firangi:mail:attempts:hour:v1", self._hour)
        if not hourly.allowed:
            return False
        return (await self._store.hit("firangi:mail:attempts:day:v1", self._day)).allowed
