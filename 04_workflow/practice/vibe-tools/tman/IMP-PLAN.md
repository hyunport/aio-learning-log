# tman 병렬 개발 구현 계획서

## 1. 목적·기준·산출물

프로젝트 `/Users/k5h00/vibe/tman`의 `SPEC.md`를 구현하기 위해 세 작업자의 담당 파일, 공유 데이터 규격, 호출 계약, 병렬 진행 순서와 통합 합격 기준을 고정한다.

| 작업자 | tmux pane | 책임 |
| --- | --- | --- |
| Worker 1 | `15:0.0` | 코어 데이터, tldr·man 조회·파서, 저장소·인덱스 캐시, 자동완성·오타 교정 |
| Worker 2 | `15:0.1` | Textual TUI, Tokyo Night, 탭·배지·카드, 입력·키보드·클립보드, 화면 테스트 |
| Worker 3 | `15:0.2` | LLM 배치·점진 갱신, VSCode 맥락·추천, 통합 컨트롤러·CLI, 공유 계약·통합 테스트 |

이 문서는 작업 배정과 인터페이스의 기준이다. 문서 작성만으로 tmux 작업을 시작하거나 구현·테스트가 완료된 것으로 보지 않는다. 코드·개인 `.env`·VSCode DB는 이 계획 작성으로 변경하지 않는다.

최종 기능은 SPEC의 요구를 따른다. 기존 코드의 모델 `gpt-4o-mini`, 약 4,000자 man 상한, F1/F2 중심 UI, 미구현 `--text`·`-g`를 최종 요구로 유지하지 않는다. 모델 기본값은 `gpt-4.1-mini`, man은 300문단 시작·200문단 추가·20문단 배치·최대 6개 동시 요청이다.

**SPEC 기준 SHA-256:** `3eed466ebb282131622f5bda65dd8b246e4de5d3622f4d97891824da4dc62c04`

## 2. 파일 소유권과 변경 규칙

### 2.1 작업자별 단독 소유 파일

| 소유자 | 구현 파일 | 단위·화면 테스트 및 산출물 |
| --- | --- | --- |
| W1 | `src/tman/fetcher.py`, `parser.py`, `man.py`, `cache.py`, 신규 `documents.py`, `index.py`, `suggest.py` | 기존 `tests/test_parser.py`, `test_man.py`, 신규 `test_fetcher.py`, `test_cache.py`, `test_index.py`, `test_suggest.py`, `test_documents.py`, `tests/fixtures/core/`, `handoff/worker1.md` |
| W2 | `src/tman/app.py`, 신규 `widgets.py`, `styles.tcss`, `clipboard.py` | 기존 `tests/test_app.py`, 신규 `test_widgets.py`, `test_clipboard.py`, `tests/fixtures/ui/`, `handoff/worker2.md` |
| W3 | `src/tman/__init__.py`, `translator.py`, 신규 `contracts.py`, `controller.py`, `cli.py`, `context.py`, `privacy.py`, `enrichment.py`, `translation_cache.py`, `man_translation.py` | 기존 `tests/test_translator.py`, 신규 `test_contracts.py`, `test_controller.py`, `test_cli.py`, `test_context.py`, `test_privacy.py`, `test_enrichment.py`, `test_man_translation.py`, `tests/acceptance/`, `tests/fakes.py`, `tests/conftest.py`, `handoff/worker3.md` |
| W3 · 통합 담당 | `pyproject.toml`, `uv.lock`, `README.md`, `.gitignore`, `IMP-PLAN.md`, `TEST-REPORT.md` | 의존성·설치·공통 fixture·문서·최종 검증 기록 |

`SPEC.md`는 기능 기준으로 동결한다. 기능 변경이 필요하면 W3가 변경 제안을 모아 SPEC·계약·테스트 영향을 먼저 기록한다. `.env`, 가상환경, 사용자 캐시, 실제 VSCode 저장소와 기존 프롬프트 기록은 작업 파일로 수정하지 않는다.

### 2.2 충돌 방지 규칙

- 한 파일은 한 작업자만 수정한다. 다른 작업자 파일의 결함은 해당 소유자에게 재현 사례와 함께 전달한다.
- `contracts.py`, `tests/fakes.py`, `tests/conftest.py`, 의존성 파일의 작성자는 W3 한 명이다. W1/W2는 변경 요청만 한다.
- W1이 일반 JSON 저장소를 만들고 W3가 번역·추천 전용 키와 레코드 검증을 만든다. W3가 `cache.py`를 직접 고치지 않는다.
- W2가 UI와 복사를 구현하고 W3가 컨트롤러·CLI를 연결한다. W3가 `app.py`에 통합 코드를 덧붙이지 않는다.
- 개별 작업자는 자신의 단위 테스트를 작성한다. “테스트 스위트 담당 W3”는 공유 fixture·인수·교차 통합·실행 결과의 최종 책임을 뜻한다.
- 다른 소유 파일의 테스트 실패를 테스트 삭제나 기대값 완화로 숨기지 않는다.
- 병렬 중 공개 함수·DTO를 임의로 추가·변경하지 않는다. 계약 변경 절차는 3절을 따른다.

## 3. 계약 선행 작업과 동결

W3는 기능 구현 전에 `src/tman/contracts.py`에 아래 DTO·Protocol을 작성하고 `tests/test_contracts.py` 및 최소 가짜 서비스와 함께 기준 커밋 **B0**를 만든다. W1/W2/W3는 모두 B0에서 작업한다.

계약 버전은 `CONTRACT_VERSION = 1`이다. 아래 코드·표는 공개 이름, 필드와 반환 타입의 기준이다. dataclass는 기본적으로 `frozen=True, slots=True`, 컬렉션은 `tuple`로 사용한다. 경계를 넘는 DTO를 서로 다른 모듈에서 다시 정의하지 않는다.

계약 변경은 다음 순서로만 수행한다.

1. 필요한 변경과 호출자·테스트 영향을 W3에게 전달한다.
2. W3가 변경 내용을 세 작업자와 공유하고 계약 및 가짜 구현을 먼저 수정한다.
3. B0 이후 별도 계약 커밋으로 배포하고 세 작업자가 같은 커밋을 반영한다.
4. 합의 전에는 임시 사전 키, positional 인자 변경, 타입 우회로 조립하지 않는다.

`contracts.py`는 표준 라이브러리만 가져온다. Textual, httpx, dotenv, 구체 서비스 구현을 import하지 않는다. 패키지 import 자체에서 API 키·파일·DB·네트워크를 읽지 않는다.

## 4. 공유 DTO 규격

### 4.1 공통 결과·오류·요청 식별자

아래는 실제 계약 파일에 구현할 정의다. Python 3.13에서 동작하는 타입 힌트를 사용한다.

