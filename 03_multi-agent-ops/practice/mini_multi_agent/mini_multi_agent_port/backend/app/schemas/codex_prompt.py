"""두 수업 자료에서 로컬 Codex용 프롬프트 하나를 만드는 계약."""

from typing import Literal

from pydantic import BaseModel, Field, model_validator


class CodexPromptRequest(BaseModel):
    oral_description: str = Field(min_length=20, max_length=30_000)
    required_items_text: str = Field(min_length=5, max_length=10_000)

    @model_validator(mode="after")
    def contains_two_nonempty_texts(self) -> "CodexPromptRequest":
        if not self.oral_description.strip() or not any(line.strip() for line in self.required_items_text.splitlines()):
            raise ValueError("구두 설명과 필수 실습 항목을 모두 입력하세요.")
        return self


class BriefRequirement(BaseModel):
    requirement_id: str = Field(min_length=1)
    description: str = Field(min_length=1)
    source_type: Literal["required_item", "oral_description"]
    source_item_index: int | None = Field(default=None, ge=0)
    source_evidence: str = Field(min_length=1)

    @model_validator(mode="after")
    def source_index_matches_type(self) -> "BriefRequirement":
        if (self.source_type == "required_item") != (self.source_item_index is not None):
            raise ValueError("필수 항목에만 source_item_index를 지정하세요.")
        return self


class ProjectBriefResult(BaseModel):
    agent_id: Literal["project_brief_agent"] = "project_brief_agent"
    project_goal: str = Field(min_length=1)
    requirements: list[BriefRequirement] = Field(min_length=1)
    open_questions: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def requirement_ids_are_unique(self) -> "ProjectBriefResult":
        ids = [item.requirement_id for item in self.requirements]
        if len(ids) != len(set(ids)):
            raise ValueError("requirement_id는 중복될 수 없습니다.")
        return self


class CodexPromptDraft(BaseModel):
    agent_id: Literal["codex_prompt_writer_agent"] = "codex_prompt_writer_agent"
    prompt_text: str = Field(min_length=80)
    covered_requirement_ids: list[str] = Field(min_length=1)


class CodexPromptReview(BaseModel):
    agent_id: Literal["codex_prompt_reviewer_agent"] = "codex_prompt_reviewer_agent"
    approved: bool
    feedback: list[str] = Field(default_factory=list)
    missing_requirement_ids: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def feedback_matches_approval(self) -> "CodexPromptReview":
        if self.approved and (self.feedback or self.missing_requirement_ids):
            raise ValueError("승인된 프롬프트에는 수정 피드백이 없어야 합니다.")
        if not self.approved and not self.feedback:
            raise ValueError("승인하지 않았다면 구체적인 피드백이 필요합니다.")
        return self


class CodexPromptSupervisorDecision(BaseModel):
    agent_id: Literal["codex_prompt_supervisor_agent"] = "codex_prompt_supervisor_agent"
    next_agent: Literal[
        "project_brief_agent",
        "codex_prompt_writer_agent",
        "codex_prompt_reviewer_agent",
        "finish",
    ]
    reason: str = Field(min_length=1)
