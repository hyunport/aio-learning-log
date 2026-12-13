"""Versioned translation records. All disk I/O belongs to W1 JsonStorePort."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib

from .contracts import Failure, JsonStorePort, Result, TextKind, TextUnit
from .privacy import digest_parts, redact

SCHEMA_VERSION = 1
TARGET_LANGUAGE = "ko"
PROMPT_VERSIONS: dict[TextKind, str] = {
    "tldr_description": "description-v1", "tldr_example_title": "title-v1",
    "man_prose": "man-prose-v1", "man_option": "man-option-v1",
}


def source_hash(source: str) -> str:
    return hashlib.sha256(source.encode("utf-8")).hexdigest()


class TranslationCache:
    def __init__(self, store: JsonStorePort, *, model: str,
                 prompt_versions: dict[TextKind, str] | None = None, clock=None) -> None:
        self.store = store
        self.model = model
        self.prompt_versions = dict(PROMPT_VERSIONS if prompt_versions is None else prompt_versions)
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    def key(self, unit: TextUnit) -> str:
        return digest_parts(str(SCHEMA_VERSION), unit.kind, self.model,
                            self.prompt_versions[unit.kind], TARGET_LANGUAGE, unit.source)

    def _metadata(self, unit: TextUnit) -> dict:
        return {"schema_version": SCHEMA_VERSION, "kind": unit.kind, "model": self.model,
                "prompt_version": self.prompt_versions[unit.kind],
                "target_language": TARGET_LANGUAGE, "source_hash": source_hash(unit.source)}

    async def get(self, unit: TextUnit) -> Result[str | None]:
        try:
            result = await self.store.get("translations", self.key(unit))
            if result.error is not None:
                return Result.success(None, warnings=(Failure("CACHE_IO", "번역 캐시를 읽을 수 없습니다"),))
            record = result.value
            if record is None:
                return Result.success(None, warnings=result.warnings)
            expected = self._metadata(unit)
            if not isinstance(record, dict) or set(record) != set(expected) | {"translation", "created_at"}:
                raise ValueError
            if type(record["schema_version"]) is not int or any(record[key] != val for key, val in expected.items()):
                raise ValueError
            text = record["translation"]
            if not isinstance(text, str) or not text.strip() or redact(text) != text:
                raise ValueError
            created = datetime.fromisoformat(record["created_at"])
            if created.utcoffset() is None or created.utcoffset().total_seconds() != 0:
                raise ValueError
            # Import here to avoid a module cycle; cached content uses the same validator.
            from .translator import preserves_tokens
            if not preserves_tokens(unit.source, text, unit.protected_tokens):
                raise ValueError
            return Result.success(text, warnings=result.warnings)
        except (ValueError, TypeError, KeyError, AttributeError):
            return Result.success(None, warnings=(Failure("CACHE_INVALID", "잘못된 번역 캐시를 무시했습니다"),))
        except Exception:
            return Result.success(None, warnings=(Failure("CACHE_IO", "번역 캐시를 읽을 수 없습니다"),))

    async def put(self, unit: TextUnit, translation: str) -> Result[None]:
        from .translator import preserves_tokens
        if (not isinstance(translation, str) or not translation.strip()
                or redact(translation) != translation
                or not preserves_tokens(unit.source, translation, unit.protected_tokens)):
            return Result.failure(Failure("CACHE_INVALID", "검증되지 않은 번역은 저장하지 않습니다"))
        try:
            now = self.clock()
            if now.utcoffset() is None:
                raise ValueError
            record = self._metadata(unit) | {"translation": translation,
                    "created_at": now.astimezone(timezone.utc).isoformat()}
            result = await self.store.set("translations", self.key(unit), record)
            if result.error is not None:
                return Result.failure(Failure("CACHE_IO", "번역 캐시를 저장할 수 없습니다"))
            return Result.success(None, warnings=result.warnings)
        except Exception:
            return Result.failure(Failure("CACHE_IO", "번역 캐시를 저장할 수 없습니다"))