```python
from dataclasses import dataclass
from typing import Generic, Literal, Protocol, TypeVar
from collections.abc import AsyncIterator, Callable

T = TypeVar("T")

ErrorCode = Literal[
    "INVALID_COMMAND", "NOT_FOUND", "NETWORK", "TIMEOUT", "RATE_LIMIT",
    "AUTH", "REMOTE_SERVER", "INVALID_RESPONSE", "TOKEN_CHANGED",
    "MAN_UNAVAILABLE", "MAN_FAILED", "CACHE_IO", "CACHE_INVALID",
    "CONTEXT_UNAVAILABLE", "CONTEXT_REDACTED", "COPY_FAILED", "INTERNAL",
]

@dataclass(frozen=True, slots=True)
class Failure:
    code: ErrorCode
    message: str
    retryable: bool = False

@dataclass(frozen=True, slots=True)
class Result(Generic[T]):
    value: T | None = None
    error: Failure | None = None
    warnings: tuple[Failure, ...] = ()

@dataclass(frozen=True, slots=True)
class QueryToken:
    generation: int
    command: str
    mode: Literal["tui", "text"] = "tui"
```

- `error is None`이면 성공이다. 성공 값은 `0`, 빈 tuple, `None`일 수 있으므로 진릿값으로 성공 여부를 판정하지 않는다.
- 실패일 때 `value`는 `None`이고 `error`가 반드시 있다. 성공한 오래된 인덱스 등에는 안전한 `warnings`를 붙일 수 있다.
- `Failure.message`는 사용자 표시 가능한 정제 문구만 가진다. 원시 HTTP 예외, Authorization 헤더, 작업 파일 원문은 넣지 않는다.
- UI에 공개되는 generation은 W3 컨트롤러만 발급한다. W2가 별도 검색 세대 번호를 생성하지 않는다.
- 문서 ID는 정규화한 명령·출처·원문 해시에서 생성한다. 같은 문서의 블록 ID는 검색을 반복해도 안정적이며, 원문 변경 시 문서 ID도 바뀐다.

### 4.2 원문 단위와 명령 문자열

```python
TextKind = Literal["tldr_description", "tldr_example_title", "man_prose", "man_option"]
SpanKind = Literal["text", "command", "option", "placeholder"]

@dataclass(frozen=True, slots=True)
class TextUnit:
    id: str
    kind: TextKind
    source: str
    protected_tokens: tuple[str, ...]

@dataclass(frozen=True, slots=True)
class CommandSpan:
    start: int
    end: int
    kind: SpanKind

@dataclass(frozen=True, slots=True)
class CommandText:
    raw: str
    display: str
    copy: str
    spans: tuple[CommandSpan, ...]
```

W1만 원문 파싱과 표시용 토큰 정리를 담당한다. `raw`는 원문을 보존하고 `display`·`copy`는 SPEC의 자리표시·옵션쌍 정리를 적용한다. `copy`에는 `$ `, ANSI, Rich 마크업을 넣지 않는다. `CommandSpan`은 **display의 Unicode 코드포인트 기준 `[start, end)`**이며 겹치지 않게 정렬한다. W2는 이 범위를 스타일링할 뿐 원문을 다시 파싱하지 않는다.

보호 토큰은 원문 등장 순서와 중복을 유지한다. W3는 원문 토큰 목록을 기준으로 응답 보존을 검증한다. 번역용 마스킹과 복원은 W3 책임이다.

### 4.3 tldr DTO

```python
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
```

단위 ID는 같은 문서 안에서 유일해야 한다. 예: `<doc>:desc:0`, `<doc>:example:0:title`. 출처 언어는 번역 성공으로 변경하지 않는다. 한국어 여부는 `page.source.language`로 판단하고, 번역은 별도 overlay로 보관한다. URL은 번역 대상 descriptions에서 제외한다.

### 4.4 man DTO

```python
ManKind = Literal["heading", "paragraph", "option", "synopsis", "code", "see_also", "blank"]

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
```

- `blocks`는 전체 출력 순서다. `translation_units`는 번역 가능한 문단만 출력 순서대로 모은 목록이다.
- 번역 대상 블록은 `block.id == block.unit.id`이고 `translation_units[block.target_ordinal] == block.unit`이다. ordinal은 0부터 연속이다.
- 제목·옵션 선언·SYNOPSIS·코드·SEE ALSO·빈 줄의 `unit`과 `target_ordinal`은 `None`이다. 옵션 설명은 별도 paragraph 블록과 `man_option` 단위로 만든다.
- `source`는 공통 선행 indent를 뺀 내용이며 내부 줄바꿈은 보존한다. 원문·번역 렌더링 시 `indent`를 각 줄에 복원한다.
- 제목 `display_label`은 W1이 고정 대응표로 만든 한영 병기 문자열이다. 나머지는 `None`이다.
- W2는 terminal row 번호를 문단 번호로 가정하지 않는다. 스크롤 시 실제 렌더링된 블록에서 마지막 가시 `target_ordinal`을 구한다.

### 4.5 인덱스·자동완성·오타 DTO

| DTO | 정확한 필드 |
| --- | --- |
| `CommandIndex` | `commands: tuple[str, ...]`, `fetched_at: datetime`, `stale: bool` |
| `Completion` | `command: str` |
| `Suggestion` | `command: str`, `distance: int` |
| `CompletionReply` | `request_id: int`, `prefix: str`, `result: Result[tuple[Completion, ...]]` |

datetime은 timezone-aware UTC다. index.commands는 중복 제거 후 정렬한다. 완료 후보 수 기본값은 8, 오타 추천은 최대 5개·거리 최대 2로 고정한다. 거리는 인접 전치 1회 비용을 지원하고 `(distance, command)`로 정렬한다. 자동완성 후보는 사전순으로 정렬한다.

추천 초기 목록은 인덱스 가용성과 무관하게 `tar`, `ls`, `git`, `curl`로 제공할 수 있다. 사용자가 선택하면 문서 조회 결과로 존재 여부를 확인한다.

### 4.6 번역 patch와 진행률 DTO

| DTO | 정확한 필드 |
| --- | --- |
| `UnitPatch` | `unit_id: str`, `state: Literal["cached", "translated", "failed"]`, `text: str | None`, `error: Failure | None` |
| `TranslationProgress` | `total: int`, `reserved: int`, `in_flight: int`, `successful: int`, `failed: int` |
| `TranslationUpdate` | `document_id: str`, `patches: tuple[UnitPatch, ...]`, `progress: TranslationProgress | None` |

성공 patch는 text가 비어 있지 않고 error가 없다. 실패 patch는 text가 없고 error가 있다. 원문은 patch에 복제하지 않는다. tldr 업데이트의 progress는 `None`, man 업데이트에는 반드시 진행률을 넣는다.

- `0 <= successful + failed <= reserved <= total`.
- `pending = reserved - successful - failed`, `0 <= in_flight <= pending`.
- 미예약 수는 `total - reserved`다. successful에는 cached와 translated만 센다.
- 완료는 `successful == total`일 때만 표시한다. total 0은 “번역할 문단 없음”으로 표시한다.
- 한 unit에 중복 성공 patch가 와도 성공 개수를 다시 늘리지 않는다. 실패 후 재시도 성공 시 failed를 줄이고 successful을 늘린다.

### 4.7 맥락·쉬운 설명·추천 DTO

