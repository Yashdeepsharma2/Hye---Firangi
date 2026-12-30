"""Experimental, disconnected Gemini gateway. Not an authorization or quota boundary.

No production route calls this module. Invoke only after separately enforcing consent,
authorization, trustworthy integrity policy, atomic quota reservation and data policy.
"""
import asyncio
import json
import re
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Literal, Protocol

from google import genai
from google.genai import errors, types
from pydantic import SecretStr, ValidationError

from app.config import Settings
from app.models.agent import ChatRequest, StepRequest
from app.services.action_schema import ChatReply, StepReply
from app.services.prompt_builder import Prompt, build_chat, build_step


class GatewayUnavailable(RuntimeError):
    """Generic failure; never include provider, key, user input or output."""


@dataclass(frozen=True, repr=False)
class Lease:
    slot: int
    generation: int
    key: SecretStr = field(repr=False)


@dataclass(repr=False)
class _KeyState:
    key: SecretStr
    generation: int = 0
    busy: bool = False
    disabled: bool = False
    available_at: float = 0.0


class KeyPool:
    """Bounded process-local leases; no automatic replay or cross-worker coordination."""
    def __init__(self, keys: SecretStr, *, clock: Callable[[], float] = time.monotonic, cooldown: int = 60):
        raw = keys.get_secret_value()
        values = [key.strip() for key in raw.split(",")] if raw else []
        if (not 1 <= len(values) <= 5 or len(set(values)) != len(values)
                or any(not 1 <= len(key) <= 512 or any(ord(c) < 33 or ord(c) > 126 for c in key) for key in values)
                or type(cooldown) is not int or not 1 <= cooldown <= 3600):
            raise GatewayUnavailable("Gateway unavailable")
        self._states = [_KeyState(SecretStr(value)) for value in values]
        self._clock, self._cooldown = clock, cooldown
        self._cursor = 0
        self._lock = threading.Lock()

    def acquire(self) -> Lease:
        with self._lock:
            now = self._clock()
            for offset in range(len(self._states)):
                index = (self._cursor + offset) % len(self._states)
                state = self._states[index]
                if not state.disabled and not state.busy and state.available_at <= now:
                    state.busy = True
                    state.generation += 1
                    self._cursor = (index + 1) % len(self._states)
                    return Lease(index, state.generation, state.key)
        raise GatewayUnavailable("Gateway unavailable")

    def release(self, lease: Lease, outcome: Literal["ok", "quota", "auth", "error"]) -> None:
        with self._lock:
            if not 0 <= lease.slot < len(self._states):
                return
            state = self._states[lease.slot]
            if not state.busy or lease.generation != state.generation:
                return
            if outcome == "quota":
                state.available_at = self._clock() + self._cooldown
            elif outcome == "auth":
                state.disabled = True
            state.busy = False


@dataclass(frozen=True)
class Routing:
    chat_model: str
    step_model: str
    timeout_seconds: float = 20.0
    max_output_tokens: int = 512

    def __post_init__(self) -> None:
        if (not all(isinstance(name, str) and re.fullmatch(r"[a-z0-9][a-z0-9._-]{1,127}", name)
                    for name in (self.chat_model, self.step_model))
                or isinstance(self.timeout_seconds, bool) or not isinstance(self.timeout_seconds, (int, float))
                or not 1 <= self.timeout_seconds <= 30
                or type(self.max_output_tokens) is not int or not 64 <= self.max_output_tokens <= 1024):
            raise ValueError("Invalid gateway routing")


class Transport(Protocol):
    async def generate(self, *, key: SecretStr, model: str, prompt: Prompt, routing: Routing) -> str: ...


class ProviderRejected(RuntimeError):
    def __init__(self, status: int):
        self.status = status
        super().__init__("Provider request failed")


