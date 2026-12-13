"""03 실습 형식의 수업 프로젝트 가이드 Supervisor 실행 URL."""

from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks

from app.observability.tracker import RunTracker
from app.orchestration.practice_supervisor_flow import (
    execute_practice_supervisor_tracked,
    run_practice_supervisor,
)
from app.orchestration.codex_prompt_flow import execute_codex_prompt_tracked, run_codex_prompt
from app.schemas.contracts import PracticeGuideRequest
from app.schemas.codex_prompt import CodexPromptRequest


router = APIRouter(prefix="/api", tags=["Supervisor and Worker"])


@router.post("/runs/codex-project-prompt")
async def run_codex_project_prompt(request: CodexPromptRequest):
    return await run_codex_prompt(request)


@router.post("/async-runs/codex-project-prompt")
async def create_async_codex_project_prompt(
    request: CodexPromptRequest,
    background_tasks: BackgroundTasks,
):
    run_id = f"run-{uuid4().hex[:12]}"
    RunTracker(run_id, total_steps=34).start("Codex 프롬프트 생성 요청이 Queue에 등록되었습니다.")
    background_tasks.add_task(execute_codex_prompt_tracked, run_id, request)
    return {"run_id": run_id, "status": "queued"}


@router.post("/runs/practice-guide-supervisor", deprecated=True, summary="이전 5입력 가이드 흐름")
async def run_practice_guide_supervisor(request: PracticeGuideRequest):
    return await run_practice_supervisor(request)


@router.post("/async-runs/practice-guide-supervisor", deprecated=True, summary="이전 5입력 가이드 비동기 흐름")
async def create_async_practice_guide_supervisor(
    request: PracticeGuideRequest,
    background_tasks: BackgroundTasks,
):
    run_id = f"run-{uuid4().hex[:12]}"
    RunTracker(run_id, total_steps=22).start("Supervisor 실행 요청이 Queue에 등록되었습니다.")
    background_tasks.add_task(execute_practice_supervisor_tracked, run_id, request)
    return {"run_id": run_id, "status": "queued"}
