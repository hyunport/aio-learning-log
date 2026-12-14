"""구조화 로그에 Trace ID와 Agent 이름을 항상 포함한다."""

import json
import logging
import time
import uuid
from contextlib import contextmanager

logger = logging.getLogger("multi_agent")


@contextmanager
def trace(agent: str, trace_id: str | None = None):
    current_id = trace_id or str(uuid.uuid4())
    started = time.perf_counter()
    try:
        yield current_id
        status = "ok"
    except Exception:
        status = "error"
        raise
    finally:
        logger.info(json.dumps({"trace_id": current_id, "agent": agent, "status": status, "duration_ms": round((time.perf_counter() - started) * 1000, 2)}))

