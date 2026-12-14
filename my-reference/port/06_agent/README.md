# Agent

| 파일 | 이 파일에서 배우는 내용 |
|---|---|
| `01_tool_definition.py` | 도구의 이름·설명·입력 계약 정의 |
| `02_tool_selection.py` | 사용자 요청에 맞는 도구와 인자를 결정하는 과정 |
| `03_agent_loop.py` | 모델 판단→도구 실행→결과 전달→최종 응답 반복 |
| `04_memory.py` | 현재 실행 상태와 장기 사용자 정보를 분리하는 방법 |
| `05_human_approval.py` | 위험 작업을 보류하고 승인 후 재개하는 상태 전이 |
| `06_evaluation.py` | 정답·도구·안전 기준으로 실행 결과를 평가하는 방법 |
| `07_missing_arguments.py` | 필수 Tool 인자가 없을 때 사용자에게 다시 묻는 방법 |
| `08_safe_tool_execution.py` | Schema·권한·Timeout을 확인한 뒤 Tool을 실행하는 방법 |
| `09_persistent_approval.py` | 승인 대기 상태를 SQLite에 저장하고 재개하는 방법 |
| `10_two_stage_approval.py` | 제안 확인과 최종 실행을 분리하는 2단계 승인 |
| `11_self_reflection.py` | 결과를 평가하고 수정 전략을 선택하는 제한 반복 |
| `langgraph/01_state_graph.py` | State·Node·조건 Edge로 같은 흐름을 표현하는 방법 |
| `tests/test_safety.py` | 위험도와 승인 정책 테스트 |

`03_agent_loop.py`는 Fake Model을 포함해 API 키 없이 전체 흐름을 실행할 수 있습니다. 실제 모델 연결 시 같은 `next_turn` 계약만 구현합니다.
