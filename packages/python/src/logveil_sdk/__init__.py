"""Native, synchronous LogVeil API. Use one Redactor per trusted policy."""

from __future__ import annotations

import json
import logging
from collections.abc import Iterable, Iterator, Mapping
from contextlib import suppress
from contextvars import ContextVar
from dataclasses import dataclass
from itertools import islice
from typing import BinaryIO, Literal, TypeAlias, TypedDict, cast

from ._native import Engine

Json: TypeAlias = None | bool | int | float | str | list["Json"] | dict[str, "Json"]
Event: TypeAlias = dict[str, Json] | list[Json]
Profile: TypeAlias = Literal["standard", "strict", "custom"]


class Action(TypedDict, total=False):
    type: Literal["redact", "remove", "mask", "replace", "email"]
    value: str
    keep_start: int
    keep_end: int


class Rule(TypedDict, total=False):
    field: str
    path: str
    action: Action


class RedactionError(ValueError):
    """Safe error with no source payload."""


class ConfigurationError(RedactionError):
    """Configuration was rejected before the first event."""


@dataclass(frozen=True, slots=True)
class Stats:
    records: int
    input_bytes: int
    output_bytes: int
    matched: int
    changed: int
    removed: int

    def __add__(self, other: Stats) -> Stats:
        return Stats(
            self.records + other.records,
            self.input_bytes + other.input_bytes,
            self.output_bytes + other.output_bytes,
            self.matched + other.matched,
            self.changed + other.changed,
            self.removed + other.removed,
        )


def _encode(event: object) -> str:
    return json.dumps(event, allow_nan=False, ensure_ascii=False, separators=(",", ":"))


def _raw(value: str | bytes) -> bytes:
    if isinstance(value, str):
        return value.encode("utf-8")
    if not isinstance(value, bytes):
        raise TypeError("Expected UTF-8 bytes")
    return value


# Caller code can raise arbitrary exceptions when iterated or serialized.
# Never log them. Raise fixed SDK errors outside the handler so they have
# no source exception attached as implicit context.
_discard_details = suppress(Exception)