| DTO | 정확한 필드 |
| --- | --- |
| `SafeContext` | `file_path: str | None`, `cursor_line: int | None`, `snippet: str | None`, `goal: str`, `fingerprint: str` |
| `ExampleNote` | `example_id: str`, `text: str` |
| `ExplanationSet` | `document_id: str`, `introduction: str`, `examples: tuple[ExampleNote, ...]` |
| `Recommendation` | `id: str`, `title: str`, `description: str`, `command: CommandText` |

`SafeContext`는 필터링을 끝낸 값만 가진다. 가리지 않은 DB 결과·파일 원문은 W3 내부 타입으로 한정한다. cursor_line은 외부 DTO에서 **1-based 정수**이며 스니펫은 총 최대 30줄이다. fingerprint는 필터링 후 경로·목표·스니펫·위치의 길이 접두 SHA-256이다. 파일 맥락이 없어도 정제한 goal만으로 SafeContext를 만들 수 있다.

추천은 최대 3개이고 명령 검사 통과 후에만 공개 DTO가 된다. W2는 다시 LLM 응답을 해석하지 않고 받은 command.copy만 복사한다.

## 5. 함수·서비스 인터페이스 고정

### 5.1 W1 공개 순수 함수

```python
# parser.py
normalize_command(value: str) -> Result[str]
parse_tldr(markdown: str, *, source: SourceInfo) -> Result[TldrPage]
render_command(raw: str) -> CommandText

# man.py
clean_man_text(raw: str) -> str
parse_man(command: str, cleaned_text: str) -> Result[ManDocument]

# suggest.py
complete(prefix: str, commands: tuple[str, ...], *, limit: int = 8) -> tuple[Completion, ...]
suggest(command: str, commands: tuple[str, ...], *, limit: int = 5,
        max_distance: int = 2) -> tuple[Suggestion, ...]
```

명령 정규화는 공백 제거 후 안전한 문서 식별자인지 검사한다. 계약 v1에서는 ASCII 영숫자로 시작하고 이후 ASCII 영숫자·`-`·`_`·`.`·`+`만 허용하며 전체 `..`는 금지한다. `/`, `\\`, 제어 문자, 셸 연산자, 여러 단어 명령은 거부한다. 소문자 tldr 식별자로 정규화한다. 임의 셸 명령을 실행하는 입력창이 아니다. 특수 이름의 문서 지원은 이후 계약 변경으로 추가한다.

파서가 유효한 제목조차 만들 수 없으면 `INVALID_RESPONSE`를 반환한다. 예제 0개인 정상 문서는 성공이다. `render_command`는 네트워크·셸 호출 없이 작동하며 추천의 실행 안전성 검증을 대신하지 않는다.

### 5.2 공유 Port — W1 구현

아래 Protocol은 `contracts.py`에 두고 구현은 W1 소유 파일에 둔다.

```python
class DocumentPort(Protocol):
    async def fetch_tldr(self, command: str) -> Result[TldrPage]: ...
    async def fetch_man(self, command: str) -> Result[ManDocument]: ...

class LookupPort(Protocol):
    async def load_index(self) -> Result[CommandIndex]: ...
    async def complete(self, prefix: str, *, limit: int = 8) -> Result[tuple[Completion, ...]]: ...
    async def suggest(self, command: str, *, limit: int = 5,
                      max_distance: int = 2) -> Result[tuple[Suggestion, ...]]: ...
```

W1의 `documents.py:DocumentService`와 `index.py:LookupService`가 이를 구현한다. 개별 구현 클래스 생성자는 모듈 내부용이며 외부 작업자는 아래 build_core 팩토리만 사용한다.

캐시는 다음 계약을 사용한다. `JsonValue`는 JSON의 null·bool·number·str·list·dict로 이루어진 재귀 타입이다. namespace는 `translations`, `explanations`, `recommendations` 중 하나다.

```python
class JsonStorePort(Protocol):
    async def get(self, namespace: CacheNamespace, key: str) -> Result[JsonValue | None]: ...
    async def set(self, namespace: CacheNamespace, key: str, value: JsonValue) -> Result[None]: ...

# cache.py의 공개 생성자·키 함수
JsonDiskStore(root: Path)
make_key(*parts: str) -> str
```

잘못된 namespace는 경로로 쓰지 않고 실패 처리한다. 미스는 성공 None, 손상 레코드는 성공 None과 CACHE_INVALID warning, 읽기·쓰기 권한 오류는 CACHE_IO로 반환한다. 소비자는 캐시 실패를 핵심 조회 실패로 승격하지 않는다. 인덱스 파일·메타데이터의 생성과 TTL 검증은 LookupService 내부 책임이다.

JsonValue와 namespace의 실제 타입은 다음처럼 계약 파일에 선언한다.

```python
from typing import TypeAlias, Union
from pathlib import Path
from datetime import datetime

JsonValue: TypeAlias = Union[None, bool, int, float, str,
                            list["JsonValue"], dict[str, "JsonValue"]]
CacheNamespace = Literal["translations", "explanations", "recommendations"]
```

JsonStorePort의 namespace 인자는 위 CacheNamespace로 제한하고 구현에서도 실행 시 허용 목록을 검사한다. 앞선 시그니처의 alias는 이 정의를 사용한다.

### 5.2.1 W1 조립 팩토리와 I/O 주입

다음 데이터 타입과 Port도 contracts.py에 선언한다. W1의 실제 HTTP·man 어댑터는 이 호출 형태를 구현하고 테스트에서는 fake로 교체한다.

```python
from collections.abc import Awaitable

@dataclass(frozen=True, slots=True)
class HttpResponse:
    status_code: int
    text: str
    headers: tuple[tuple[str, str], ...]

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

# documents.py의 공개 팩토리
build_core(*, cache_root: Path,
           http: HttpGetPort | None = None,
           man_runner: ManRunnerPort | None = None,
           platform: Literal["osx", "linux"] | None = None,
           clock: Callable[[], datetime] | None = None) -> CoreServices
```

HttpGetPort는 404 등 HTTP 응답도 성공 HttpResponse로 전달하며 DocumentService가 상태를 해석한다. 연결·시간 초과는 Failure다. ManRunnerPort는 정상 원문만 성공으로 반환하고 부재·실행 오류를 구분한다. 두 어댑터는 각 호출에서 이벤트 루프를 막지 않는다.

build_core는 서비스만 구성하고 생성 중 HTTP·DB·man 조회를 하지 않는다. None 인자는 프로덕션 기본 어댑터·현재 플랫폼·UTC 시계를 뜻한다. core.aclose는 팩토리가 생성한 자원만 닫고 주입받은 외부 자원은 닫지 않는다. 테스트 fake는 외부 접근을 대신하며 정리 호출을 기록한다.

### 5.3 공유 Port — W3 구현

```python
class TranslatorPort(Protocol):
    name: str
    async def translate(self, items: tuple[str, ...], *, kind: TextKind) -> Result[tuple[str, ...]]: ...

class TranslationPort(Protocol):
    def translate_tldr(self, page: TldrPage) -> AsyncIterator[TranslationUpdate]: ...
    def open_man(self, document: ManDocument) -> "ManSessionPort": ...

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
```

