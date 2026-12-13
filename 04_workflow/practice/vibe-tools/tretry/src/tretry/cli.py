"""Command line interface for tretry."""

from __future__ import annotations

import json
import sys
import time
import uuid
from dataclasses import asdict
from pathlib import Path

from . import runners
from .log import Logger, breaker_open, read_log, stats
from .retry import Outcome, Policy, Result, run_with_retry

USAGE = ("usage: tretry [--tries N --backoff S --max-wait S --jitter N --timeout S --deadline S "
         "--breaker N --fallback CMD --log FILE --json] -- <command> | "
         "tretry [options] http METHOD URL [HTTP options] | tretry stats [--json] [--log FILE]")


class UsageError(Exception):
    pass


def _parse(argv: list[str]) -> tuple[dict, str, list[str]]:
    options: dict = {"tries": 3, "backoff": 0.5, "max_wait": 30.0, "jitter": 0.0, "timeout": None,
                     "deadline": None, "breaker": 5, "fallback": None, "json": False, "log": None}
    numeric = {"--tries": ("tries", int), "--backoff": ("backoff", float), "--max-wait": ("max_wait", float),
               "--jitter": ("jitter", float), "--timeout": ("timeout", float),
               "--deadline": ("deadline", float), "--breaker": ("breaker", int)}
    index = 0
    while index < len(argv):
        token = argv[index]
        if token == "http":
            return options, "http", argv[index + 1:]
        if token == "--":
            command = argv[index + 1:]
            if not command:
                raise UsageError
            return options, "command", command
        if token in ("--json",):
            options["json"] = True
            index += 1
            continue
        if token in numeric or token in ("--fallback", "--log"):
            if index + 1 >= len(argv):
                raise UsageError
            try:
                if token in numeric:
                    key, converter = numeric[token]
                    options[key] = converter(argv[index + 1])
                else:
                    options["fallback" if token == "--fallback" else "log"] = argv[index + 1]
            except ValueError as exc:
                raise UsageError from exc
            index += 2
            continue
        raise UsageError
    raise UsageError


