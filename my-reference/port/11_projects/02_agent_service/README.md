# Agent Service

## 이 프로젝트에서 배우는 내용

LangGraph Agent가 일정 조회·빈 시간 탐색·메시지 생성 Tool을 선택하고, 결과를 검토해 수정하거나 종료하는 흐름을 학습합니다.

## 파일별 학습 내용

| 파일 | 이 파일에서 배우는 내용 |
|---|---|
| `workflow.py` | State, Multi-tool, 조건 분기, Reflection, 반복 제한 |
| `backend.py` | LangGraph 실행을 FastAPI로 제공하는 방법 |
| `test_workflow.py` | 정상·정보 부족·일정 충돌·Tool 오류 시나리오 |

처음에는 결과가 예측 가능한 Mock Tool로 흐름을 완성합니다. 실제 Calendar API는 Tool 함수만 교체합니다.

