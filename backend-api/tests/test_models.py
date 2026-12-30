"""Phase 08 storage model validation and serialization tests."""

import copy
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from bson import BSON, ObjectId
from bson.codec_options import CodecOptions
from pydantic import ValidationError

from app.core.security import hash_password
from app.db.mongo import normalize_email
from app.db.seed import PLAN_DEFAULTS
from app.models import ActivationCode, AppRelease, EmailOTP, Owner, Plan, PlanOrder, TamperEvent, TaskLog, User

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)
HASH = hash_password("test-only-password")
DIGEST = "a" * 64


def user_data(**overrides):
    data = {"name": "Asha", "age": 25, "mobile": "+919876543210", "email": " ASHA@Example.com ",
            "password_hash": HASH, "created_at": NOW}
    data.update(overrides)
    return data


def test_user_normalization_secret_serialization_and_mongo_id():
    object_id = ObjectId()
    user = User.model_validate({"_id": object_id, **user_data()})
    assert user.email == "asha@example.com" and user.id == object_id
    assert HASH not in repr(user) and "password_hash" not in user.model_dump()
    session = str(uuid.uuid4())
    active = User(**user_data(active_session_id=session, session_version=1))
    assert "active_session_id" not in active.model_dump() and session not in repr(active)
    assert active.to_mongo()["active_session_id"] == session
    stored = user.to_mongo()
    assert stored["_id"] == object_id and stored["password_hash"] == HASH
    encoded = BSON.encode(stored)  # Python storage output is Mongo-compatible.
    restored = BSON(encoded).decode(codec_options=CodecOptions(tz_aware=True))
    assert User.model_validate(restored).created_at == NOW
    assert user.model_dump(mode="json", by_alias=True)["_id"] == str(object_id)
    assert "_id" not in User(**user_data()).to_mongo()


@pytest.mark.parametrize("updates", [
    {"email": "not-an-email"}, {"age": True}, {"age": 121},
    {"mobile": "not-a-mobile"}, {"password_hash": "plaintext"},
    {"session_version": -1}, {"active_session_id": str(uuid.uuid4()), "session_version": 0},
    {"active_session_id": str(uuid.uuid1()), "session_version": 1}, {"plan_id": "owner"},
    {"hardware_marker": "not-allowed"},
])
def test_user_rejects_invalid_data_and_extra_fields(updates):
    with pytest.raises(ValidationError):
        User(**user_data(**updates))


def test_model_and_lookup_share_email_canonicalization():
    email = " TEST@BÜCHER.de "
    assert User(**user_data(email=email)).email == normalize_email(email)
    with pytest.raises(ValueError):
        normalize_email("not-an-email")


def test_owner_record_is_private_in_repr_and_storage_preserves_hash():
    owner = Owner(email="OWNER@Example.com", alert_email="alert@example.com", password_hash=HASH,
                  is_owner=True, unlimited_quota=True, created_at=NOW)
    assert owner.email == "owner@example.com" and owner.id == "primary"
    assert HASH not in repr(owner) and "password_hash" not in owner.model_dump()
    assert owner.to_mongo()["password_hash"] == HASH and owner.to_mongo()["_id"] == "primary"
    with pytest.raises(ValidationError):
        Owner(_id="other", email="owner@example.com", alert_email="alert@example.com", password_hash=HASH,
              is_owner=True, unlimited_quota=True)
    for value in (False, 1):
        with pytest.raises(ValidationError):
            Owner(email="owner@example.com", alert_email="alert@example.com", password_hash=HASH,
                  is_owner=value, unlimited_quota=True)
    with pytest.raises(ValidationError):
        Owner(email="owner@example.com", alert_email="alert@example.com", password_hash=HASH)


