"""Execution-agnostic retry engine."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Policy:
    tries: int = 3
    backoff: float = 0.5
    max_wait: float = 30
    jitter: float = 0

    def __post_init__(self) -> None:
        if self.tries < 1:
            raise ValueError("tries must be at least 1")
        if self.backoff < 0 or self.max_wait < 0:
            raise ValueError("backoff and max_wait must be non-negative")
        if not 0 <= self.jitter <= 1:
            raise ValueError("jitter must be between 0 and 1")

    def wait(self, i: int, r: float) -> float:
        base = min(self.backoff * (2 ** (i - 1)), self.max_wait)
        return base * (1 - self.jitter * min(1.0, max(0.0, r)))


@dataclass
class Outcome:
    ok: bool
    retryable: bool
    error: str = ""
    status: int | None = None
    retry_after: float | None = None
    output: str = ""


@dataclass
class Result:
    ok: bool
    stopped: str
    attempts: list[Outcome]
    used_fallback: bool
    output: str
    seconds: float


def run_with_retry(
    attempt: Callable[[float | None], Outcome],
    policy: Policy,
    *,
    fallback: Callable[[], Outcome] | None = None,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
    rand: Callable[[], float] = __import__("random").random,
    on_attempt: Callable[[int, Outcome, float, float], None] | None = None,
    timeout: float | None = None,
    deadline: float | None = None,
) -> Result:
    started = clock()
    deadline_at = started + deadline if deadline is not None else None
    outcomes: list[Outcome] = []
    for index in range(1, policy.tries + 1):
        remaining = deadline_at - clock() if deadline_at is not None else None
        if remaining is not None and remaining <= 0:
            return Result(False, "deadline", outcomes, False, "", max(0.0, clock() - started))
        if timeout is not None and remaining is not None:
            attempt_timeout = min(timeout, remaining)
        elif timeout is not None:
            attempt_timeout = timeout
        else:
            attempt_timeout = remaining
        attempt_started = clock()
        outcome = attempt(attempt_timeout)
        duration = max(0.0, clock() - attempt_started)
        outcomes.append(outcome)
        delay = 0.0
        if not outcome.ok and outcome.retryable and index < policy.tries:
            delay = outcome.retry_after if outcome.retry_after is not None else policy.wait(index, rand())
            delay = min(max(0.0, delay), policy.max_wait)
        if deadline_at is not None and clock() > deadline_at:
            if on_attempt:
                on_attempt(index, outcome, duration, 0.0)
            return Result(False, "deadline", outcomes, False, "", max(0.0, clock() - started))
        if delay and deadline_at is not None and clock() + delay > deadline_at:
            if on_attempt:
                on_attempt(index, outcome, duration, 0.0)
            return Result(False, "deadline", outcomes, False, "", max(0.0, clock() - started))
        if on_attempt:
            on_attempt(index, outcome, duration, delay)
        if outcome.ok:
            return Result(True, "ok", outcomes, False, outcome.output, max(0.0, clock() - started))
        if not outcome.retryable:
            return Result(False, "not-retryable", outcomes, False, "", max(0.0, clock() - started))
        if index < policy.tries:
            if delay:
                sleep(delay)

    stopped = "exhausted"
    used_fallback = fallback is not None
    output = ""
    ok = False
    if fallback is not None:
        fallback_result = fallback()
        output = fallback_result.output if fallback_result.ok else ""
        ok = fallback_result.ok
    return Result(ok, stopped, outcomes, used_fallback, output, max(0.0, clock() - started))
