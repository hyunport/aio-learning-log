"""변경 위험과 인프라 조건에 따라 배포 전략을 선택한다."""


def choose_strategy(*, high_risk: bool, parallel_environment: bool, gradual_traffic: bool) -> str:
    if high_risk and parallel_environment:
        return "blue-green"
    if gradual_traffic:
        return "canary"
    return "rolling"


STRATEGIES = {
    "rolling": "기존 Instance를 순서대로 교체합니다.",
    "blue-green": "신·구 환경을 함께 두고 Traffic을 전환합니다.",
    "canary": "일부 Traffic에 먼저 배포해 지표를 확인합니다.",
}