def test_seeded_plans_validate_and_bson_roundtrip():
    for default in PLAN_DEFAULTS:
        plan = Plan.model_validate({**copy.deepcopy(default), "created_at": NOW, "_id": ObjectId()})
        doc = plan.to_mongo()
        assert BSON.encode(doc)
        assert doc["plan_id"] == default["plan_id"] and doc["monthly_quotas"] == default["monthly_quotas"]


def test_plan_rejects_unlimited_public_or_missing_paid_cap():
    starter = copy.deepcopy(PLAN_DEFAULTS[0])
    starter["monthly_quotas"]["tasks"] = None
    with pytest.raises(ValidationError):
        Plan.model_validate(starter)
    starter = copy.deepcopy(PLAN_DEFAULTS[0])
    starter["unlimited"] = True
    with pytest.raises(ValidationError):
        Plan.model_validate(starter)
    owner = copy.deepcopy(PLAN_DEFAULTS[-1])
    owner["is_public"] = True
    with pytest.raises(ValidationError):
        Plan.model_validate(owner)
    owner = copy.deepcopy(PLAN_DEFAULTS[-1])
    owner["is_owner_only"] = False
    with pytest.raises(ValidationError):
        Plan.model_validate(owner)


def test_to_mongo_revalidates_nested_changes():
    plan = Plan.model_validate(copy.deepcopy(PLAN_DEFAULTS[0]))
    plan.monthly_quotas.tasks = None
    with pytest.raises(ValidationError):
        plan.to_mongo()


def test_order_stores_utr_but_not_plaintext_code():
    order = PlanOrder(order_id="order-123", user_email="A@Example.com", buyer_name="Asha",
                      buyer_mobile="9876543210", plan_id="starter", amount_inr=20,
                      utr="UTR123456", purchased_at=NOW)
    assert order.user_email == "a@example.com" and order.to_mongo()["utr"] == "UTR123456"
    assert "UTR123456" not in repr(order) and BSON.encode(order.to_mongo())
    with pytest.raises(ValidationError):
        PlanOrder(**{**order.to_mongo(), "activation_code": "FRG-PLAINTEXT"})
    with pytest.raises(ValidationError):
        PlanOrder(**{**order.to_mongo(), "amount_inr": -1})


def test_otp_hash_expiry_attempts_and_protected_dump():
    otp = EmailOTP(email="A@Example.com", purpose="signup", otp_hash=DIGEST,
                   created_at=NOW, expires_at=NOW + timedelta(minutes=10))
    assert otp.email == "a@example.com" and "otp_hash" not in otp.model_dump()
    assert DIGEST not in repr(otp) and otp.to_mongo()["otp_hash"] == DIGEST
    assert BSON.encode(otp.to_mongo())
    for override in ({"attempts": 6}, {"expires_at": NOW}, {"otp_hash": "123456"}, {"otp": "123456"}):
        with pytest.raises(ValidationError):
            EmailOTP.model_validate({**otp.to_mongo(), **override})


def test_activation_code_status_and_never_plaintext():
    code = ActivationCode(code_hash=DIGEST, buyer_email="A@Example.com", order_id="o-1",
                          plan_id="starter", created_at=NOW)
    assert "code_hash" not in code.model_dump() and DIGEST not in repr(code)
    assert code.to_mongo()["code_hash"] == DIGEST and BSON.encode(code.to_mongo())
    with pytest.raises(ValidationError):
        ActivationCode.model_validate({**code.to_mongo(), "code": "FRG-PLAINTEXT"})
    with pytest.raises(ValidationError):
        ActivationCode.model_validate({**code.to_mongo(), "status": "REDEEMED"})
    redeemed = ActivationCode.model_validate({**code.to_mongo(), "status": "REDEEMED", "redeemed_at": NOW})
    assert redeemed.redeemed_at == NOW


