# Multi-agent

| 파일 | 이 파일에서 배우는 내용 |
|---|---|
| `contracts.py` | Agent 간 입력·출력 계약을 고정하는 방법 |
| `providers.py` | 실제 모델과 Fake 모델을 같은 계약으로 교체하는 방법 |
| `router.py` | 요청의 종류에 따라 담당 Agent를 선택하는 기준 |
| `orchestrator.py` | 순차·병렬 실행과 최종 결과 조합 |
| `safety.py` | 역할마다 허용된 작업을 제한하는 방법 |
| `observability.py` | 하나의 요청을 Trace ID로 연결해 기록하는 방법 |
| `tests/test_workflow.py` | 외부 모델 없이 전체 협업 흐름을 검증하는 방법 |
| `09_supervisor.py` | Supervisor가 실행 계획과 담당 Agent를 결정하는 방법 |
| `10_workflow_patterns.py` | 순차 실행과 병렬 실행을 선택하는 기준 |
| `11_handoff.py` | 최소 Context와 작업 소유권을 다음 Agent에 전달하는 방법 |
| `12_partial_failure.py` | 일부 Agent 실패를 보존하면서 가능한 결과를 반환하는 방법 |
| `13_evaluator_reviser.py` | 작성 결과를 평가하고 제한 횟수만 수정하는 방법 |
| `14_guardrails.py` | Injection 방어, 멱등성, 역할별 Context 접근 제한 |

Agent는 단순히 여러 개 만드는 것이 아니라 역할, 계약, 실패 책임이 분리될 때 사용합니다.

`router.py`는 미리 정한 분류 기준으로 담당자를 선택하고, `09_supervisor.py`는 현재 결과를 보고 다음 작업까지 결정합니다. 단순 분류에는 Router, 동적인 작업 계획에는 Supervisor를 사용합니다.

