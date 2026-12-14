"""Allowlist·인자·Timeout을 통과한 Tool만 실행한다."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from importlib import import_module

missing_arguments = import_module("07_missing_arguments").missing_arguments


def execute_safely(agent: str, tool_name: str, arguments: dict, tools: dict[str, Callable], permissions: dict[str, set[str]], timeout_seconds: float = 3) -> dict:
    if tool_name not in permissions.get(agent, set()):
        return {"ok": False, "error": "permission_denied"}
    missing = missing_arguments(tool_name, arguments)
    if missing:
        return {"ok": False, "error": "missing_arguments", "missing": missing}
    try:
        with ThreadPoolExecutor(max_workers=1) as executor:
            result = executor.submit(tools[tool_name], **arguments).result(timeout=timeout_seconds)
        return {"ok": True, "result": result}
    except TimeoutError:
        return {"ok": False, "error": "timeout"}
    except Exception as error:
        return {"ok": False, "error": type(error).__name__}