def _parse_http(args: list[str], options: dict) -> tuple[str, str, bytes | None, dict[str, str], str | None, str | None]:
    if len(args) < 2:
        raise UsageError
    method, url = args[:2]
    body: bytes | None = None
    headers: dict[str, str] = {}
    idem_key = None
    body_key = None
    index = 2
    while index < len(args):
        token = args[index]
        numeric_options = {"--tries": ("tries", int), "--backoff": ("backoff", float),
                           "--max-wait": ("max_wait", float), "--jitter": ("jitter", float),
                           "--timeout": ("timeout", float), "--deadline": ("deadline", float),
                           "--breaker": ("breaker", int)}
        if token == "--json":
            options["json"] = True
            index += 1
            continue
        if token in numeric_options or token in ("--fallback", "--log"):
            if index + 1 >= len(args):
                raise UsageError
            value = args[index + 1]
            try:
                if token in numeric_options:
                    key, converter = numeric_options[token]
                    options[key] = converter(value)
                else:
                    options["fallback" if token == "--fallback" else "log"] = value
            except ValueError as exc:
                raise UsageError from exc
            index += 2
            continue
        if token not in ("--body", "--header", "--idem-key", "--body-key") or index + 1 >= len(args):
            raise UsageError
        value = args[index + 1]
        if token == "--body":
            if body is not None:
                raise UsageError
            if value.startswith("@"):
                try:
                    raw = Path(value[1:]).expanduser().read_text(encoding="utf-8")
                except OSError as exc:
                    raise UsageError from exc
            else:
                raw = value
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise UsageError from exc
            body = json.dumps(parsed, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        elif token == "--header":
            if ":" not in value:
                raise UsageError
            key, header_value = value.split(":", 1)
            if not key.strip():
                raise UsageError
            headers[key.strip()] = header_value.strip()
        elif token == "--idem-key":
            if idem_key is not None:
                raise UsageError
            idem_key = uuid.uuid4().hex if value == "auto" else value
        else:
            if body_key is not None:
                raise UsageError
            body_key = value
        index += 2
    if body_key and not idem_key:
        raise UsageError
    if body_key:
        try:
            parsed = json.loads(body or b"null")
        except json.JSONDecodeError as exc:
            raise UsageError from exc
        if not isinstance(parsed, dict):
            raise UsageError
        parsed[body_key] = idem_key
        body = json.dumps(parsed, ensure_ascii=False).encode("utf-8")
    if idem_key:
        headers["Idempotency-Key"] = idem_key
    return method.upper(), url, body, headers, idem_key, body_key


def _execute(options: dict, kind: str, target: str, attempt_fn, fallback_fn=None) -> int:
    started = time.monotonic()
    run_id = str(uuid.uuid4())
    attempt_rows: list[tuple[int, Outcome, float, float, float]] = []
    last_start = started
    fallback_timing: dict[str, float] = {}

    def attempt(timeout):
        nonlocal last_start
        index = len(attempt_rows) + 1
        last_start = time.monotonic()
        outcome = attempt_fn(timeout)
        duration = time.monotonic() - last_start
        delay = outcome.retry_after if outcome.retry_after is not None else 0
        attempt_rows.append((index, outcome, last_start - started, duration, delay))
        symbol = "✔" if outcome.ok else "✘"
        detail = "ok" if outcome.ok else outcome.error
        print(f"#{index}  {last_start - started:.2f}s  {symbol} {detail} · {duration:.2f}s", file=sys.stderr)
        return outcome

    def on_attempt(index, outcome, duration, waited):
        old = attempt_rows[index - 1]
        attempt_rows[index - 1] = (*old[:4], waited)

    try:
        policy = Policy(options["tries"], options["backoff"], options["max_wait"], options["jitter"])
        if options["timeout"] is not None and options["timeout"] <= 0:
            raise ValueError
        if options["deadline"] is not None and options["deadline"] < 0:
            raise ValueError
        if options["breaker"] < 0:
            raise ValueError
    except ValueError:
        raise UsageError

    def measured_fallback() -> Outcome:
        fallback_started = time.monotonic()
        outcome = fallback_fn()
        fallback_timing["started"] = fallback_started - started
        fallback_timing["seconds"] = time.monotonic() - fallback_started
        return outcome

    effective_fallback = measured_fallback if fallback_fn else None
    if options["breaker"] and breaker_open(read_log(options["log"]), target, options["breaker"]):
        fallback_outcome = effective_fallback() if effective_fallback else None
        result = Result(
            ok=bool(fallback_outcome and fallback_outcome.ok), stopped="breaker", attempts=[],
            used_fallback=fallback_outcome is not None,
            output=fallback_outcome.output if fallback_outcome and fallback_outcome.ok else "",
            seconds=time.monotonic() - started,
        )
        print("breaker open", file=sys.stderr)
    else:
        result = run_with_retry(attempt, policy, fallback=effective_fallback, on_attempt=on_attempt,
                                timeout=options["timeout"], deadline=options["deadline"])
    exit_code = 0 if result.ok else (3 if result.stopped == "not-retryable" else 1)
    label = "ok by the fallback" if result.ok and result.used_fallback else ("ok" if result.ok else result.stopped)
    logger = Logger(options["log"])
    if result.stopped == "breaker":
        logger.write(run=run_id, kind=kind, target=target, attempt=0,
                     started=fallback_timing.get("started", 0), seconds=fallback_timing.get("seconds", 0),
                     ok=result.ok, error="" if result.ok else "breaker open", fallback=result.used_fallback,
                     final=True, result="breaker")
    else:
        for row_index, (index, outcome, offset, duration, delay) in enumerate(attempt_rows):
            is_final = row_index == len(attempt_rows) - 1 and not result.used_fallback
            logger.write(run=run_id, kind=kind, target=target, attempt=index, started=offset, seconds=duration,
                         ok=outcome.ok, error=outcome.error, status=outcome.status, waited=delay,
                         final=is_final, result=result.stopped if is_final else "")
    if result.used_fallback:
        if result.stopped != "breaker":
            logger.write(run=run_id, kind=kind, target=target, attempt=0,
                     started=fallback_timing.get("started", time.monotonic() - started),
                     seconds=fallback_timing.get("seconds", 0), ok=result.ok,
                     error="" if result.ok else "fallback failed", fallback=True, final=True, result=label)
        print(f"fallback: {'ok' if result.ok else 'failed'}", file=sys.stderr)
    print(f"result: {label} · {len(result.attempts)} tries · {result.seconds:.2f}s", file=sys.stderr)
    if options["json"]:
        print(json.dumps({"exit_code": exit_code, "result": label, "stopped": result.stopped,
                          "attempts": [asdict(item) for item in result.attempts], "fallback": result.used_fallback,
                          "seconds": result.seconds, "output": result.output}, ensure_ascii=False))
    elif result.output:
        sys.stdout.write(result.output)
    return exit_code


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv in (["--help"], ["-h"]):
        print(USAGE)
        return 0
    if argv and argv[0] == "stats":
        path = None
        as_json = False
        index = 1
        try:
            while index < len(argv):
                if argv[index] == "--json":
                    as_json = True
                    index += 1
                elif argv[index] == "--log" and index + 1 < len(argv):
                    path = argv[index + 1]
                    index += 2
                else:
                    raise UsageError
        except UsageError:
            print(USAGE, file=sys.stderr)
            return 2
        data = stats(read_log(path))
        if as_json:
            print(json.dumps(data, ensure_ascii=False))
        elif not data:
            print("No runs recorded.")
        else:
            print("Target | Runs | Ok% | Tries/run | Failed | Fallbacks | P95s")
            for item in data:
                print(f"{item['target']} | {item['runs']} | {item['ok_percent']}% | {item['tries_per_run']:.2f} | "
                      f"{item['failed']} | {item['fallbacks']} | {item['p95_seconds']:.2f}")
        return 0
    if argv and argv[0] == "log":
        path = None
        if len(argv) == 3 and argv[1] == "--log":
            path = argv[2]
        elif len(argv) != 1:
            print(USAGE, file=sys.stderr)
            return 2
        from .app import TretryLogApp
        TretryLogApp(path).run()
        return 0
    try:
        options, kind, args = _parse(argv)
        if kind == "http":
            method, url, body, headers, _, _ = _parse_http(args, options)
            options["timeout"] = options["timeout"] if options["timeout"] is not None else 10.0
            target = f"{method} {url}"
            return _execute(options, "http", target,
                            lambda timeout: runners.http(method, url, body, headers, timeout),
                            runners.fallback(options["fallback"]) if options["fallback"] is not None else None)
        command = args
        target = " ".join(command)
        return _execute(options, "command", target,
                        lambda timeout: runners.command(command, timeout),
                        runners.fallback(options["fallback"]) if options["fallback"] is not None else None)
    except (UsageError, ValueError):
        print(USAGE, file=sys.stderr)
        print("put the command after --", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