TranslatorPort의 kind는 TextKind의 네 값 `tldr_description`, `tldr_example_title`, `man_prose`, `man_option`만 허용한다. 설명 보강·추천은 별도 JSON 계약을 갖는 EnrichmentPort 내부에서 처리하며 임의의 추천 객체를 문자열 번역 API에 넣지 않는다.

`open_man`은 세션 객체만 만들며 네트워크를 시작하지 않는다. `updates()` 단일 소비자가 순회를 시작하면 초기 범위를 예약한다. 세션 내부의 작업 루프가 이후 advance/retry를 처리하고 aclose가 취소·정리를 끝낸다. 더 번역할 범위가 있어도 초기 범위 완료만으로 iterator를 종료하지 않는다.

`async def`는 코루틴, `def ... -> AsyncIterator`는 async generator/iterator 반환이라는 차이를 유지한다. W2는 `async for update in ...`를 사용하며 iterator 자체에 `await`하지 않는다.

### 5.4 W2 클립보드 및 App 생성자

```python
class ClipboardPort(Protocol):
    async def copy(self, text: str) -> Result[None]: ...

# app.py
TmanApp(*, controller: AppControllerPort,
        initial_command: str = "", initial_goal: str = "",
        clipboard: ClipboardPort | None = None)
```

clipboard 생성은 UI 계층 책임이다. clipboard가 없으면 W2가 macOS pbcopy와 Textual 터미널 복사 경로를 연결한 기본 어댑터를 만든다. 테스트는 반드시 FakeClipboard를 주입한다. UI 생성자에서 구체 번역기, cache 경로, VSCode 수집기를 만들지 않는다.

### 5.5 W3 통합 컨트롤러 Port

```python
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
```

- `begin_query`는 입력 검증·토큰 발급만 동기 수행한다. 새 토큰 발급 즉시 이전 토큰은 무효다. 입력 검증 실패는 기존 active_token을 무효화하지 않는다. 성공 시 이전 task에 취소를 요청하고 close_query/aclose에서 종료를 기다린다.
- W2는 성공 토큰을 화면 active_token으로 저장한 **후** events 소비를 시작한다.
- mode는 token에도 저장한다. `text`이면 tldr·선택 보강만 실행하고 man 조회·번역과 TUI 작업은 시작하지 않는다.
- events는 최초 조회 작업을 시작하고 이후 추천·man 번역까지 받는 단일 큐다. 원본 조회가 끝났다고 iterator를 닫지 않는다.
- `activate_man`은 man 탭 최초 진입 때 호출한다. 문서 로드 전이면 활성화 의도를 저장했다가 ManLoaded 후 시작한다.
- `advance_man`과 `retry_man`은 이전 토큰이면 안전하게 무시한다. 세션이 없으면 오류를 던지지 않는다.
- 목표 변경도 begin_query로 새 세대를 만든다. 같은 명령의 원문을 재사용할 수 있지만 추천 결과는 새 목표에 맞춰 검증한다.
- events 소비 취소는 해당 token의 작업 정리를 유발한다. aclose는 앱 종료 시 네트워크·세션·백그라운드 작업을 정리한다.

## 6. 컨트롤러 이벤트 계약과 UI 상태

### 6.1 고정 이벤트 Union

다음 이름은 모두 contracts.py의 frozen dataclass다. 각 이벤트는 `token: QueryToken`을 첫 필드로 가진다.

| 이벤트 | token 외의 정확한 필드 | 화면 적용 |
| --- | --- | --- |
| `TldrLoaded` | `result: Result[TldrPage]` | 원문 카드·출처 표시 또는 tldr 오류 |
| `ManLoaded` | `result: Result[ManDocument]` | man 원문 표시 또는 man 오류 |
| `SuggestionsReady` | `result: Result[tuple[Suggestion, ...]]` | 문서 부재 시 유사 명령 목록 |
| `TranslationUpdated` | `update: TranslationUpdate` | 해당 document_id의 번역 overlay·진행률 갱신 |
| `ExplanationsReady` | `result: Result[ExplanationSet]` | 페이지·카드 쉬운 설명 추가 |
| `RecommendationsReady` | `result: Result[tuple[Recommendation, ...]]` | 상황 추천 최대 3개 갱신 |
| `Notice` | `issue: Failure` | 정제한 알림 |
| `SourcesFinished` | 추가 필드 없음 | 해당 mode의 원문 조회 로딩 종료. 번역·추천 전체 완료는 아님 |
| `InitialWorkFinished` | 추가 필드 없음 | 초기 원문·tldr 번역·쉬운 설명·추천·오타 작업이 모두 성공/실패로 종료. text 소비 종료 기준 |

`AppEvent`는 위 9개 타입의 union이다. 자유 형식 dict나 이벤트 이름 문자열을 직접 교환하지 않는다. tui 토큰의 tldr·man은 병렬 조회하고 준비된 원문부터 각각 이벤트로 내보낸다. tldr 번역·추천이 man 원문 표시를 막지 않는다. 오타 추천은 NOT_FOUND에만 연결하고 네트워크 장애를 문서 부재로 바꾸지 않는다.

외부 원인으로 실패한 하위 작업은 Result나 Notice로 수렴한다. SourcesFinished는 tui의 tldr·man 두 상태 또는 text의 tldr 상태가 확정된 뒤 한 번 보낸다. InitialWorkFinished는 초기 보강까지 끝난 뒤 한 번 보내며, TUI에서는 이벤트 iterator를 종료하지 않는다. 이후 man 탭의 세션은 계속 이벤트를 추가할 수 있다. API 키 없음의 알림을 배치마다 반복하지 않는다.

### 6.2 W2의 화면 상태

UI는 다음 정보만 소유한다.

- active_token, 탭, 검색 입력·자동완성 request_id, 목표 입력.
- 원문 TldrPage/ManDocument와 unit_id별 UnitPatch overlay.
- 원문 보기 여부, 선택 카드 ID, 스크롤 앵커 블록 ID.
- 출처별 로딩/실패, man 진행률, 쉬운 설명, 추천 목록.

문단 예약·API 세마포어·프롬프트·캐시 상태는 W3 책임이다. W2는 스크롤 위치와 단위 ordinal만 전달한다. W1은 UI 상태를 저장하지 않는다.

화면 이벤트 적용 전에는 token 일치, 번역은 추가로 document_id 일치를 검사한다. 원문 보기 상태에서는 overlay를 저장만 하고 표시를 바꾸지 않는다. UI 카드·man 블록은 안정적인 ID로 부분 갱신하며 전체 재마운트로 포커스·스크롤을 잃지 않게 한다.

자동완성 request_id는 검색 문자 입력마다 W2가 증가시키는 별도 번호다. 응답의 request_id와 prefix가 현재 값과 모두 일치할 때만 제안한다. 이는 컨트롤러의 문서 generation과 다른 수명이다.

### 6.3 호출 흐름 예시

