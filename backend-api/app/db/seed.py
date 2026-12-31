"""Explicit, idempotent bootstrap of owner, app settings, draft release and plans.

Run as `python -m app.db.seed` from backend-api. This module is never run
implicitly at API startup. It must be run with trusted administrative access.
"""

import asyncio
import copy
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlsplit

from pydantic import SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.config import ENV_FILE
from app.core.security import hash_password
from app.db.mongo import MongoDatabase, MongoStartupError, normalize_email


class SeedError(ValueError):
    """Safe, actionable bootstrap error without configuration values."""


class SeedSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, env_file_encoding="utf-8",
                                      extra="ignore", case_sensitive=False, hide_input_in_errors=True)
    mongo_uri: SecretStr = SecretStr("mongodb://127.0.0.1:27017/firangi")
    # Independent explicit confirmation of the URI database, required by CLI.
    seed_target_database: str = ""
    owner_email: str = ""
    owner_initial_password: SecretStr = SecretStr("")
    owner_alert_email: str = ""
    owner_email_2fa_enabled: bool = False
    default_gemini_model: str = "gemini-3.5-flash-lite"
    upi_id: str = ""
    upi_qr_image_url: str = ""


@dataclass(frozen=True)
class SeedResult:
    owner_created: bool
    settings_created: bool
    release_created: bool
    plans_created: int


# Planning defaults, not enforced quotas or a guarantee of profitability.
# Flash-Lite output caps include model thinking tokens. Pro caps are zero.
PLAN_DEFAULTS: tuple[dict[str, Any], ...] = (
    {"plan_id": "starter", "display_name": "Firangi Starter", "price_inr": 20,
     "billing_interval": "month", "is_active": False, "is_public": True, "is_owner_only": False,
     "unlimited": False, "monthly_quotas": {"tasks": 50, "flash_lite_input_tokens": 100_000,
         "flash_lite_output_tokens": 10_000, "pro_input_tokens": 0, "pro_output_tokens": 0,
         "camera_requests": 5, "pdf_requests": 3}, "max_steps_per_task": 8},
    {"plan_id": "pro", "display_name": "Firangi Pro", "price_inr": 40,
     "billing_interval": "month", "is_active": False, "is_public": True, "is_owner_only": False,
     "unlimited": False, "monthly_quotas": {"tasks": 100, "flash_lite_input_tokens": 200_000,
         "flash_lite_output_tokens": 20_000, "pro_input_tokens": 0, "pro_output_tokens": 0,
         "camera_requests": 10, "pdf_requests": 6}, "max_steps_per_task": 12},
    {"plan_id": "ultra", "display_name": "Firangi Ultra", "price_inr": 60,
     "billing_interval": "month", "is_active": False, "is_public": True, "is_owner_only": False,
     "unlimited": False, "monthly_quotas": {"tasks": 150, "flash_lite_input_tokens": 300_000,
         "flash_lite_output_tokens": 30_000, "pro_input_tokens": 0, "pro_output_tokens": 0,
         "camera_requests": 15, "pdf_requests": 9}, "max_steps_per_task": 16},
    {"plan_id": "owner", "display_name": "Firangi Owner", "price_inr": 0,
     "billing_interval": "month", "is_active": False, "is_public": False, "is_owner_only": True,
     "unlimited": True, "monthly_quotas": {"tasks": None, "flash_lite_input_tokens": None,
         "flash_lite_output_tokens": None, "pro_input_tokens": None, "pro_output_tokens": None,
         "camera_requests": None, "pdf_requests": None}, "max_steps_per_task": None},
)


def _validated_email(value: str, label: str) -> str:
    try:
        # No DNS or email delivery checks at bootstrap.
        return normalize_email(value)
    except ValueError:
        raise SeedError(f"{label} must be a valid email address") from None


