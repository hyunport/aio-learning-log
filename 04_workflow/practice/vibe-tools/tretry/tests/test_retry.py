from tretry.retry import Outcome, Policy, run_with_retry


def test_two_failures_then_success_and_backoff():
    outcomes = iter([Outcome(False, True, "x"), Outcome(False, True, "x"), Outcome(True, True, output="yes")])
    waits = []
    result = run_with_retry(lambda _: next(outcomes), Policy(), sleep=waits.append, clock=lambda: 0)
    assert result.ok and len(result.attempts) == 3 and waits == [0.5, 1.0]


def test_cap_and_jitter():
    waits = []
    run_with_retry(lambda _: Outcome(False, True), Policy(5, 1, 4), sleep=waits.append, rand=lambda: 0, clock=lambda: 0)
    assert waits == [1, 2, 4, 4]
    waits = []
    run_with_retry(lambda _: Outcome(False, True), Policy(3, 0.5, 30, 0.5), sleep=waits.append, rand=lambda: 1, clock=lambda: 0)
    assert waits == [0.25, 0.5]


def test_not_retryable_never_falls_back():
    calls = []
    result = run_with_retry(lambda _: Outcome(False, False, "missing"), Policy(), fallback=lambda: calls.append(1), clock=lambda: 0)
    assert result.stopped == "not-retryable" and len(result.attempts) == 1 and not calls


def test_fallback_success_and_failure():
    result = run_with_retry(lambda _: Outcome(False, True), Policy(1), fallback=lambda: Outcome(True, False, output="cached"), clock=lambda: 0)
    assert result.ok and result.used_fallback and result.output == "cached"
    result = run_with_retry(lambda _: Outcome(False, True), Policy(1), fallback=lambda: Outcome(False, False), clock=lambda: 0)
    assert not result.ok and result.used_fallback


def test_wait_uses_exponential_policy():
    assert Policy(tries=5, backoff=1, max_wait=4).wait(4, 0.0) == 4


def test_deadline_stops_before_waiting_past_the_limit():
    now = [0.0]
    waits = []

    def attempt(_):
        now[0] += 3
        return Outcome(False, True, "timeout")

    def sleep(seconds):
        waits.append(seconds)
        now[0] += seconds

    result = run_with_retry(attempt, Policy(5, 1, 30), deadline=7,
                            sleep=sleep, clock=lambda: now[0])
    assert result.stopped == "deadline" and len(result.attempts) == 2
    assert waits == [1]


def test_deadline_clamps_each_attempt_timeout_to_remaining_time():
    now = [0.0]
    timeouts = []

    def attempt(timeout):
        timeouts.append(timeout)
        now[0] += timeout
        return Outcome(False, True, "timeout")

    result = run_with_retry(attempt, Policy(4), timeout=3, deadline=5,
                            sleep=lambda seconds: now.__setitem__(0, now[0] + seconds),
                            clock=lambda: now[0])
    assert result.stopped == "deadline"
    assert timeouts == [3, 1.5]
