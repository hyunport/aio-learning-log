"""Deterministic prefix completion and true Damerau-Levenshtein correction."""
from __future__ import annotations

from .contracts import Completion, Suggestion
from .parser import normalize_command


def complete(prefix: str, commands: tuple[str, ...], *, limit: int = 8) -> tuple[Completion, ...]:
    if not isinstance(prefix, str) or not isinstance(limit, int) or isinstance(limit, bool) or limit <= 0:
        return ()
    prefix = prefix.strip().lower()
    if not prefix:
        return ()
    if normalize_command(prefix).error is not None:
        return ()
    return tuple(Completion(name) for name in sorted(set(commands)) if name.startswith(prefix))[:limit]


def damerau_levenshtein(left: str, right: str) -> int:
    """Unrestricted distance: insertion, deletion, replacement, adjacent transpose."""
    n, m = len(left), len(right)
    maximum = n + m
    d = [[0] * (m + 2) for _ in range(n + 2)]
    d[0][0] = maximum
    for i in range(n + 1):
        d[i + 1][0], d[i + 1][1] = maximum, i
    for j in range(m + 1):
        d[0][j + 1], d[1][j + 1] = maximum, j
    last: dict[str, int] = {}
    for i in range(1, n + 1):
        matched_column = 0
        for j in range(1, m + 1):
            previous_row = last.get(right[j - 1], 0)
            previous_column = matched_column
            cost = 1
            if left[i - 1] == right[j - 1]:
                cost, matched_column = 0, j
            d[i + 1][j + 1] = min(
                d[i][j] + cost, d[i + 1][j] + 1, d[i][j + 1] + 1,
                d[previous_row][previous_column] + (i - previous_row - 1) + 1 + (j - previous_column - 1),
            )
        last[left[i - 1]] = i
    return d[n + 1][m + 1]


def suggest(command: str, commands: tuple[str, ...], *, limit: int = 5,
            max_distance: int = 2) -> tuple[Suggestion, ...]:
    normalized = normalize_command(command)
    if normalized.error is not None or not isinstance(limit, int) or isinstance(limit, bool) or limit <= 0:
        return ()
    if not isinstance(max_distance, int) or isinstance(max_distance, bool) or max_distance < 0:
        return ()
    query = normalized.value or ""
    matches: list[Suggestion] = []
    for name in sorted(set(commands)):
        if name == query or abs(len(name) - len(query)) > max_distance:
            continue
        distance = damerau_levenshtein(query, name)
        if distance <= max_distance:
            matches.append(Suggestion(name, distance))
    return tuple(sorted(matches, key=lambda item: (item.distance, item.command))[:limit])
