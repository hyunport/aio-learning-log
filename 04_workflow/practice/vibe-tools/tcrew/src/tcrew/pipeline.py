"""crew.yaml을 읽어 역할을 순서대로 실행한다. 앞 역할의 출력이 다음 역할의 입력이 된다."""

from __future__ import annotations

import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

import yaml

from .llm import LLMProvider
from .models import DEFAULT_MODEL, CrewConfig, CrewRunResult, RoleConfig, StepResult
from .redact import redact
from .review import parse_review
from .runlog import save_run_log


class CrewConfigError(ValueError):
    """crew.yaml이 올바르지 않을 때."""


def load_crew_config(path: str | Path) -> CrewConfig:
    """YAML 파일에서 CrewConfig를 만든다. 잘못된 곳은 CrewConfigError로 알린다."""
    path = Path(path)
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise CrewConfigError(f"설정 파일이 없습니다: {path}") from None
    except yaml.YAMLError as e:
        raise CrewConfigError(f"YAML을 읽을 수 없습니다 ({path}): {e}") from None
    return parse_crew_config(data)


def parse_crew_config(data: object) -> CrewConfig:
    if not isinstance(data, dict):
        raise CrewConfigError("최상위는 model, roles 등을 가진 매핑이어야 합니다.")
    raw_roles = data.get("roles")
    if not isinstance(raw_roles, list) or not raw_roles:
        raise CrewConfigError("roles에 역할이 하나 이상 있어야 합니다.")

    roles: list[RoleConfig] = []
    seen: set[str] = set()
    for i, raw in enumerate(raw_roles, start=1):
        if not isinstance(raw, dict):
            raise CrewConfigError(f"roles[{i}]는 매핑이어야 합니다.")
        name = str(raw.get("name") or "").strip()
        prompt = str(raw.get("system_prompt") or "").strip()
        if not name:
            raise CrewConfigError(f"roles[{i}]에 name이 없습니다.")
        if not prompt:
            raise CrewConfigError(f"역할 '{name}'에 system_prompt가 없습니다.")
        if name in seen:
            raise CrewConfigError(f"역할 이름이 겹칩니다: {name}")
        inputs = raw.get("inputs")
        if inputs is not None:
            if not isinstance(inputs, list) or not all(isinstance(x, str) for x in inputs):
                raise CrewConfigError(f"역할 '{name}'의 inputs는 역할 이름 목록이어야 합니다.")
            for src in inputs:
                if src not in seen:
                    raise CrewConfigError(f"역할 '{name}'의 inputs '{src}'는 앞에 정의된 역할이어야 합니다.")
            inputs = tuple(inputs)
        seen.add(name)
        roles.append(RoleConfig(name=name, system_prompt=prompt, kind=str(raw.get("kind") or "step"), inputs=inputs))

    max_revisions = data.get("max_revisions", 1)
    if not isinstance(max_revisions, int) or isinstance(max_revisions, bool) or max_revisions < 0:
        raise CrewConfigError("max_revisions는 0 이상의 정수여야 합니다.")
    return CrewConfig(roles=tuple(roles), model=str(data.get("model") or DEFAULT_MODEL), max_revisions=max_revisions)


