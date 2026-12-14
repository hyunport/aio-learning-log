"""필수 검증 결과가 모두 통과할 때만 Release를 허용한다."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ReleaseEvidence:
    tests_passed: bool
    security_passed: bool
    compose_valid: bool
    readiness_passed: bool
    rollback_prepared: bool


def release_decision(evidence: ReleaseEvidence) -> tuple[bool, list[str]]:
    failed = [name for name, passed in evidence.__dict__.items() if not passed]
    return not failed, failed

