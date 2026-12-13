"""tcrew의 코어 데이터 구조. 파이프라인 · CLI · (이후) TUI와 기록이 함께 쓴다."""

from __future__ import annotations

from dataclasses import dataclass, field

DEFAULT_MODEL = "gpt-4.1-mini"


@dataclass(frozen=True)
class RoleConfig:
    """crew.yaml의 역할 하나.

    inputs가 None이면 바로 앞 역할의 출력만 받는다 (첫 역할은 질문만).
    빈 목록이면 질문만 받는다. 질문은 어떤 경우에도 함께 전달된다.
    """

    name: str
    system_prompt: str
    kind: str = "step"  # "writer" | "reviewer" | "step"
    inputs: tuple[str, ...] | None = None

    @property
    def is_writer(self) -> bool:
        return self.kind == "writer" or self.name == "writer"

    @property
    def is_reviewer(self) -> bool:
        return self.kind == "reviewer" or self.name == "reviewer"


@dataclass(frozen=True)
class CrewConfig:
    """crew.yaml 전체."""

    roles: tuple[RoleConfig, ...]
    model: str = DEFAULT_MODEL
    max_revisions: int = 1  # 검토 탈락 시 고쳐 쓰는 최대 횟수


@dataclass
class StepResult:
    """역할 한 번의 실행 결과. role은 다시 실행된 단계에 writer#2, reviewer#2처럼 번호가 붙는다."""

    role: str
    input: str
    output: str
    elapsed_sec: float
    status: str = "ok"  # "ok" | "error"
    passed: bool | None = None  # 검토 단계만: 통과 여부 (검토가 아니면 None)
    decision: str | None = None  # 검토 단계만: "PASS" | "FIX" | "UNKNOWN"

    @property
    def ok(self) -> bool:
        """실행에 성공했고, 검토 단계라면 통과했는가 (탭 제목의 ✔/✘)."""
        return self.status == "ok" and self.passed is not False


@dataclass
class CrewRunResult:
    """질문 하나에 대한 파이프라인 실행 전체."""

    question: str
    steps: list[StepResult] = field(default_factory=list)
    final_status: str = "ok"  # "ok" | "halted" (검토 탈락으로 중단) | "error" (실행 오류)
    halted: bool = False
    log_path: str | None = None
    log_error: str | None = None
    started_at: str = ""

    @property
    def ok(self) -> bool:
        return self.final_status == "ok"

    @property
    def final_output(self) -> str:
        """마지막 단계의 출력 (실패했다면 빈 글자)."""
        return self.steps[-1].output if self.steps and self.ok else ""
