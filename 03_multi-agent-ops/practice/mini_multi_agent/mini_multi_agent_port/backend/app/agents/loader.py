"""03 Supervisor 실습처럼 YAML Worker를 AgentProfile로 변환한다."""

from pathlib import Path

import yaml

from app.agents.models import AgentProfile


DEFINITION_FILE = Path(__file__).resolve().parent / "definitions" / "practice_guide_workers.yaml"
CODEX_PROMPT_DEFINITION_FILE = Path(__file__).resolve().parent / "definitions" / "codex_prompt_workers.yaml"


def _load_worker_agents(path: Path) -> dict[str, AgentProfile]:
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    agents: dict[str, AgentProfile] = {}
    for agent_id, config in document["workers"].items():
        agents[agent_id] = AgentProfile(
            agent_id=agent_id,
            name=config["name"],
            goal=config["goal"],
            description=config["description"],
            example_question=config["example_question"],
            instructions=config["instructions"].strip(),
            provider=config["provider"],
            output_contract=config["output_contract"],
            allowed_tools=frozenset(config.get("allowed_tools", [])),
        )
    return agents


def load_practice_guide_agents() -> dict[str, AgentProfile]:
    return _load_worker_agents(DEFINITION_FILE)


def load_codex_prompt_agents() -> dict[str, AgentProfile]:
    return _load_worker_agents(CODEX_PROMPT_DEFINITION_FILE)
