"""tman contract v1, following IMP-PLAN.md sections 3–5.

The controller's referenced event types follow section 6.1. These are boundary
data types, not parsers or service implementations: producers preserve token
order, stable IDs, Unicode span offsets, UTC timestamps, translation accounting,
and sanitized context/message contents as specified in the plan. Importing this
module performs no configuration, filesystem, database, or network access.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Generic, Literal, Protocol, TypeAlias, TypeVar, Union

CONTRACT_VERSION = 1
T = TypeVar("T")

ErrorCode = Literal[
    "INVALID_COMMAND", "NOT_FOUND", "NETWORK", "TIMEOUT", "RATE_LIMIT",
    "AUTH", "REMOTE_SERVER", "INVALID_RESPONSE", "TOKEN_CHANGED",
    "MAN_UNAVAILABLE", "MAN_FAILED", "CACHE_IO", "CACHE_INVALID",
    "CONTEXT_UNAVAILABLE", "CONTEXT_REDACTED", "COPY_FAILED", "INTERNAL",
]
TextKind = Literal["tldr_description", "tldr_example_title", "man_prose", "man_option"]
SpanKind = Literal["text", "command", "option", "placeholder"]
ManKind = Literal["heading", "paragraph", "option", "synopsis", "code", "see_also", "blank"]
CacheNamespace = Literal["translations", "explanations", "recommendations"]
JsonValue: TypeAlias = Union[
    None, bool, int, float, str, list["JsonValue"], dict[str, "JsonValue"]
]


@dataclass(frozen=True, slots=True)
class Failure:
    """A user-safe error message; never include raw exceptions or secrets."""

    code: ErrorCode
    message: str
    retryable: bool = False


@dataclass(frozen=True, slots=True)
class Result(Generic[T]):
    """Success is determined only by ``error is None``, even for falsy values."""

    value: T | None = None
    error: Failure | None = None
    warnings: tuple[Failure, ...] = ()

    def __post_init__(self) -> None:
        if self.error is not None and not isinstance(self.error, Failure):
            raise TypeError("error must be a Failure or None")
        if self.error is not None and self.value is not None:
            raise ValueError("a failed Result must have value=None")
        if not isinstance(self.warnings, tuple) or any(
            not isinstance(issue, Failure) for issue in self.warnings
        ):
            raise TypeError("warnings must be a tuple of Failure values")

    @classmethod
    def success(cls, value: T | None = None, *,
                warnings: tuple[Failure, ...] = ()) -> Result[T]:
        """Construct a success, including successful None/cache misses."""
        return cls(value=value, warnings=warnings)

    @classmethod
    def failure(cls, error: Failure, *,
                warnings: tuple[Failure, ...] = ()) -> Result[T]:
        """Construct a failure with no value and a required Failure."""
        if not isinstance(error, Failure):
            raise TypeError("failure requires a Failure")
        return cls(error=error, warnings=warnings)

    @property
    def is_ok(self) -> bool:
        return self.error is None

    @property
    def is_error(self) -> bool:
        return self.error is not None


@dataclass(frozen=True, slots=True)
class QueryToken:
    generation: int
    command: str
    mode: Literal["tui", "text"] = "tui"


@dataclass(frozen=True, slots=True)
class TextUnit:
    id: str
    kind: TextKind
    source: str
    protected_tokens: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class CommandSpan:
    """A nonoverlapping [start, end) range of display Unicode codepoints."""

    start: int
    end: int
    kind: SpanKind


@dataclass(frozen=True, slots=True)
class CommandText:
    raw: str
    display: str
    copy: str
    spans: tuple[CommandSpan, ...]


@dataclass(frozen=True, slots=True)
class SourceInfo:
    language: Literal["ko", "en"]
    platform: Literal["common", "osx", "linux"]
    url: str


@dataclass(frozen=True, slots=True)
class TldrExample:
    id: str
    description: TextUnit
    command: CommandText


@dataclass(frozen=True, slots=True)
class TldrPage:
    document_id: str
    name: str
    source: SourceInfo
    descriptions: tuple[TextUnit, ...]
    more_info_urls: tuple[str, ...]
    examples: tuple[TldrExample, ...]
    raw_markdown: str


@dataclass(frozen=True, slots=True)
class ManBlock:
    id: str
    kind: ManKind
    section: str
    source: str
    indent: str
    display_label: str | None
    unit: TextUnit | None
    target_ordinal: int | None


@dataclass(frozen=True, slots=True)
class ManDocument:
    document_id: str
    command: str
    cleaned_text: str
    blocks: tuple[ManBlock, ...]
    translation_units: tuple[TextUnit, ...]


@dataclass(frozen=True, slots=True)
class CommandIndex:
    commands: tuple[str, ...]
    fetched_at: datetime
    stale: bool


@dataclass(frozen=True, slots=True)
class Completion:
    command: str


@dataclass(frozen=True, slots=True)
class Suggestion:
    command: str
    distance: int


@dataclass(frozen=True, slots=True)
class CompletionReply:
    request_id: int
    prefix: str
    result: Result[tuple[Completion, ...]]


@dataclass(frozen=True, slots=True)
class UnitPatch:
    unit_id: str
    state: Literal["cached", "translated", "failed"]
    text: str | None
    error: Failure | None


@dataclass(frozen=True, slots=True)
class TranslationProgress:
    total: int
    reserved: int
    in_flight: int
    successful: int
    failed: int


@dataclass(frozen=True, slots=True)
class TranslationUpdate:
    document_id: str
    patches: tuple[UnitPatch, ...]
    progress: TranslationProgress | None


@dataclass(frozen=True, slots=True)
class SafeContext:
    """Already sanitized context: 1-based cursor, at most 30 snippet lines."""

    file_path: str | None
    cursor_line: int | None
    snippet: str | None
    goal: str
    fingerprint: str


@dataclass(frozen=True, slots=True)
class ExampleNote:
    example_id: str
    text: str


@dataclass(frozen=True, slots=True)
class ExplanationSet:
    document_id: str
    introduction: str
    examples: tuple[ExampleNote, ...]


@dataclass(frozen=True, slots=True)
class Recommendation:
    id: str
    title: str
    description: str
    command: CommandText


@dataclass(frozen=True, slots=True)
class HttpResponse:
    status_code: int
    text: str
    headers: tuple[tuple[str, str], ...]


class DocumentPort(Protocol):
    async def fetch_tldr(self, command: str) -> Result[TldrPage]: ...
    async def fetch_man(self, command: str) -> Result[ManDocument]: ...


class LookupPort(Protocol):
    async def load_index(self) -> Result[CommandIndex]: ...
    async def complete(self, prefix: str, *, limit: int = 8) -> Result[tuple[Completion, ...]]: ...
    async def suggest(self, command: str, *, limit: int = 5,
                      max_distance: int = 2) -> Result[tuple[Suggestion, ...]]: ...


class JsonStorePort(Protocol):
    async def get(self, namespace: CacheNamespace, key: str) -> Result[JsonValue | None]: ...
    async def set(self, namespace: CacheNamespace, key: str, value: JsonValue) -> Result[None]: ...


class HttpGetPort(Protocol):
    async def get(self, url: str, *, timeout: float) -> Result[HttpResponse]: ...


class ManRunnerPort(Protocol):
    async def run(self, command: str, *, timeout: float) -> Result[str]: ...


@dataclass(frozen=True, slots=True)
class CoreServices:
    documents: DocumentPort
    lookup: LookupPort
    store: JsonStorePort
    aclose: Callable[[], Awaitable[None]]


class TranslatorPort(Protocol):
    name: str

    async def translate(self, items: tuple[str, ...], *, kind: TextKind) -> Result[tuple[str, ...]]: ...


class TranslationPort(Protocol):
    def translate_tldr(self, page: TldrPage) -> AsyncIterator[TranslationUpdate]: ...
    def open_man(self, document: ManDocument) -> ManSessionPort: ...


class ManSessionPort(Protocol):
    def updates(self) -> AsyncIterator[TranslationUpdate]: ...
    async def advance(self, last_visible_target: int) -> None: ...
    async def retry(self, unit_ids: tuple[str, ...]) -> None: ...
    async def aclose(self) -> None: ...


class ContextPort(Protocol):
    async def collect(self, goal: str) -> Result[SafeContext]: ...


class EnrichmentPort(Protocol):
    async def explain(self, page: TldrPage) -> Result[ExplanationSet]: ...
    async def recommend(self, page: TldrPage, context: SafeContext) -> Result[tuple[Recommendation, ...]]: ...


class ClipboardPort(Protocol):
    async def copy(self, text: str) -> Result[None]: ...


# Required by AppControllerPort.events; exact event fields from section 6.1.
@dataclass(frozen=True, slots=True)
class TldrLoaded:
    token: QueryToken
    result: Result[TldrPage]


@dataclass(frozen=True, slots=True)
class ManLoaded:
    token: QueryToken
    result: Result[ManDocument]


@dataclass(frozen=True, slots=True)
class SuggestionsReady:
    token: QueryToken
    result: Result[tuple[Suggestion, ...]]


@dataclass(frozen=True, slots=True)
class TranslationUpdated:
    token: QueryToken
    update: TranslationUpdate


@dataclass(frozen=True, slots=True)
class ExplanationsReady:
    token: QueryToken
    result: Result[ExplanationSet]


@dataclass(frozen=True, slots=True)
class RecommendationsReady:
    token: QueryToken
    result: Result[tuple[Recommendation, ...]]


@dataclass(frozen=True, slots=True)
class Notice:
    token: QueryToken
    issue: Failure


@dataclass(frozen=True, slots=True)
class SourcesFinished:
    token: QueryToken


@dataclass(frozen=True, slots=True)
class InitialWorkFinished:
    token: QueryToken


AppEvent: TypeAlias = (
    TldrLoaded | ManLoaded | SuggestionsReady | TranslationUpdated
    | ExplanationsReady | RecommendationsReady | Notice
    | SourcesFinished | InitialWorkFinished
)


class AppControllerPort(Protocol):
    def begin_query(self, command: str, goal: str = "", *,
                    mode: Literal["tui", "text"] = "tui") -> Result[QueryToken]: ...
    def events(self, token: QueryToken) -> AsyncIterator[AppEvent]: ...
    async def autocomplete(self, prefix: str, *, request_id: int) -> CompletionReply: ...
    async def activate_man(self, token: QueryToken) -> None: ...
    async def advance_man(self, token: QueryToken, *, last_visible_target: int) -> None: ...
    async def retry_man(self, token: QueryToken, *, unit_ids: tuple[str, ...]) -> None: ...
    async def close_query(self, token: QueryToken) -> None: ...
    async def aclose(self) -> None: ...