def _validate_settings(config: SeedSettings) -> tuple[str, str, str, str, str]:
    owner_email = _validated_email(config.owner_email, "OWNER_EMAIL")
    alert_email = _validated_email(config.owner_alert_email or owner_email, "OWNER_ALERT_EMAIL")
    model = config.default_gemini_model.strip()
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{1,127}", model):
        raise SeedError("DEFAULT_GEMINI_MODEL must be a valid model identifier")
    upi_id = config.upi_id.strip()
    if upi_id and (len(upi_id) > 256 or re.fullmatch(r"[^\s@]+@[^\s@]+", upi_id) is None):
        raise SeedError("UPI_ID must be empty or a valid UPI address")
    qr_url = config.upi_qr_image_url.strip()
    if qr_url:
        try:
            parsed = urlsplit(qr_url)
            _ = parsed.port  # Raise on malformed or out-of-range ports.
            if (len(qr_url) > 2048 or parsed.scheme != "https" or not parsed.hostname
                    or parsed.username is not None or parsed.password is not None
                    or any(char.isspace() for char in qr_url)):
                raise ValueError
        except ValueError:
            raise SeedError("UPI_QR_IMAGE_URL must be empty or an HTTPS URL without credentials") from None
    return owner_email, alert_email, model, upi_id, qr_url


async def _insert_once(collection: Any, key: dict[str, Any], document: dict[str, Any]) -> bool:
    """Atomic insert-only upsert. Existing records and their fields are untouched."""
    try:
        result = await collection.update_one(key, {"$setOnInsert": document}, upsert=True)
        return result.upserted_id is not None
    except DuplicateKeyError:
        # Concurrent upsert for the same key is safe; other unique-index
        # conflicts must be resolved explicitly, not silently ignored.
        if await collection.find_one(key) is None:
            raise SeedError("Seed conflicts with an existing unique record; inspect the database") from None
        return False


async def seed_plans(db: Any) -> int:
    """Insert missing plans only; preserve all existing prices and quotas."""
    plans = db["plans"]
    created = 0
    owner_template = next(plan for plan in PLAN_DEFAULTS if plan["plan_id"] == "owner")
    owner_plan = copy.deepcopy(owner_template)
    owner_plan["created_at"] = datetime.now(timezone.utc)
    created += int(await _insert_once(plans, {"plan_id": "owner"}, owner_plan))
    existing_owner = await plans.find_one({"plan_id": "owner"})
    if (existing_owner is None or existing_owner.get("is_owner_only") is not True
            or existing_owner.get("is_public") is not False):
        raise SeedError("Existing owner plan is not restricted; inspect it before seeding")
    for template in PLAN_DEFAULTS:
        if template["plan_id"] == "owner":
            continue
        plan = copy.deepcopy(template)
        plan["created_at"] = datetime.now(timezone.utc)
        created += int(await _insert_once(plans, {"plan_id": plan["plan_id"]}, plan))
    return created