```text
W2 검색 Enter
 → controller.begin_query("tar", goal) : Result[QueryToken]
 → W2 active_token 저장, 이전 화면 작업 정리
 → async for event in controller.events(token)
     W3 → W1 DocumentPort.fetch_tldr / fetch_man 병렬 호출
     W3 → TldrLoaded, ManLoaded 각각 전달
     W3 → 번역·쉬운 설명·추천 이벤트 전달
W2 man 탭 선택
 → await controller.activate_man(token)
     W3 → ManSession.updates 소비, 최대 300문단 예약
W2 마지막 가시 대상 ordinal 전달
 → await controller.advance_man(token, last_visible_target=260)
     W3 → 예약 경계에 따라 다음 200문단 예약
W2 이벤트 토큰·문서 ID 검사 후 부분 렌더링
```

## 7. W1 구현 범위와 완료 조건

1. 현재 `TldrPage`·`TldrExample` 정의를 contracts로 이동한다. parser는 계약 클래스를 import하고 필요하면 기존 import 경로로 재노출한다. 예전 str 필드와 새 TextUnit을 혼용하는 임시 DTO는 만들지 않는다.
2. tldr 탐색을 한국어 common→현재 OS→나머지 OS→영어 동일 순서로 구현한다. HTTP·platform을 주입하고 404와 네트워크 실패를 구분한다.
3. URL과 원문을 보존하면서 표시용 자리표시 정리·긴 옵션 선택·명령 스타일 span을 생성한다.
4. man은 shell 없이 조회하고 시간 초과·부재를 Result로 반환한다. 환경·제어문자·분철 정리를 구현한다.
5. 섹션·옵션·코드·SEE ALSO를 구조화하고 번역 대상 ordinal과 안정적 ID를 만든다. 애매한 코드 블록은 번역 제외를 우선해 실행 의미를 보존한다.
6. JsonDiskStore는 길이 접두 SHA-256·namespace 제한·사용자 전용 권한·고유 임시 파일·원자 교체를 구현한다.
7. 인덱스의 7일 TTL, 오래된 정상 캐시 대체, 상류 구조 검증을 구현한다. index와 meta의 유효 조합을 검증해 갱신 실패 시 이전 정상 인덱스를 잃지 않는다.
8. 자동완성·전치 오타 추천은 CPU 작업을 to_thread 등으로 분리해 UI를 막지 않는다.

**인계 조건:** DTO·Port 계약 테스트, W1 단위 테스트 통과. fake HTTP/man/clock/cache만 사용한 정상·오류 사례와 호출 순서를 `handoff/worker1.md`에 기록한다.

## 8. W2 구현 범위와 완료 조건

1. TmanApp을 AppControllerPort 주입 방식으로 바꾸고 기존 translator/cache 직접 import·생성을 제거한다.
2. Tokyo Night와 SPEC 레이아웃, 출처/플랫폼/부분 번역 배지, 사용 예 개수 탭을 구현한다.
3. 카드 선택 ID, Rich 텍스트 span, 추천·쉬운 설명 영역, 원문·번역 전환을 구현한다.
4. `/`, `1`, `2`, ↑↓, `c`, Enter, `o`, `g`, `q`, Ctrl+C를 포커스에 맞게 연결한다. 입력창의 일반 문자를 단축키가 가로채지 않게 한다.
5. pbcopy→터미널 복사 대체와 실패 안내를 구현한다. 실제 성공을 확인한 뒤에만 성공 알림을 표시한다. 터미널 기능이 전달 확인만 가능한 경우에는 실제 시스템 클립보드 반영까지 검증했다고 주장하지 않는다.
6. man 블록 ID와 스크롤 좌표를 대응시켜 마지막 가시 target_ordinal을 전달한다. 제목·코드만 보이면 앞선 마지막 대상 ordinal을 쓰거나 대상이 없으면 -1을 전달한다.
7. 이벤트 세대·문서 ID 검사, UI 부분 갱신, progress·경계 안내·부분 실패 표시를 구현한다.
8. 최초 `tman` 추천 목록과 자동완성 수락·유사 명령 Enter 탐색을 가짜 controller로 검증한다.

**인계 조건:** 실제 네트워크·클립보드 없는 pilot 테스트, 입력 포커스·단축키·복사·늦은 이벤트·원문 전환·스크롤 사례 통과. `handoff/worker2.md`에 레이아웃·선택 유지와 미확인 터미널 기능을 기록한다.

## 9. W3 구현 범위와 완료 조건

### 9.1 번역·캐시

- 기존 동기 Translator 호출을 TranslatorPort의 async 결과로 변경하고 Mock·테스트도 함께 이행한다.
- 기본 gpt-4.1-mini, JSON `{"items": [...]}`, 개수·순서·문자열·빈 값 검증을 적용한다.
- 배치 내부의 텍스트와 TextUnit ID의 대응을 보존한다. 제목과 본문은 kind별로 분리 요청·캐시한다.
- 보호 토큰은 마스킹·복원 후 순서·중복·내용을 검증한다. 캐시에서 읽은 값도 같은 검사를 통과해야 한다.
- `translation_cache.py`가 SPEC의 schema_version·kind·model·prompt_version·target_language·source_hash·translation·created_at을 직렬화한다. 저장소 I/O는 W1 JsonStorePort만 사용한다.
- 현재 루트 JSON 문자열 캐시는 무검증 승계하지 않는다. 명시적인 이행이 없으면 새 namespace에서 미스로 처리한다.
- 키 없음·인증·형식 오류는 원문 유지, 일시적 오류는 최대 2회 추가 시도한다. backoff·Retry-After는 취소 가능하고 API 동시성 제한을 지킨다.

### 9.2 배치와 스트리밍의 의미

기본 구현의 스트리밍은 **검증이 끝난 배치 결과를 AsyncIterator로 점진 제공**하는 것이다. 아직 닫히지 않은 JSON 조각이나 LLM 토큰을 번역 결과로 화면·캐시에 적용하지 않는다.

실제 HTTP SSE/토큰 스트리밍을 도입하는 경우에도 TranslatorPort 계약은 바꾸지 않는다. 어댑터 안에서 완전한 JSON을 재조립·검증한 뒤 같은 Result를 반환한다. SSE는 초기 통합의 필수 의존성이 아니며 배치 단위 점진 갱신을 먼저 완성한다.

LLM 호출 세마포어는 앱 컨트롤러가 소유하는 공유 자원으로 최대 6이다. tldr·man·쉬운 설명·추천을 합쳐 최대 6개가 실행된다. 하나의 man 세션이 무제한 작업을 예약해 다른 기능을 굶기지 않도록 배치 큐를 사용한다. 재시도는 대기 중 슬롯을 계속 점유하지 않게 한다.

### 9.3 점진 man 스케줄러

- 최초 updates 순회에서 `reserved = min(300, total)`.
- `last_visible_target >= reserved - 40`이고 `reserved < total`이면 한 번에 `min(200, total - reserved)`개 추가 예약한다.
- 예약 범위 갱신은 이벤트 루프의 단일 세션 상태에서 먼저 확정하고 작업을 큐에 넣어 중복 스크롤 호출을 막는다.
- last_visible_target은 -1 또는 유효 ordinal이다. 범위를 벗어난 값은 안전하게 제한하며 역방향 스크롤은 예약을 취소하지 않는다.
- batch는 최대 20문단이다. 문단 하나의 길이가 서비스 한도를 넘으면 내부 하위 조각으로 나눠 전부 검증·재조립한 뒤 하나의 unit 성공으로 센다. 글자를 조용히 잘라내지 않는다. 재조립 실패는 해당 unit 실패로 남긴다.
- 완료 순서와 출력 순서를 분리한다. unit_id별 map을 갱신하고 성공·실패를 집계한다.
- failed unit은 전체 범위 진행을 막지 않으며 retry는 해당 ID만 재예약한다. unknown ID나 다른 문서 ID는 무시한다.
- iterator는 사용자가 추가 범위를 요청할 수 있게 살아 있으며 aclose는 큐·태스크·자원을 정리한다.