class GoogleTransport:
    """SDK transport, no tools, streaming, implicit key fallback or automatic retries."""
    async def generate(self, *, key: SecretStr, model: str, prompt: Prompt, routing: Routing) -> str:
        client = None
        try:
            client = genai.Client(enterprise=False, api_key=key.get_secret_value(), http_options=types.HttpOptions(
                api_version="v1", timeout=int(routing.timeout_seconds * 1000),
                retry_options=types.HttpRetryOptions(attempts=1)))
            config = types.GenerateContentConfig(system_instruction=prompt.system, temperature=0.2,
                candidate_count=1, max_output_tokens=routing.max_output_tokens, response_mime_type="application/json",
                automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
                automatic_continuation=False, store=False)
            result = await client.aio.models.generate_content(model=model, contents=prompt.user_payload, config=config)
            candidates = result.candidates or []
            if len(candidates) != 1 or candidates[0].finish_reason != types.FinishReason.STOP:
                raise GatewayUnavailable("Gateway unavailable")
            content = candidates[0].content
            parts = content.parts if content is not None else None
            if (content is None or content.role != "model" or parts is None or len(parts) != 1
                    or not isinstance(parts[0].text, str)
                    or set(parts[0].model_dump(exclude_none=True)) != {"text"}):
                raise GatewayUnavailable("Gateway unavailable")
            return parts[0].text
        except errors.APIError as exc:
            # Never include the provider's response, message, headers or raw exception.
            raise ProviderRejected(exc.code if type(exc.code) is int else 0) from None
        finally:
            if client is not None:
                try:
                    await client.aio.aclose()
                except Exception:
                    pass
                try:
                    client.close()
                except Exception:
                    pass


def _unique_object(pairs: list[tuple[str, object]]) -> dict:
    result: dict = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def parse_reply(raw: str, mode: Literal["chat", "step"]) -> ChatReply | StepReply:
    try:
        if not isinstance(raw, str) or len(raw) > 16000 or len(raw.encode("utf-8")) > 32000:
            raise ValueError("Invalid response")
        value = json.loads(raw, object_pairs_hook=_unique_object,
                           parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Invalid number")))
        if mode == "chat":
            return ChatReply.model_validate(value, strict=True)
        if mode == "step":
            return StepReply.model_validate(value, strict=True)
        raise ValueError("Invalid mode")
    except (ValueError, TypeError, RecursionError, UnicodeError, ValidationError):
        raise GatewayUnavailable("Gateway unavailable") from None


class GeminiGateway:
    """Explicitly constructed server-only gateway; never wired into currently disabled routes."""
    def __init__(self, pool: KeyPool, routing: Routing, transport: Transport | None = None):
        self._pool, self._routing = pool, routing
        self._transport = transport if transport is not None else GoogleTransport()

    @classmethod
    def from_settings(cls, settings: Settings) -> "GeminiGateway":
        return cls(KeyPool(settings.gemini_api_keys), Routing(settings.gemini_chat_model, settings.gemini_step_model))

    async def chat(self, data: ChatRequest) -> ChatReply:
        # Revalidate the dumped object to catch mutation or model_construct bypasses.
        try:
            if type(data) is not ChatRequest:
                raise ValueError("Invalid request")
            valid = ChatRequest.model_validate(data.model_dump(), strict=True)
        except (ValueError, TypeError, ValidationError):
            raise GatewayUnavailable("Gateway unavailable") from None
        result = await self._generate(build_chat(valid), self._routing.chat_model)
        assert isinstance(result, ChatReply)
        return result

    async def step(self, data: StepRequest) -> StepReply:
        try:
            if type(data) is not StepRequest:
                raise ValueError("Invalid request")
            valid = StepRequest.model_validate(data.model_dump(), strict=True)
        except (ValueError, TypeError, ValidationError):
            raise GatewayUnavailable("Gateway unavailable") from None
        result = await self._generate(build_step(valid), self._routing.step_model)
        assert isinstance(result, StepReply)
        return result

    async def _generate(self, prompt: Prompt, model: str) -> ChatReply | StepReply:
        lease = self._pool.acquire()
        outcome: Literal["ok", "quota", "auth", "error"] = "error"
        try:
            raw = await asyncio.wait_for(self._transport.generate(key=lease.key, model=model, prompt=prompt,
                                                                 routing=self._routing), timeout=self._routing.timeout_seconds)
            result = parse_reply(raw, prompt.mode)
            outcome = "ok"
            return result
        except ProviderRejected as exc:
            if exc.status == 429:
                outcome = "quota"
            elif exc.status in (401, 403):
                outcome = "auth"
            raise GatewayUnavailable("Gateway unavailable") from None
        except Exception:
            # Includes transport, parsing, timeout and malformed model responses; no retry.
            raise GatewayUnavailable("Gateway unavailable") from None
        finally:
            self._pool.release(lease, outcome)
