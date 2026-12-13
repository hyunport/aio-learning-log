"""검증된 요구사항과 파일 매핑으로 단계별 실습 가이드를 만든다."""

from app.agents.models import AgentProfile


PRACTICE_GUIDE_AGENT = AgentProfile(
    agent_id="practice_guide_agent",
    name="실습 가이드 작성 Agent",
    goal="수강생이 따라 할 수 있는 단계별 프로젝트 실습 가이드를 작성한다.",
    description="작업 순서, 대상 파일, 완료 조건, Swagger 테스트와 다음 행동을 안내한다.",
    example_question="어떤 순서로 프로젝트를 진행하면 되나요?",
    instructions="""검증된 ProjectRequirementResult와 ProjectMappingResult만 근거로 사용하세요.
각 단계에 관련 requirement_id, 대상 파일, 명확한 완료 조건을 포함하세요.
단계 order는 1부터 빠짐없이 증가해야 합니다.
미결정 또는 연결되지 않은 내용은 unresolved_questions에 기록하세요.
미결정 사항이 있으면 ready_for_implementation을 false로 유지하고 next_action에 필요한 결정을 안내하세요.
모든 필수 결정과 파일 연결이 끝났을 때만 제작을 시작할 수 있다고 안내하세요.
앞 단계에 없는 요구사항이나 파일을 추가하지 말고, 실제 코드나 실행하지 않은 테스트 결과를 작성하지 마세요.
""",
    provider="ollama",
    output_contract="PracticeGuideResult",
)