### 9.4 맥락·추천

- `context.py`는 DB를 읽기 전용으로 열고 현재 파일을 확정하지 못하면 목표만 사용한다. 최대 30줄, 1-based 커서 정수·범위 보정을 적용한다.
- `privacy.py`는 파일 종류 차단, 키·토큰·암호·목표 마스킹, 안전한 오류 문구를 담당한다. 모든 네트워크 경로·캐시 저장 경로 전에 적용한다.
- `.env`·인증서·개인 키는 내용을 읽어 보내지 않는다. import 시 관련 없는 프로젝트 `.env`를 찾는 기존 동작을 제거한다.
- `enrichment.py`는 쉬운 설명과 최대 3개 추천을 별도 프롬프트 버전으로 만든다.
- 추천은 shlex 등으로 실행 파일을 검증해 현재 명령과 일치할 때만 허용하고 셸 연결·파이프·치환·우회 래퍼를 거부한다. 검증 후 W1 render_command로 표시 DTO를 만든다.
- safe context 해시와 현재 명령·모델·프롬프트 버전으로 추천 캐시를 분리한다. 캐시 추천도 실행 파일 검사를 다시 한다.

### 9.5 통합·CLI

`controller.py`의 공개 구현 생성자는 다음으로 고정한다.

```python
TmanController(*, core: CoreServices,
               translation: TranslationPort | None,
               context: ContextPort | None,
               enrichment: EnrichmentPort | None)
```

None은 해당 선택 기능 비활성화를 뜻한다. 컨트롤러는 core의 DocumentPort·LookupPort와 선택 Port만 호출한다. 종료 시 자신이 만든 번역·맥락 자원을 정리하고 core.aclose도 한 번 호출한다. API 키 없음은 translation/enrichment 비활성화 및 안전한 Notice로 전달한다. 구체 객체 생성은 `cli.py:build_controller()` 한 곳으로 모은다. `__init__.py:main`은 `raise SystemExit(cli.main())`을 호출하는 최소 진입점으로 만든다.

```python
# cli.py 공개 함수
main(argv: list[str] | None = None) -> int
build_controller() -> AppControllerPort
async def run_text(command: str, *, goal: str = "",
                   controller: AppControllerPort) -> int
```

argparse로 `[COMMAND] [--text] [-g GOAL]`·help·오류 종료 2를 처리한다. 텍스트 모드는 원문/번역·추천 오류와 핵심 조회 오류를 구분해 정상 0, 조회 실패 1을 반환한다. man 조회·전체 번역은 시작하지 않는다. TUI는 별도 분기에서 W2 App을 지연 import해 text/help가 화면 초기화에 의존하지 않게 한다. `main`의 text 분기는 `asyncio.run(run_text(...))`을 사용한다. run_text는 mode=text로 begin_query한 뒤 InitialWorkFinished까지 이벤트를 모아 출력하고 finally에서 controller.aclose를 호출한다. 성공 tldr를 얻지 못하면 1, 보강만 실패하면 0이다.

**인계 조건:** W3 단위 테스트, 계약·안전성 테스트와 실제 W1/W2 연결 인수 테스트 통과. 런타임·README·검증 보고서와 각 작업자 handoff를 합쳐 최종 상태를 보고한다.

## 10. 오류·취소·보안의 공통 규칙

| 상황 | 공통 처리 |
| --- | --- |
| 정상 부재·네트워크·API·파일 오류 | Result.error 또는 Notice. UI 예외로 전파하지 않음 |
| stale 인덱스·캐시 손상 등 대체 가능 | 성공 값 또는 원문을 유지하고 warning 부여 |
| 캐시 set 실패 | 실패를 기록하되 번역 성공 값을 버리지 않음 |
| asyncio.CancelledError | 정상 취소로 재전파, 일반 오류나 성공으로 바꾸지 않음 |
| 예상 밖 내부 예외 | 경계에서 정제한 INTERNAL로 변환, 해당 로딩 종료. 원시 비밀을 알림에 넣지 않음 |
| 이전 검색·추천·번역 완료 | W3가 토큰 검사로 폐기, W2도 재검사 |
| 키·VSCode·복사 기능 부재 | 기능별 안내와 대체, 기본 문서 유지 |

blocking I/O를 thread로 옮긴 경우 취소로 스레드가 즉시 종료된다고 가정하지 않는다. 결과 적용·캐시 side effect의 안전성을 별도로 관리한다. 일반 문서 번역 캐시는 유효 결과면 보관할 수 있지만 원시 맥락이나 이전 목표 추천은 화면에 적용하지 않는다.

프로그램 오류는 숨기기 위해 테스트를 느슨하게 만들지 않는다. 취소·실패 후 로딩 상태가 영원히 남지 않게 모든 작업의 종료 경로를 검증한다.

## 11. 단계별 병렬 작업 순서와 통합 게이트

| 단계 | W1 · 15:0.0 | W2 · 15:0.1 | W3 · 15:0.2 | 통합 게이트 |
| --- | --- | --- | --- | --- |
| P0 · 기준 준비 | 계약 검토, parser·index fixture 준비 | 화면·키·이벤트 계약 검토 | contracts·fakes·계약 테스트·B0 작성 | G0: 세 작업자가 같은 B0의 DTO·시그니처 사용 |
| P1 · 독립 골격 | 새 DTO parser·DocumentPort·cache 뼈대 | FakeController로 레이아웃·카드·탭 | FakeDocument/Lookup로 controller·CLI·번역기 뼈대 | G1: 네트워크 없는 import·서비스 smoke 통과 |
| P2 · 기능 병렬 | 조회·man 구조화·TTL·오타 완성 | 단축키·복사·overlay·scroll 구현 | JSON·보호·캐시·맥락·추천·man 세션 완성 | G2: 각 소유 단위 테스트와 handoff 제출 |
| P3 · 세로 연결 | 실제 데이터 fixture·계약 오류 수정 | 실제 controller와 화면 연결·부분 갱신 | W1·W2 조립, CLI·수명주기·시나리오 연결 | G3: tar·영어 대체·man·목표가 실제 서비스 조합에서 동작 |
| P4 · 경쟁·보안 검증 | 인덱스 장애·man 경계·동시 캐시 수정 | 포커스·복사·원문·경계 안내 보완 | 450문단·6동시·이전 검색 폐기·민감 정보 테스트 | G4: T-01~T-30 결과 기록·필수 실패 0 |
| P5 · 마무리 | 데이터 API·알려진 제한 인계 | 테마·터미널·사용성 인계 | README·설치·전체 suite·TEST-REPORT 정리 | G5: 재현 가능한 설치·실행·검증 및 미확인 명시 |