def test_usage_record_sane_values_and_no_sensitive_content():
    log = TaskLog(user_email="A@Example.com", plan_id="starter", model="flash-lite", input_tokens=100,
                  output_tokens=20, thinking_tokens=5, estimated_cost_inr=0.02, latency_ms=120, created_at=NOW)
    assert BSON.encode(log.to_mongo()) and log.user_email == "a@example.com"
    for changes in ({"input_tokens": -1}, {"thinking_tokens": 21}, {"estimated_cost_inr": float("nan")},
                    {"estimated_cost_inr": True}, {"prompt": "private"}):
        with pytest.raises(ValidationError):
            TaskLog.model_validate({**log.to_mongo(), **changes})


def test_tamper_record_validates_ip_and_rejects_unknown_fields():
    event = TamperEvent(user_email="A@Example.com", ip="2001:db8::1", reason="invalid", app_version="1", created_at=NOW)
    assert BSON.encode(event.to_mongo()) and event.ip == "2001:db8::1"
    with pytest.raises(ValidationError):
        TamperEvent(reason="invalid", ip="bad-ip")
    with pytest.raises(ValidationError):
        TamperEvent(reason="invalid", raw_secret="not-allowed")


def test_release_draft_and_published_require_valid_github_metadata():
    draft = AppRelease(version_code=0, version_name="0.0.0", is_published=False, created_at=NOW)
    assert draft.github_release_apk_url is None and BSON.encode(draft.to_mongo())
    with pytest.raises(ValidationError):
        AppRelease(version_code=1, version_name="1", is_published=True)
    published = AppRelease(version_code=1, version_name="1", is_published=True,
                           github_release_apk_url="https://github.com/example/repo/releases/download/v1/firangi.apk",
                           expected_apk_sha256=DIGEST, expected_cert_sha256=DIGEST, created_at=NOW)
    assert published.is_published and BSON.encode(published.to_mongo())
    with pytest.raises(ValidationError):
        AppRelease.model_validate({**published.to_mongo(), "github_release_apk_url": "https://evil.example/app.apk"})
    with pytest.raises(ValidationError):
        AppRelease.model_validate({**published.to_mongo(), "min_required_version": 2})


def test_all_models_reject_extra_hardware_identifier_fields_and_naive_dates():
    models = (User, Owner, Plan, PlanOrder, EmailOTP, ActivationCode, TaskLog, TamperEvent, AppRelease)
    forbidden = ("im" + "ei", "device" + "_id", "android" + "_id")
    for model in models:
        assert model.model_config.get("extra") == "forbid"
        assert not any(term in name.lower() for name in model.model_fields for term in forbidden)
    records = (
        User(**user_data()),
        Owner(email="owner@example.com", alert_email="a@example.com", password_hash=HASH, is_owner=True, unlimited_quota=True),
        Plan.model_validate(copy.deepcopy(PLAN_DEFAULTS[0])),
        PlanOrder(order_id="o1", user_email="a@example.com", buyer_name="A", buyer_mobile="9876543210", plan_id="starter", amount_inr=20, utr="1234"),
        EmailOTP(email="a@example.com", purpose="signup", otp_hash=DIGEST, created_at=NOW, expires_at=NOW + timedelta(minutes=1)),
        ActivationCode(code_hash=DIGEST, buyer_email="a@example.com", order_id="o1", plan_id="starter"),
        TaskLog(user_email="a@example.com", plan_id="starter", model="flash-lite", input_tokens=1, output_tokens=1, estimated_cost_inr=0.0, latency_ms=1),
        TamperEvent(reason="invalid"), AppRelease(version_code=0, version_name="0.0.0"),
    )
    for record in records:
        for field in forbidden:
            with pytest.raises(ValidationError):
                type(record).model_validate({**record.to_mongo(), field: "not-allowed"})
    with pytest.raises(ValidationError):
        User(**user_data(created_at=datetime(2026, 1, 1)))
    # Non-UTC aware timestamps are normalized before storage.
    ist = timezone(timedelta(hours=5, minutes=30))
    user = User(**user_data(created_at=datetime(2026, 1, 1, tzinfo=ist)))
    assert user.created_at.utcoffset() == timedelta(0)