async def seed_database(db: Any, config: SeedSettings) -> SeedResult:
    """Seed singleton records without changing existing values.

    Create indexes before calling this function. The individual upserts are not
    a transaction; if a later operation fails, rerunning safely completes them.
    """
    email, alert_email, model, upi_id, qr_url = _validate_settings(config)
    # Avoid silently creating another owner beside a legacy/non-singleton record.
    if await db["owner_config"].find_one({"_id": {"$ne": "primary"}}) is not None:
        raise SeedError("Unexpected owner record exists; inspect the database before seeding")
    owner = await db["owner_config"].find_one({"_id": "primary"})
    owner_created = False
    if owner is None:
        password = config.owner_initial_password.get_secret_value()
        if len(password.strip()) < 12 or len(password.encode("utf-8")) > 1024:
            raise SeedError("OWNER_INITIAL_PASSWORD must be at least 12 characters and at most 1024 bytes on first seed")
        password_hash = await asyncio.to_thread(hash_password, password)
        now = datetime.now(timezone.utc)
        owner_created = await _insert_once(db["owner_config"], {"_id": "primary"}, {
            "email": email, "password_hash": password_hash, "alert_email": alert_email,
            "is_owner": True, "unlimited_quota": True, "email_2fa_enabled": config.owner_email_2fa_enabled, "created_at": now,
        })
        owner = await db["owner_config"].find_one({"_id": "primary"})
    if (owner is None or owner.get("email") != email or owner.get("is_owner") is not True
            or not isinstance(owner.get("password_hash"), str)
            or not owner["password_hash"].startswith("$argon2id$")):
        raise SeedError("An owner already exists with a different identity or invalid configuration; no changes made to it")

    now = datetime.now(timezone.utc)
    settings_created = await _insert_once(db["app_settings"], {"_id": "global"}, {
        "app_display_name": "Firangi", "wake_phrase": "Hey Firangi",
        "active_gemini_model": model, "upi_id": upi_id, "upi_qr_image_url": qr_url,
        "maintenance": False, "strict_single_session": True, "created_at": now,
    })
    release_created = await _insert_once(db["app_releases"], {"version_code": 0}, {
        "version_name": "0.0.0", "min_required_version": 0, "is_published": False,
        "github_release_apk_url": None, "expected_apk_sha256": None,
        "expected_cert_sha256": None, "release_notes": "Draft only; no official APK published.",
        "created_at": now,
    })
    plans_created = await seed_plans(db)
    return SeedResult(owner_created, settings_created, release_created, plans_created)


def _validate_seed_target(config: SeedSettings) -> None:
    """Require an explicit, matching target database before creating indexes.

    A confirmation is not proof of operator identity or correct deployment; it
    only prevents accidental fallback to the default MongoDB database. Limit
    bootstrap names to an unambiguous ASCII subset and reject internal DBs.
    """
    if "mongo_uri" not in config.model_fields_set:
        raise SeedError("Explicit MONGO_URI and SEED_TARGET_DATABASE are required")
    uri = config.mongo_uri.get_secret_value()
    try:
        parsed = urlsplit(uri)
        if (uri != uri.strip() or parsed.scheme not in ("mongodb", "mongodb+srv")
                or not parsed.netloc or parsed.fragment or parsed.username == "" or parsed.password == ""):
            raise ValueError
        # Do not decode, normalize or guess a database name. Reject ambiguous
        # percent escapes and multiple path segments rather than choosing one.
        if not re.fullmatch(r"/[A-Za-z][A-Za-z0-9_-]{0,47}", parsed.path):
            raise ValueError
        database = parsed.path[1:]
        if database.lower() in {"admin", "config", "local"}:
            raise ValueError
        if database != config.seed_target_database:
            raise ValueError
    except ValueError:
        raise SeedError("MONGO_URI must name the explicitly confirmed SEED_TARGET_DATABASE") from None


async def _run(config: SeedSettings) -> SeedResult:
    # Check configuration before connecting; the initial password is only
    # required when there is no existing owner.
    _validate_settings(config)
    _validate_seed_target(config)
    mongo = MongoDatabase(config.mongo_uri.get_secret_value())
    try:
        await mongo.connect()  # Also creates indexes before any bootstrap write.
        return await seed_database(mongo.db, config)
    finally:
        mongo.close()


def main() -> int:
    try:
        result = asyncio.run(_run(SeedSettings()))
    except SeedError as exc:
        print(f"Seed failed: {exc}", file=sys.stderr)
        return 1
    except (ValidationError, MongoStartupError, PyMongoError, ValueError):
        # Never print database URIs, passwords, document values or driver errors.
        print("Seed failed: check seed configuration, database access and indexes.", file=sys.stderr)
        return 1
    print(f"Seed finished: owner_created={result.owner_created}, "
          f"settings_created={result.settings_created}, release_created={result.release_created}, "
          f"plans_created={result.plans_created}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