G0 이후에는 상대 구현 완료를 기다리지 않고 가짜 Port로 개발한다. G2 통과 전에 세 모듈을 한 번에 합쳐 문제를 찾는 방식으로 진행하지 않는다. P3에서 원문 조회→TUI, 영어 번역→배지, man 스크롤→추가 번역처럼 작은 세로 흐름별로 통합한다.

## 12. Git·tmux 작업 운영과 조립 절차

### 12.1 시작 준비

1. 현재 미커밋 변경과 추적 중인 생성 파일을 확인하고 기준 상태를 기록한다. 기존 변경을 reset·덮어쓰지 않는다.
2. W3가 공유 contracts·fakes·최소 설정의 B0를 만든다. 기준 SPEC 해시와 CONTRACT_VERSION을 handoff에 적는다.
3. 세 pane이 모두 같은 작업 폴더를 수정하는 대신, B0에서 분기한 독립 worktree를 권장한다. 예: `tman-worker1`, `tman-worker2`, `tman-worker3`와 브랜치 `tman/worker1`, `tman/worker2`, `tman/worker3`.
4. 각 pane을 해당 worktree에 배치하고 uv 환경은 분리한다. pane 번호가 바뀌지 않았는지 시작 전 확인한다.
5. W3는 통합 브랜치 `tman/integration`을 관리한다. 한 작업자의 코드를 다른 pane에 대신 입력했다고 간주하지 않는다.

이 문서는 tmux 조작을 실행하지 않는다. 명시된 pane은 실제 작업 배정의 목적지다. 별도 worktree 사용이 불가능하면 같은 폴더에서 단독 파일 소유권을 더 엄격히 지키고 Git index·의존성 변경은 W3만 관리한다.

### 12.2 변경 묶음과 인계

각 작업자는 소유 파일만 명시적으로 stage하고 작은 기능 단위 커밋을 만든다. `git add .`로 다른 작업자의 수정이나 `.env`, 캐시, pycache를 섞지 않는다.

`handoff/workerN.md`에는 다음을 기록한다.

- B0·계약 버전·기준 SPEC 해시와 제출 커밋.
- 변경 파일·제공한 공개 함수·가정·미구현 항목.
- 실행한 명령·환경·테스트 수와 결과. 미실행은 미실행으로 표시.
- 필요한 환경·의존성 변경 요청과 알려진 실패의 재현 순서.

### 12.3 W3 조립 순서

1. B0의 contracts 및 가짜 서비스 테스트가 통과하는지 확인한다.
2. W1 데이터·cache·lookup 변경을 먼저 반영하고 W1/계약 테스트를 실행한다.
3. W3 번역·맥락·controller 변경을 반영해 실제 W1 Port를 연결하고 서비스 통합 테스트를 실행한다.
4. W2 UI·clipboard 변경을 반영하고 실제 controller를 주입한 pilot 테스트를 실행한다.
5. CLI·__init__·pyproject·README를 W3 최종 커밋으로 정리하고 전체 suite를 실행한다.
6. 모든 수정은 소유자 커밋 또는 명시적인 인계 후 반영한다. 충돌이 나면 의미를 확인해 해결하며 한쪽 파일 전체를 무조건 채택하지 않는다.
7. tar 원문 조회, 영어 번역, 목표 추천, 450문단 man 추가 번역을 세로 시나리오로 재확인한다.
8. 실패를 소유자에게 돌려 수정·재인계하고 마지막 수정 이후 영향을 받는 테스트를 다시 실행한다.

동일 폴더 운영에서도 이 의존 순서와 게이트는 유지한다. contracts가 바뀌면 해당 변경을 먼저 적용한 뒤 각 소유 모듈을 갱신한다.

## 13. 단위·계약·인수 테스트 계획

### 13.1 테스트 실행과 격리

기본 명령은 프로젝트/worktree 루트에서 `uv run pytest -q`다. 소유 파일만 빠르게 검증할 때는 `uv run pytest -q tests/test_parser.py tests/test_man.py`처럼 범위를 지정한다. 실제 코드 작성 후 존재하는 파일 목록에 맞춰 실행한다.

- unit·계약·기본 인수 테스트에서 실제 네트워크·API 키·개인 DB·클립보드를 쓰지 않는다.
- W3의 conftest는 자동 외부 접근을 차단하고 필요한 fake만 주입하게 한다. 무관한 dotenv 탐색도 테스트하지 않고 차단한다.
- cache와 SQLite fixture는 임시 디렉터리에 생성한다. TTL은 가짜 UTC 시계로 검증한다.
- 비동기 순서는 Event·제어 가능한 Future로 결정한다. 고정 sleep에 성공 여부를 의존하지 않는다.
- W1/W2는 공유 fake를 무단 수정하지 않고 자신의 소유 fixture에서 확장한다.
- baseline 26개 테스트가 그대로 통과한다고 가정하지 않는다. 바뀐 DTO·동기 API 계약에 맞춰 소유자가 이행하되 기존 회귀 의미는 보존한다.

### 13.2 작업자별 단위 테스트

| 소유자 | 테스트 대상 | 필수 확인 |
| --- | --- | --- |
| W1 | fetcher/parser/man | OS별 탐색 순서, 404/timeout 구분, 원문·URL 보존, span·copy 일치, man 분철·섹션 제외·ID·ordinal |
| W1 | cache/index/suggest | namespace·경로 탈출 차단, 원자 교체·동시 쓰기, 손상·권한, 7일 경계, stale fallback, 전치 거리·정렬·limit |
| W2 | app/widgets | 키 포커스, 입력 Enter/카드 Enter, 배지·개수·선택, 원문 overlay, 늦은 token·다른 doc patch 폐기, progress·스크롤 유지 |
| W2 | clipboard | pbcopy 성공·실패·타임아웃, 대체 경로, 실패 알림·복사 내용 정확성 |
| W3 | translator/cache adapter | items 스키마, 항목 수·타입, 토큰 순서·중복, 모델·kind·버전 캐시 분리, 재조회 보호 검증, 2회 재시도 한도 |
| W3 | context/privacy/enrichment | 읽기 전용 SQLite, 소수 커서·파일 없음, 30줄, .env·키 내용 차단, 값·목표 마스킹, 실행 명령·우회 거부, 최대 3개 |
| W3 | man_translation/controller/cli | 300/200/40/20/6, 부분 성공·취소, 중복 방지, 병렬 원문 도착, stale 이벤트 차단, CLI 옵션·exit·text 비TUI |

### 13.3 계약 테스트

G0와 모든 통합 단계에서 다음을 확인한다.

1. contracts import가 외부 호출 없이 성공하고 세 서비스 fake가 Protocol 호출 형태를 만족한다.
2. DTO가 frozen이고 tuple 경계·필드 타입·Result 성공/실패 불변 조건이 유지된다.
3. Tldr unit ID, man block/unit/ordinal, CommandSpan 범위가 서로 일치한다.
4. 실제 서비스와 fake가 같은 입력에 동일한 반환 형태·오류 코드를 사용한다.
5. TranslationUpdate와 AppEvent가 필요한 token·document_id를 통해 UI의 원문에 대응한다.
6. 기대값은 명세에서 가져오며 구현 함수를 다시 호출해 생성하지 않는다.