class CrewPipeline:
    """역할을 순서대로 실행한다.

    각 역할의 입력은 "질문" + inputs에 적힌 앞 역할들의 출력이다.
    (inputs를 생략하면 바로 앞 역할의 출력만, 첫 역할은 질문만.)

    검토자 역할(kind "reviewer")은 출력 첫 줄로 PASS/FIX를 판정한다 (알 수 없으면 Fail-Closed로 탈락).
    탈락하면 앞에서 가장 가까운 작성자가 (질문 + 이전 초안 + 검토 의견)으로 고쳐 쓰고(writer#2) 다시
    검토받는다(reviewer#2). 고쳐 쓰기는 config.max_revisions번까지이며, 그래도 탈락이면 이후 역할을
    실행하지 않고 멈춘다 (halted).

    on_step_complete는 단계 하나가 끝날 때마다 불린다 (TUI 갱신용).
    runs_dir를 주면 실행이 끝나거나 멈출 때 그 폴더에 기록 파일을 남긴다.
    """

    def __init__(
        self,
        config: CrewConfig,
        provider: LLMProvider,
        on_step_complete: Callable[[StepResult], None] | None = None,
        runs_dir: str | Path | None = None,
    ) -> None:
        self.config = config
        self.provider = provider
        self.on_step_complete = on_step_complete
        self.runs_dir = Path(runs_dir) if runs_dir is not None else None

    @classmethod
    def from_yaml(cls, path: str | Path, provider: LLMProvider, **kwargs) -> CrewPipeline:
        return cls(load_crew_config(path), provider, **kwargs)

    def build_input(self, question: str, role: RoleConfig, outputs: dict[str, str]) -> str:
        """역할에게 줄 입력 글자를 만든다."""
        if role.inputs is None:
            previous = list(outputs)[-1:]  # 바로 앞 역할 (없으면 빈 목록)
        else:
            previous = list(role.inputs)
        parts = [f"[질문]\n{question}"]
        parts += [f"[{name}의 출력]\n{outputs[name]}" for name in previous]
        return "\n\n".join(parts)

    def build_rewrite_input(self, question: str, previous_draft: str, feedback: str) -> str:
        """고쳐 쓰기 입력: 처음 질문 + 이전 초안 + 검토 의견."""
        return (
            f"[질문]\n{question}\n\n"
            f"[이전 초안]\n{previous_draft}\n\n"
            f"[검토 의견]\n{feedback}\n\n"
            "검토 의견이 지적한 곳만 고쳐 이전 초안을 다시 쓰세요. 새로운 정보나 연락처를 더하지 마세요."
        )

    def _execute(self, result: CrewRunResult, role: RoleConfig, label: str, user_input: str) -> StepResult:
        """단계 하나를 실행해 결과에 더한다. label은 writer, reviewer#2처럼 기록에 남는 이름."""
        started = time.perf_counter()
        try:
            output = self.provider.complete(label, role.system_prompt, user_input)
            status = "ok"
        except Exception as e:  # 한 단계가 실패하면 멈추고 기록한다 (키는 가린다)
            output = redact(f"{type(e).__name__}: {e}")
            status = "error"
        step = StepResult(
            role=label,
            input=user_input,
            output=output,
            elapsed_sec=round(time.perf_counter() - started, 3),
            status=status,
        )
        if status == "ok" and role.is_reviewer:
            step.passed, step.decision = parse_review(output)
        result.steps.append(step)
        if self.on_step_complete:
            self.on_step_complete(step)
        return step

    def _revise(
        self,
        result: CrewRunResult,
        question: str,
        writer: RoleConfig | None,
        reviewer: RoleConfig,
        outputs: dict[str, str],
        review: StepResult,
    ) -> bool:
        """탈락한 검토 뒤의 고쳐 쓰기. 결국 통과하면 True, 아니면 False (result에 이유가 적힘)."""
        if writer is not None:
            for n in range(2, self.config.max_revisions + 2):
                rewrite = self._execute(
                    result, writer, f"{writer.name}#{n}", self.build_rewrite_input(question, outputs[writer.name], review.output)
                )
                if rewrite.status != "ok":
                    result.final_status = "error"
                    return False
                outputs[writer.name] = rewrite.output
                review = self._execute(result, reviewer, f"{reviewer.name}#{n}", self.build_input(question, reviewer, outputs))
                if review.status != "ok":
                    result.final_status = "error"
                    return False
                outputs[reviewer.name] = review.output
                if review.passed:
                    return True
        result.final_status = "halted"  # 고쳐 쓸 작성자가 없거나, 한도 안에 통과하지 못함 (Fail-Safe)
        result.halted = True
        return False

    def run(self, question: str) -> CrewRunResult:
        result = CrewRunResult(question=question, started_at=datetime.now().isoformat(timespec="seconds"))
        outputs: dict[str, str] = {}
        roles = self.config.roles
        for index, role in enumerate(roles):
            step = self._execute(result, role, role.name, self.build_input(question, role, outputs))
            if step.status != "ok":
                result.final_status = "error"
                break
            outputs[role.name] = step.output
            if role.is_reviewer and not step.passed:
                writer = next((r for r in reversed(roles[:index]) if r.is_writer), None)
                if not self._revise(result, question, writer, role, outputs, step):
                    break
        self._save_log(result)
        return result

    def _save_log(self, result: CrewRunResult) -> None:
        if self.runs_dir is None:
            return
        try:
            path = save_run_log(result, self.runs_dir, self.config.model, self.config.max_revisions)
            result.log_path = str(path)
        except OSError as e:  # 기록 실패가 실행 결과를 가리지 않게 한다
            result.log_error = redact(f"{type(e).__name__}: {e}")
