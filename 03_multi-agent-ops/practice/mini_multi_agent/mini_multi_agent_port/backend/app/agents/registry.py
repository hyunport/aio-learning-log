"""개별 파일에 선언된 Agent를 등록하고 ID로 조회한다."""
from app.agents.models import AgentProfile
from app.agents.budget_agent import BUDGET_AGENT
from app.agents.itinerary_agent import ITINERARY_AGENT
from app.agents.place_agent import PLACE_AGENT
from app.agents.lodging_agent import LODGING_AGENT
from app.agents.safety_agent import SAFETY_AGENT
from app.agents.weather_agent import WEATHER_AGENT
from app.agents.support_analyst_agent import SUPPORT_ANALYST_AGENT
from app.agents.support_writer_agent import SUPPORT_WRITER_AGENT
from app.agents.loader import load_codex_prompt_agents, load_practice_guide_agents
from app.agents.supervisor_agent import SUPERVISOR_AGENT
from app.agents.codex_prompt_supervisor_agent import CODEX_PROMPT_SUPERVISOR_AGENT

_PROFILES = (
    WEATHER_AGENT, PLACE_AGENT, LODGING_AGENT, BUDGET_AGENT, SAFETY_AGENT, ITINERARY_AGENT,
    SUPPORT_ANALYST_AGENT, SUPPORT_WRITER_AGENT,
    SUPERVISOR_AGENT, CODEX_PROMPT_SUPERVISOR_AGENT,
)
AGENTS = {
    **{agent.agent_id: agent for agent in _PROFILES},
    **load_practice_guide_agents(),
    **load_codex_prompt_agents(),
}


def get_agent(agent_id: str) -> AgentProfile:
    if agent_id not in AGENTS:
        raise ValueError(f"등록되지 않은 Agent입니다: {agent_id}")
    return AGENTS[agent_id]