### 13.4 SPEC T-01~T-30 책임 및 인수 기준

| SPEC 시나리오 | 주 담당 | 교차 검증 / 합격 기준 |
| --- | --- | --- |
| T-01~T-02 | W1 | 한국어·OS·영어 순서와 출처를 W2 화면에서 확인 |
| T-03~T-04 | W1 + W3 | 부재·장애 구분, CLI 1, TUI·로컬 man 유지 |
| T-05~T-06 | W1 | 구조·원문·URL·표시·copy·span 회귀 일치 |
| T-07 | W3 | --text·-g·help·사용법 오류, 종료 0/1/2 |
| T-08~T-09 | W2 | Tokyo Night·배지·탭·복사·실패 알림 pilot 검증 |
| T-10~T-11 | W1 | 제어문자·분철·옵션·번역 제외 구조 정확 |
| T-12~T-16 | W3 | 명령·토큰 불변, JSON 거부·원문 fallback, cache hit LLM 0회·무효화 |
| T-17~T-19 | W1 | 7일 TTL·stale·doc→docker·gti→git·비차단, W2 수락 연결 |
| T-20 | W3 | 명사형 제목·쉬운 설명 별도 모드·캐시, W2 카드 반영 |
| T-21~T-24 | W3 | VSCode·민감 정보·명령 검사·추천 3개·맥락별 캐시, W2 기본 화면 유지 |
| T-25~T-27 | W3 + W2 | 450문단 전체, batch·동시성·경계, 순서 역전·실패·재시도 표시 |
| T-28~T-29 | W3 + W2 | 이전 검색·추천·번역 폐기, 원문 보기 중 완료 이벤트 안전 |
| T-30 | 전원, W3 취합 | 오프라인·키 없음·VSCode 없음에서도 가용 기능과 앱 유지 |

### 13.5 필수 통합 재현 사례

**A. 가짜 서비스에서 실제 조립으로 이행**

- 동일 TldrPage·ManDocument fixture를 W1 출력과 W2 FakeController 입력에 사용한다.
- 다음으로 W3 실제 controller에 W1 fake Port를 연결하고 UI를 검증한다.
- 마지막으로 실제 W1 parser·cache와 fake HTTP/man/LLM을 사용한다. 이 단계도 외부 서비스에는 접근하지 않는다.

**B. 450문단**

- 대상 450개와 번역 제외 제목·코드를 섞은 문서를 만든다.
- 초기 예약은 대상 300개이고 batch당 최대 20개다.
- 마지막 가시 ordinal 259에서는 추가하지 않고 260에서 추가한다. 중복 advance에도 나머지 150개가 한 번만 예약된다.
- 최대 동시 호출은 6이고, 끝까지 읽으면 successful 450·failed 0·미예약 0이다.
- batch 완료를 역순으로 해도 원문 순서가 유지된다. 한 묶음 실패 시 성공 수를 부풀리지 않고 retry로만 복구한다.

**C. 검색·목표 경쟁**

- A 명령의 man 번역을 대기시킨 뒤 B 검색을 시작한다.
- A의 tldr·man·추천·번역·오류를 뒤늦게 완료시켜도 B 화면에 적용되지 않아야 한다.
- 같은 명령에서 목표만 바꿔도 이전 추천을 적용하지 않는다.
- 새 검색 뒤 이전 HTTP/스레드 작업이 종료될 때까지 UI가 멈추지 않아야 한다.

**D. 보안과 원문 보존**

- 가짜 sk 토큰·API_KEY·비밀번호·.env·개인 키를 fixture로 만들고 네트워크 payload·알림·캐시를 검사한다.
- 가리지 않은 표식이 하나도 없어야 한다. 원문 코드·URL·옵션 보호 실패는 실패 patch 또는 원문으로 처리한다.
- tar 페이지에서 curl·파이프·치환·우회 래퍼 추천이 검증을 통과하지 못해야 한다.

**E. CLI와 패키지**

- --help/--text는 Textual 화면과 실제 man 전체 번역을 시작하지 않는다.
- 다른 작업 폴더에서도 editable 설치 명령으로 조회를 시작할 수 있다.
- 개인 API 키 없이 일반 기능이 동작하고 사용법 오류가 종료 2로 끝난다.

## 14. 결과 보고 및 완료 기준

`TEST-REPORT.md`는 W3가 취합한다. 기준 커밋·CONTRACT_VERSION·SPEC 해시, 실행 환경·명령, 수집/통과/실패/skip 수, T-01~T-30별 결과, 결함과 미확인 환경을 기록한다. 기록의 과거 52 passed를 이번 결과로 사용하지 않는다.

최종 합격 조건은 다음과 같다.

- 세 작업자가 B0에서 동결한 데이터·오류·async/event 계약을 사용한다.
- 소유권 위반이나 중복 DTO 없이 공개 인터페이스로 조립된다.
- unit·계약·인수 테스트가 통과하고 수정 이후 필요한 회귀 검증을 마쳤다.
- 원문이 번역을 기다리지 않고 표시되고, 450문단 이후도 계속 확장 가능하다.
- 이전 검색의 결과가 새 화면을 덮어쓰지 않고 원문 보기·선택·스크롤을 유지한다.
- 민감 정보 전송·저장·표시 방지와 추천 명령 검사가 검증되며 자동 실행 기능이 없다.
- README로 설치·실행·키 설정·캐시·검증을 재현할 수 있다.
- 실제 API·시스템 클립보드·VSCode·특정 터미널 등 미확인 항목은 별도로 표시한다. 미실행을 통과로 기록하지 않는다.

## 15. 각 pane에 전달할 작업 지시 요약

### Worker 1 · tmux 15:0.0

B0의 contracts.py와 이 계획의 W1 소유권을 기준으로 DocumentPort·LookupPort·JsonStorePort, tldr/man 파서와 index·오타 기능을 구현한다. 다른 작업자 파일을 수정하지 않는다. 원문·DTO·ID·span·target ordinal과 오류 타입을 계약대로 제공하고 소유 테스트 및 handoff/worker1.md를 제출한다.

### Worker 2 · tmux 15:0.1

B0의 AppControllerPort·AppEvent·DTO만 사용하는 Textual UI를 구현한다. FakeController로 먼저 개발하고 UI·clipboard·화면 테스트만 수정한다. 검색 세대·원문 overlay·카드/스크롤·포커스 단축키를 준수하며 handoff/worker2.md를 제출한다.

### Worker 3 · tmux 15:0.2

먼저 contracts·fakes·G0를 완성한 뒤 LLM·맥락·privacy·추천·점진 man·controller·CLI를 구현한다. W1/W2 소유 파일을 직접 덮어쓰지 않고 Port로 연결한다. 의존성·공유 테스트·인수·문서를 통합하고 T-01~T-30 결과와 handoff/worker3.md, TEST-REPORT.md를 제출한다.
