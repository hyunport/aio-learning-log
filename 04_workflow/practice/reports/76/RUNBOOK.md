# 런북 (대응 절차) · 문의 일괄 접수

- 이름:
- 이 파일을 `my-work/RUNBOOK.md`로 복사해 채웁니다. **새벽 3시에 처음 보는 사람도 따라 할 수 있게** 씁니다.

## 1. 실패의 종류 (Lab 01 · 02)

### 1.1 기준 워크플로우에서 본 것 (Lab 01 예제 1)

| 한 일 | 사용자가 본 것 | 실제로 생긴 것 |
| --- | --- | --- |
| 빈 글이 섞인 3건 | HTTP 500 (`Error in workflow`) | 1번째·3번째 2건은 이미 접수됨 |
| `flaky`에서 2건 | HTTP 500 (`Error in workflow`) | 0건 (재시도 없음) |
| 정상 3건을 다시 | HTTP 200 (새 티켓 3개) | 중복 생성 (VPN 등 동일 문의 건이 2개씩 생김) |

### 1.2 고장 종류마다 (Lab 01 예제 3 · `cases/lab01-faults.json`)

| 고장 | 걸린 시간 | 결과 | 실제로 생긴 접수 건 |
| --- | --- | --- | --- |
| `flaky` | 6.0초 | `created: 2, failed: 0` (재시도로 성공) | 2건 |
| `error` | 4.5초 | `created: 0, failed: 3` (3번 재시도 모두 실패) | 0건 |
| `slow` | 12.7초 | `created: 0, failed: 3` (3초 timeout × 3회 초과) | 3건 (타임아웃으로 실패 처리했으나 8초 뒤 늦게 생성됨) |

### 1.3 그물 지도 (Lab 02 예제 3 · `cases/lab02-nets.json`)

| 실패 | 어떻게 알아채나 | 자동으로 하는 일 | 사람이 할 일 |
| --- | --- | --- | --- |
| 잘못된 항목 · 같은 id · 10건 넘음 | 결과의 `rejected` · 400 | 그 항목만 거절 · 전체 거절, 이유 | 요청한 사람에게 이유 전달 (요청 형식 수정 안내) |
| API가 잠깐 실패 | (없음) | 재시도 3번 | 없음 (자동 복구 확인) |
| API가 멈춤 | 알림 `high · dlq` (10분에 한 번) | DLQ에 넣음 | API 장애 점검 및 복구 후 재처리(`my-replay`) 실행 |
| DLQ도 멈춤 | 알림 `critical · dlq_down` (잃을 뻔한 id) | 결과 `dlq_saved: false` | 즉시 긴급 대응, 알림의 lost id 확인하여 수동 복구 |
| LLM이 멈춤 | 결과의 `unclassified` | 미분류로 접수 | OpenAI 키/API 상태 확인 및 미분류 건 수동 분류/처리 |
| 예상 못 한 오류 | 알림 `critical · unexpected` | Error Workflow | n8n 실행 로그 확인, 코드 버그 및 워크플로우 수정 |
| 세 번 넘게 실패 | 알림 `high · parked` | 재처리에서 뺌 | 해당 문의 내용 및 원인 분석 후 개별 수동 조치 |

### 1.4 알림 등급

| 등급 | 무엇 | 받으면 몇 분 안에 | 누가 |
| --- | --- | --- | --- |
| `critical` | 예상 못 한 버그(`unexpected`), DLQ 멈춤(`dlq_down`, 데이터 유실 위험) | 15분 안에 | 1차 온콜 담당자 |
| `high` | API 장애로 인한 DLQ 적재(`dlq`), 재처리 초과(`parked`) | 1시간 안에 (업무 시간) | 플랫폼 운영 담당자 |

## 2. 알림을 받으면 (순서대로)

1. `uv run tools/flow.py ops`로 고장 스위치 · DLQ · 알림 확인 (또는 `curl -s -XPOST localhost:5678/webhook/my-ops-status -d '{}'`)
2. 알림 종류 분기:
   - `critical · unexpected`: 에러 메시지(`message`) 및 실행 ID(`execution_id`) 확인 후 워크플로우 담당 개발자에게 보고
   - `critical · dlq_down`: 알림의 lost id들을 확인하여 데이터 유실 복구 및 DLQ 서비스 복구
   - `high · dlq`: 장애 원인 서비스(티켓 API 등) 상태 확인
3. 원인 서비스 복구 (실습에서는 `uv run tools/flow.py fault tickets ok`)
4. 고친 뒤 `curl -s -XPOST localhost:5678/webhook/my-replay -d '{}'` (재처리)
5. `ops`로 DLQ가 비었는지, 접수 건이 **중복 없이** 생겼는지 확인

**하지 말 것**:

- 장애 상태에서 `uv run tools/flow.py ops --reset`이나 DLQ 삭제를 실행하지 말 것 (미처리된 요청이 영구 삭제됨)
- `critical · unexpected` 알림 건을 재처리만으로 해결하려고 시도하지 말 것 (코드 버그는 재처리해도 반복 실패함)

## 3. 장애 연습 기록 (Lab 03 예제 2 · `cases/lab03-drill.json`)

| 단계 | 한 일 | 본 것 | 걸린 시간 |
| --- | --- | --- | --- |
| 장애 시작 | `fault tickets error`, `batch-two`, `nightly-report` | `failed: 2`, `HTTP 500` | 약 3초 |
| 알아챔 | `uv run tools/flow.py ops` | DLQ 2건, high 알림 1개, critical 알림 1개 | 약 5초 |
| 원인 | 알림 내용 및 에러 메시지 확인 | tickets 서비스 장애 + nightly-report 버그 | 약 5초 |
| 고침 | `uv run tools/flow.py fault tickets ok` | fault switch 복구 | 약 2초 |
| 재처리 · 확인 | `call my-replay` 후 `ops` | `replayed: 2, ok: 2`, DLQ 0건, 티켓 중복 없음 | 약 4초 |

런북에서 빠졌던 단계:
- `high · dlq`와 `critical · unexpected` 알림이 동시에 발생했을 때 각 알림의 원인을 구분하고 서로 다른 대응 절차(재처리 vs 코드 수정)를 밟는 분기 절차

## 4. 연락처 · 책임

| 무엇 | 누구 | 언제까지 |
| --- | --- | --- |
| 1차 대응 | 서비스 운영 온콜 담당자 | 15분 이내 |
| 데이터 API 담당 | 백엔드 인프라팀 | 30분 이내 |
| parked 건 확인 · 결정 | 비즈니스 운영팀 / CS팀 | 당일 업무시간 내 |
