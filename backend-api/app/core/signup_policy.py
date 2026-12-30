"""MongoDB predicates for an eligible, unverified signup account.

These conditions complement equality filters: MongoDB scalar equality can also
match array elements. They do not replace transactions or real database tests.
"""


def unverified_signup_live() -> list[dict]:
    """Fresh lists so callers may safely extend a query without shared mutation."""
    return [
        {"$eq": [{"$type": "$email"}, "string"]},
        {"$eq": [{"$type": "$email_verified"}, "bool"]},
        {"$eq": [{"$type": "$is_banned"}, "bool"]},
        {"$in": [{"$type": "$active_session_id"}, ["missing", "null"]]},
        {"$in": [{"$type": "$session_version"}, ["int", "long"]]},
        # Generation is absent on some legacy records; explicit null is not an integer.
        {"$in": [{"$type": "$signup_otp_generation"}, ["missing", "int", "long"]]},
        {"$eq": [{"$type": "$unverified_expires_at"}, "date"]},
        {"$gt": ["$unverified_expires_at", "$$NOW"]},
    ]


def signup_resend_cooldown_types() -> list[dict]:
    return [
        {"$eq": [{"$type": "$created_at"}, "date"]},
        {"$in": [{"$type": "$signup_otp_sent_at"}, ["missing", "null", "date"]]},
    ]
