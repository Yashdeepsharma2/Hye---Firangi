"""Session idle limits; database server time controls all transitions."""

USER_IDLE_MS = 30 * 60 * 1000
OWNER_IDLE_MS = 10 * 60 * 1000


def idle_live(idle_ms: int) -> list[dict]:
    return [
        {"$eq": [{"$type": "$session_last_activity_at"}, "date"]},
        {"$gt": ["$session_last_activity_at", {"$subtract": ["$$NOW", idle_ms]}]},
    ]
