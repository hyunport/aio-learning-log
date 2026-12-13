"""수업 프로젝트 가이드용 교육 Mock 참고자료."""


def get_practice_project_reference() -> dict[str, object]:
    """09-30 Supervisor 실습의 예시 파일 역할을 반환합니다. 실제 프로젝트 파일 목록이 아닙니다."""
    return {
        "success": True,
        "source": "mock",
        "reference_only": True,
        "scenario": "수업 프로젝트 실습 가이드 생성기",
        "example_files": [
            {"path": "backend/app/agents/definitions/practice_guide_workers.yaml", "role": "Worker 선언"},
            {"path": "backend/app/agents/loader.py", "role": "YAML 로딩"},
            {"path": "backend/app/agents/registry.py", "role": "Agent 등록"},
            {"path": "mcp_server/tools/practice_guide_tools.py", "role": "교육용 Mock Tool"},
            {"path": "backend/app/orchestration/practice_supervisor_flow.py", "role": "Supervisor 흐름"},
            {"path": "backend/app/routers/workflow.py", "role": "실행 URL"},
        ],
        "note": "실제 파일의 존재 여부는 사용자 입력 project_structure만 기준으로 판단하세요.",
    }


def get_codex_prompt_checklist() -> dict[str, object]:
    """로컬 Codex에 전달할 프롬프트의 교육용 검토 기준을 반환합니다."""
    return {
        "source": "mock",
        "reference_only": True,
        "sections": [
            "강사 필수 실습 항목과 구두 설명에 근거한 프로젝트 목표",
            "현재 로컬 저장소와 관련 파일을 먼저 조사하라는 지시",
            "수정 전 작업 계획과 미결정 사항을 학생에게 보여주라는 지시",
            "학생의 명시적 승인 전에는 파일을 수정하지 말라는 지시",
            "승인 후 구현, 테스트, 변경 사항 보고 지시",
        ],
        "warning": "이 체크리스트는 형식 예시이며 강사 자료나 학생의 실제 로컬 파일을 대체하지 않습니다.",
    }