class Redactor:
    """Compile once and share across threads. Strict is the Python compatibility default."""

    __slots__ = ("_engine",)
    _engine: Engine

    def __init__(
        self,
        *,
        mode: Profile = "strict",
        fields: Iterable[str] = (),
        rules: Iterable[Rule] = (),
        replacement: str = "[REDACTED]",
        max_depth: int = 64,
        max_record_size: int = 1048576,
    ) -> None:
        with _discard_details:
            if isinstance(fields, (str, bytes)):
                raise TypeError("Expected field sequence")
            # Stop consuming generators as soon as the core's selector bound is exceeded.
            selected = list(islice(fields, 257))
            if len(selected) > 256:
                raise ValueError("Too many fields")
            actions = list(islice(rules, 257 - len(selected)))
            if len(selected) + len(actions) > 256:
                raise ValueError("Too many rules")
            settings = {
                "redaction": {
                    "mode": mode,
                    "fields": selected,
                    "rules": actions,
                    "replacement": replacement,
                },
                "limits": {"max_depth": max_depth, "max_record_size": max_record_size},
            }
            self._engine = Engine(_encode(settings).encode(), False)
            return
        raise ConfigurationError("Check profile, selectors, replacement and limits")

    @classmethod
    def from_config(
        cls,
        data: str | bytes | Mapping[str, object],
        *,
        format: Literal["json", "toml"] = "json",
    ) -> Redactor:
        """Compile the file envelope. A missing mode uses the core default (standard)."""
        with _discard_details:
            if format not in ("json", "toml"):
                raise ValueError("Invalid format")
            if isinstance(data, Mapping):
                if format != "json":
                    raise ValueError("TOML requires text")
                data = _encode(dict(data))
            instance = cls.__new__(cls)
            instance._engine = Engine(_raw(data), format == "toml")
            return instance
        raise ConfigurationError("Invalid configuration document")

    def redact_json(self, raw: str | bytes) -> str:
        """Return one compact JSON document. Errors never contain raw input."""
        with _discard_details:
            if len(raw) <= self._engine.max_record_size:
                return self._engine.redact(_raw(raw))
        raise RedactionError("Event rejected")

    def redact(self, event: object) -> Event:
        with _discard_details:
            return cast(Event, json.loads(self.redact_json(_encode(event))))
        raise RedactionError("Event rejected")

    __call__ = redact

    def report(self, raw: str | bytes) -> tuple[str, Stats]:
        with _discard_details:
            if len(raw) <= self._engine.max_record_size:
                text, counts = self._engine.report(_raw(raw))
                return text, Stats(*counts)
        raise RedactionError("Event rejected")

    def batch_json(
        self,
        records: Iterable[str | bytes],
        *,
        max_records: int = 4096,
        max_bytes: int = 16_777_216,
    ) -> tuple[list[str], Stats]:
        """All-or-error batch. Bound the iterator before a single native call."""
        with _discard_details:
            if not 0 < max_records <= 65536 or not 0 < max_bytes <= 268_435_456:
                raise ValueError("Invalid batch bounds")
            accepted: list[str] = []
            size = 0
            for record in records:
                if (
                    len(accepted) >= max_records
                    or len(record) > self._engine.max_record_size
                ):
                    raise ValueError("Batch limit")
                raw = _raw(record)
                size += len(raw)
                if size > max_bytes or len(raw) > self._engine.max_record_size:
                    raise ValueError("Batch limit")
                accepted.append(record if isinstance(record, str) else raw.decode())
            results, counts = self._engine.batch(accepted, max_records, max_bytes)
            return results, Stats(*counts)
        raise RedactionError("Batch rejected")

    def batch(
        self,
        events: Iterable[object],
        *,
        max_records: int = 4096,
        max_bytes: int = 16_777_216,
    ) -> list[Event]:
        def encoded() -> Iterator[str]:
            for event in events:
                yield _encode(event)

        texts, _ = self.batch_json(
            encoded(), max_records=max_records, max_bytes=max_bytes
        )
        return [cast(Event, json.loads(text)) for text in texts]

    def stream(self, events: Iterable[object]) -> Iterator[Event]:
        """Pull-based object iteration. No prefetch queue."""
        with _discard_details:
            for event in events:
                yield self.redact(event)
            return
        raise RedactionError("Stream rejected")

    def ndjson(self, source: BinaryIO, destination: BinaryIO) -> Stats:
        """Write sanitized UTF-8 lines to a binary sink. Stop at the first error."""
        total = Stats(0, 0, 0, 0, 0, 0)
        line = 0
        limit = self._engine.max_record_size
        with _discard_details:
            while True:
                line += 1
                raw = source.readline(limit + 2)
                if raw == b"":
                    destination.flush()
                    return total
                if raw.endswith(b"\n"):
                    raw = raw[:-1].removesuffix(b"\r")
                if len(raw) <= limit and not raw.strip():
                    continue
                clean, stats = self.report(raw)
                rest = memoryview(clean.encode() + b"\n")
                while rest:
                    n = destination.write(rest)
                    if not n or n < 0 or n > len(rest):
                        raise OSError("Short write")
                    rest = rest[n:]
                total = total + stats
        raise RedactionError(f"Stream failed at line {line}")


_DEFAULT = Redactor()
_emitting: ContextVar[bool] = ContextVar("logveil_emitting", default=False)


def redact(event: object, executable: str | None = None) -> Event:
    """Compatibility entry point. Explicit subprocess requests are rejected."""
    if executable is not None:
        raise RedactionError("Executable selection is unavailable in native mode")
    return _DEFAULT.redact(event)


def log_event(
    logger: logging.Logger,
    event: object,
    executable: str | None = None,
    *,
    redactor: Redactor = _DEFAULT,
    level: int = logging.INFO,
) -> bool:
    """Only processed data enters the logger. Never forward the source as extra."""
    if _emitting.get():
        return False
    marker = _emitting.set(True)
    try:
        clean = None
        with _discard_details:
            if executable is None:
                clean = redactor.redact_json(_encode(event))
        with _discard_details:
            if clean is None:
                logger.warning("Event dropped")
            else:
                logger.log(level, "%s", clean)
                return True
        # A broken sink must never be asked to report its own failure.
        return False
    finally:
        _emitting.reset(marker)
