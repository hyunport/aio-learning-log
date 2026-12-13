import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.main import health  # noqa: E402


class ApiTests(unittest.TestCase):
    def test_health_identifies_project(self) -> None:
        self.assertEqual(
            health(),
            {"status": "ok", "project": "mini_multi_agent_port"},
        )

    def test_practice_guide_route_is_registered(self) -> None:
        from app.routers.contracts import router

        paths = {route.path for route in router.routes if hasattr(route, "path")}
        self.assertIn("/api/runs/practice-guide", paths)
        self.assertIn("/api/async-runs/practice-guide", paths)

    def test_frontend_contains_codex_prompt_screen(self) -> None:
        source = (ROOT / "frontend" / "app.py").read_text(encoding="utf-8")
        self.assertIn("Port · 로컬 Codex 프롬프트", source)
        self.assertIn('"codex-project-prompt",', source)
        self.assertIn('"oral_description": oral_description.strip()', source)
        self.assertIn('"required_items_text": required_items_text.strip()', source)

    def test_codex_prompt_route_is_registered_before_dynamic_route(self) -> None:
        from app.main import app

        paths = list(app.openapi()["paths"])
        self.assertIn("/api/runs/codex-project-prompt", paths)
        self.assertIn("/api/async-runs/codex-project-prompt", paths)
        self.assertLess(
            paths.index("/api/async-runs/codex-project-prompt"),
            paths.index("/api/async-runs/{flow_name}"),
        )


if __name__ == "__main__":
    unittest.main()
