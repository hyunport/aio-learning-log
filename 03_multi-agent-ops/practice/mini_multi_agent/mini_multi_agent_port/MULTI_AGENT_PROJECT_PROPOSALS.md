# 멀티 에이전트 오케스트레이션 프로젝트 제안서

## 1. 제안 목적

멀티 에이전트 오케스트레이션 과정을 마친 뒤에는, 배운 개념을 하나의 업무 주제에 적용해 보는 프로젝트를 진행하면 좋겠습니다.

프로젝트의 중심은 여러 Agent가 역할을 나누어 협업하는 구조입니다. 오류 자동 복구는 별도의 큰 주제로 다루기보다, 안정적인 실행을 위해 공통으로 포함하는 기본 기능 정도로 적용하는 것을 제안합니다.

```text
사용자 요청
 → 업무 분석
 → Agent Routing 또는 병렬 실행
 → Agent 간 Context 전달과 Handoff
 → 결과 검증과 통합
 → 최종 응답
```

여기에 다음과 같은 최소한의 실행 안정성 기능을 더하면 좋겠습니다.

```text
Timeout
 → 제한된 재시도
 → 필수·선택 Agent 구분
 → 안전한 중단
 → 사용자 또는 담당자 이관
 → 실행 과정 기록
```

---

## 2. 프로젝트에서 활용하면 좋은 핵심 개념

프로젝트에는 지금까지 학습한 다음 개념을 업무 특성에 맞게 선택하여 적용하면 좋겠습니다.

- Agent별 역할과 책임 정의
- 입력과 출력 계약
- Sequential Workflow
- Parallel Workers와 Join
- Supervisor Routing
- Agent 간 Handoff
- 최소 Context 전달
- Tool 권한과 Allowlist
- Human-in-the-loop 승인
- 실행 상태 및 Audit Trace
- 필수 Agent와 선택 Agent 구분
- 제한된 재시도와 Timeout
- 멱등성 처리

모든 개념을 억지로 넣기보다는, 선택한 업무에서 실제로 필요한 패턴을 설명할 수 있도록 구성하는 것이 좋겠습니다.

---

## 3. 프로젝트 주제 제안

### 제안 1. 멀티 에이전트 고객지원 시스템

고객 문의를 분석하고, 문의 유형에 맞는 전문 Agent가 필요한 정보를 확인한 뒤 하나의 답변으로 통합하는 시스템을 만들어 보면 좋겠습니다.

#### 주요 Agent

- **Triage Agent**: 고객 문의 유형을 분류합니다.
- **Order Agent**: 주문과 배송 상태를 확인합니다.
- **Refund Policy Agent**: 환불 가능 여부와 규정을 확인합니다.
- **Technical Support Agent**: 제품 또는 서비스의 기술 문제를 안내합니다.
- **Response Agent**: 전문 Agent의 결과를 최종 답변으로 정리합니다.
- **Escalation Agent**: 자동 처리가 어려운 요청을 상담원에게 넘길지 판단합니다.

#### 추천 오케스트레이션

```text
고객 문의
 → Triage Agent
 → 전문 Agent Routing
 → 필요 시 다른 Agent로 Handoff
 → 결과 검증
 → Response Agent
 → 최종 답변
```

배송 지연과 환불 가능 여부를 함께 묻는 복합 문의에는 다음과 같은 병렬 구조를 적용할 수 있습니다.

```text
                    ┌→ Order Agent ─────────┐
Triage Agent ───────┤                       ├→ Response Agent
                    └→ Refund Policy Agent ─┘
```

#### 기본 오류 대응

- 주문 조회가 Timeout이면 한두 번만 재시도합니다.
- 주문번호가 없으면 추측하지 않고 사용자에게 추가 정보를 요청합니다.
- 선택 정보 조회가 실패하면 누락 사실을 표시하고 가능한 범위에서 답변합니다.
- 필수 정보를 확인하지 못하면 상담원에게 이관합니다.

#### 학습 포인트

Routing, Handoff, 병렬 조회, 최소 Context, Tool 사용과 상담원 이관을 함께 학습하기 좋은 주제입니다.

---

### 제안 2. 사내 IT Help Desk

직원이 제출한 IT 요청을 접수하고, 문제 유형에 맞는 전문 Agent가 해결 절차를 안내하거나 담당 부서로 넘기는 시스템을 만들어 보면 좋겠습니다.

#### 주요 Agent

- **Intake Agent**: 요청을 접수하고 문제 유형을 분류합니다.
- **Account Support Agent**: 계정, 로그인과 권한 문제를 담당합니다.
- **Network Agent**: VPN과 네트워크 문제를 담당합니다.
- **Software Agent**: 프로그램 설치 및 오류 문제를 담당합니다.
- **Knowledge Agent**: 내부 해결 문서와 FAQ를 검색합니다.
- **Escalation Agent**: 직접 해결하기 어려운 요청을 담당자에게 넘깁니다.

#### 추천 오케스트레이션

```text
IT 요청
 → Intake Agent
 → 문제 유형별 전문 Agent
 → Knowledge Agent에서 관련 문서 검색
 → 해결 절차 작성
 → 필요 시 담당자 Handoff
```

VPN 접속 문제처럼 원인이 여러 곳에 있을 수 있는 경우에는 병렬 조사를 적용해 보면 좋겠습니다.

```text
VPN 접속 불가
 ├→ Account Agent: 계정 상태 확인
 ├→ Network Agent: 네트워크 상태 확인
 └→ Knowledge Agent: 관련 문서 검색
                  ↓
              결과 통합
```

#### 기본 오류 대응

- 문서 검색 결과가 없으면 검색어를 한 번 수정하여 다시 검색합니다.
- 전문 Agent가 해결하지 못하면 IT 담당자에게 이관합니다.
- 비밀번호 초기화나 권한 변경처럼 위험한 작업은 관리자 승인 전에는 실행하지 않습니다.

#### 학습 포인트

Supervisor Routing, 병렬 조사, 담당자 Handoff와 승인 경계를 연습하기 좋은 주제입니다.

---

### 제안 3. 여행 계획 협업 시스템

현재 학습 과정의 여행 예제를 확장하여, 여러 전문 Agent가 실제 여행 계획을 공동으로 작성하는 시스템을 만들어 보면 좋겠습니다.

#### 주요 Agent

- **Weather Agent**: 실제 날씨를 조회합니다.
- **Place Agent**: 관광지와 방문 장소를 검색합니다.
- **Lodging Agent**: 숙소 후보를 검색합니다.
- **Transport Agent**: 이동 방법을 정리합니다.
- **Budget Agent**: 전체 예상 비용을 계산합니다.
- **Itinerary Agent**: 모든 결과를 하나의 일정으로 통합합니다.

#### 추천 오케스트레이션

```text
                      ┌→ Weather Agent ────┐
                      ├→ Place Agent ──────┤
사용자 여행 요청 ──────├→ Lodging Agent ────┼→ Itinerary Agent
                      ├→ Transport Agent ──┤
                      └→ Budget Agent ─────┘
```

날씨 결과에 따라 실내 또는 실외 장소 검색 경로를 선택하도록 구성하면 조건 분기도 함께 학습할 수 있습니다.

#### 기본 오류 대응

- 날씨 조회가 일시적으로 실패하면 한 번 재시도합니다.
- 숙소 Agent가 실패하면 숙소를 제외한 부분 일정을 제공할 수 있습니다.
- 예산처럼 필수 결과가 없으면 최종 일정 생성을 중단합니다.
- 최종 일정 저장 전에는 사용자 승인을 받습니다.

#### 학습 포인트

Parallel, Join, 조건 Routing, 필수·선택 Agent 구분과 사용자 승인을 종합적으로 적용하기 좋습니다.

---

### 제안 4. 콘텐츠 제작 및 품질 검수 시스템

하나의 콘텐츠를 여러 Agent가 조사, 작성, 검증하고 편집하는 협업 시스템을 만들어 보면 좋겠습니다.

#### 주요 Agent

- **Research Agent**: 필요한 자료와 출처를 조사합니다.
- **Outline Agent**: 글의 전체 구성을 작성합니다.
- **Writer Agent**: 초안을 작성합니다.
- **Fact Check Agent**: 사실과 출처를 검증합니다.
- **Policy Agent**: 금지 표현과 안전 정책을 검사합니다.
- **Editor Agent**: 검증된 내용을 최종 문서로 편집합니다.

#### 추천 오케스트레이션

```text
주제 입력
 → Research Agent
 → Outline Agent
 → Writer Agent
    ├→ Fact Check Agent
    └→ Policy Agent
          ↓
      Editor Agent
```

Fact Check와 Policy 검사는 서로 독립적이므로 병렬 실행하면 좋겠습니다.

#### 기본 오류 대응

- 구조화 출력 계약이 맞지 않으면 한 번만 다시 생성합니다.
- 출처가 부족하면 Research Agent에게 추가 조사를 요청합니다.
- 검증에 실패한 부분만 Writer Agent에게 반환합니다.
- 수정 반복 횟수를 제한하고 계속 실패하면 사용자 검토를 요청합니다.

#### 학습 포인트

Sequential Workflow, 병렬 검증, 피드백 루프와 최대 반복 횟수를 학습하기 좋은 주제입니다.

---

### 제안 5. 문서 처리 및 데이터 검증 시스템

PDF, Excel 또는 CSV 파일을 읽고 필요한 정보를 추출하여 검증 보고서를 만드는 시스템을 구현해 보면 좋겠습니다.

#### 주요 Agent

- **File Inspector Agent**: 파일 형식과 기본 상태를 확인합니다.
- **Extractor Agent**: 문서에서 텍스트와 데이터를 추출합니다.
- **Classifier Agent**: 문서 종류를 분류합니다.
- **Validator Agent**: 필수 항목과 값의 범위를 검사합니다.
- **Normalizer Agent**: 날짜, 금액과 이름 형식을 정규화합니다.
- **Report Agent**: 처리 결과와 오류를 보고서로 작성합니다.

#### 추천 오케스트레이션

```text
파일 입력
 → 형식 확인
 → 내용 추출
 → 문서 분류
 → 검증과 정규화
 → 결과 보고서
```

여러 파일을 처리한다면 파일별 Worker를 병렬로 실행할 수 있습니다.

```text
파일 목록
 ├→ PDF Worker
 ├→ Excel Worker
 └→ CSV Worker
        ↓
   처리 결과 Join
```

#### 기본 오류 대응

- PDF 텍스트 추출이 실패하면 OCR 사용 여부를 판단합니다.
- 잘못된 행만 별도로 격리하고 정상 행은 계속 처리합니다.
- 날짜와 숫자는 안전한 규칙으로만 정규화합니다.
- 필수 정보가 없으면 임의로 만들지 않고 사용자에게 확인을 요청합니다.

#### 학습 포인트

입출력 계약, 병렬 Worker, 부분 실패, 데이터 검증과 결과 통합을 연습하기 좋은 주제입니다.

---

### 제안 6. 온라인 행사 기획 시스템

행사 준비 업무를 콘텐츠, 홍보, 운영과 예산으로 나누어 동시에 처리하는 시스템을 만들어 보면 좋겠습니다.

#### 주요 Agent

- **Content Agent**: 행사 주제와 세션을 구성합니다.
- **Speaker Agent**: 발표자 조건과 섭외 기준을 정리합니다.
- **Promotion Agent**: 홍보 채널과 문구를 제안합니다.
- **Operation Agent**: 행사 당일 운영 절차를 작성합니다.
- **Budget Agent**: 예상 비용을 계산합니다.
- **Event Plan Agent**: 모든 결과를 하나의 행사안으로 통합합니다.

#### 추천 오케스트레이션

```text
행사 요청
 ├→ Content Agent
 ├→ Promotion Agent
 ├→ Operation Agent
 └→ Budget Agent
         ↓
   Event Plan Agent
```

#### 기본 오류 대응

- 선택 Agent인 Promotion Agent의 실패는 허용할 수 있습니다.
- Content 또는 Operation Agent가 실패하면 최종 통합을 중단합니다.
- 예산을 초과하면 비용 조정안을 다시 작성합니다.
- 행사안 저장이나 외부 발송 전에는 사용자 승인을 받습니다.

#### 학습 포인트

Parallel과 Join, 필수·선택 Worker, 예산 조건 분기와 승인 과정을 연습하기 좋습니다.

---

### 제안 7. 쇼핑 상품 비교 시스템

사용자의 구매 조건을 분석하고 가격, 리뷰와 재고 정보를 종합하여 상품을 비교하는 시스템을 만들어 보면 좋겠습니다.

#### 주요 Agent

- **Requirement Agent**: 구매 조건과 우선순위를 분석합니다.
- **Product Search Agent**: 조건에 맞는 상품을 찾습니다.
- **Price Agent**: 가격을 비교합니다.
- **Review Agent**: 사용자 후기를 요약합니다.
- **Inventory Agent**: 재고 상태를 확인합니다.
- **Recommendation Agent**: 최종 비교 결과를 작성합니다.

#### 추천 오케스트레이션

```text
구매 요청
 → Requirement Agent
    ├→ Product Search Agent
    ├→ Price Agent
    ├→ Review Agent
    └→ Inventory Agent
              ↓
       Recommendation Agent
```

#### 기본 오류 대응

- 리뷰 조회가 실패하면 리뷰 누락 사실을 표시합니다.
- 가격 또는 상품 식별자가 없는 결과는 추천에서 제외합니다.
- 재고를 확인하지 못하면 `재고 확인 필요`로 표시합니다.
- 실제 주문이나 결제는 실행하지 않습니다.

#### 학습 포인트

Parallel Search, 결과 검증, 선택 정보의 부분 실패와 최종 Join을 연습하기 좋습니다.

---

### 제안 8. 교육 학습 도우미

학습자의 답안을 평가하고 오개념에 맞는 설명과 다음 문제를 제공하는 시스템을 만들어 보면 좋겠습니다.

#### 주요 Agent

- **Curriculum Agent**: 학습 순서를 구성합니다.
- **Question Agent**: 문제를 생성합니다.
- **Evaluation Agent**: 답안을 평가합니다.
- **Misconception Agent**: 오개념을 분석합니다.
- **Explanation Agent**: 맞춤 설명을 작성합니다.
- **Practice Agent**: 다음 연습 문제를 선택합니다.

#### 추천 오케스트레이션

```text
학습자 답안
 → Evaluation Agent
    ├→ 정답: 다음 문제
    └→ 오답: Misconception Agent
                  ↓
           Explanation Agent
                  ↓
              유사 문제
```

#### 기본 오류 대응

- 답안을 해석할 수 없으면 학습자에게 다시 입력해 달라고 요청합니다.
- 평가 근거가 부족하면 Evaluation Agent를 한 번 다시 실행합니다.
- 설명이 너무 어렵다는 피드백이 있으면 더 쉬운 단계로 다시 작성합니다.
- 같은 오답이 반복되면 선행 개념으로 이동합니다.

#### 학습 포인트

조건 Routing, 피드백 루프, 사용자 Context와 단계별 상태 전이를 연습하기 좋습니다.

---

### 제안 9. 회의 준비 및 결과 정리 시스템

회의 전 자료 준비와 회의 후 Action Item 정리를 여러 Agent가 나누어 처리하는 시스템을 만들어 보면 좋겠습니다.

#### 주요 Agent

- **Agenda Agent**: 회의 안건을 구성합니다.
- **Document Agent**: 관련 문서를 요약합니다.
- **Participant Agent**: 참석자별 확인 사항을 정리합니다.
- **Minutes Agent**: 회의 내용을 회의록으로 정리합니다.
- **Action Item Agent**: 담당자와 후속 작업을 추출합니다.
- **Review Agent**: 최종 결과를 검토합니다.

#### 추천 오케스트레이션

회의 전에는 다음 구조를 적용하면 좋겠습니다.

```text
회의 목적
 ├→ Agenda Agent
 ├→ Document Agent
 └→ Participant Agent
        ↓
   회의 자료 통합
```

회의 후에는 다음과 같이 순차적으로 처리할 수 있습니다.

```text
회의 내용
 → Minutes Agent
 → Action Item Agent
 → Review Agent
```

#### 기본 오류 대응

- 관련 문서가 없으면 사용자에게 자료를 요청합니다.
- 담당자가 없는 Action Item은 확정하지 않습니다.
- 날짜가 불분명하면 사용자 확인을 요청합니다.
- 일정 등록이나 메시지 발송 전에는 승인을 받습니다.

#### 학습 포인트

회의 전 병렬 처리와 회의 후 순차 처리, 승인 기반 외부 작업을 함께 연습하기 좋습니다.

---

### 제안 10. 프로젝트 업무 관리 시스템

프로젝트 목표를 작업으로 나누고 의존성, 위험과 진행 상황을 분석하는 시스템을 만들어 보면 좋겠습니다.

#### 주요 Agent

- **Planning Agent**: 목표를 세부 작업으로 분해합니다.
- **Dependency Agent**: 작업 사이의 의존성을 확인합니다.
- **Risk Agent**: 일정과 기술 위험을 분석합니다.
- **Progress Agent**: 진행 상황을 정리합니다.
- **Report Agent**: 프로젝트 보고서를 작성합니다.
- **Notification Agent**: 필요한 알림 문구를 준비합니다.

#### 추천 오케스트레이션

```text
프로젝트 목표
 → Planning Agent
 → Dependency Agent
    ├→ Risk Agent
    └→ Progress Agent
          ↓
      Report Agent
```

#### 기본 오류 대응

- 순환 의존성이 발견되면 계획 확정을 차단합니다.
- 담당자나 마감일이 없으면 사용자에게 추가 정보를 요청합니다.
- 일부 진행 정보가 없으면 `확인 필요` 상태로 표시합니다.
- 실제 작업 생성이나 알림 발송 전에는 사용자 승인을 받습니다.

#### 학습 포인트

작업 분해, 의존성 검증, 병렬 분석, 결과 통합과 승인 흐름을 연습하기 좋습니다.

---

## 4. 모든 프로젝트에 권장하는 기본 실행 안정성

오류 복구 기능은 프로젝트의 중심 주제로 크게 확장하기보다, 공통 실행 계층에 다음 정도로 포함하면 좋겠습니다.

```python
class ExecutionPolicy:
    timeout_seconds: int = 30
    max_attempts: int = 2
    allow_provider_failover: bool = True
    allow_tool_fallback: bool = True
    required_agents: set[str]
    optional_agents: set[str]
```

권장 정책은 다음과 같습니다.

| 상황 | 권장 처리 |
| --- | --- |
| Timeout 또는 일시적인 503 | 최대 1~2회 재시도 |
| 429 Rate Limit | 서버가 제공한 대기 시간 확인 후 제한적으로 재시도 |
| LLM Provider 반복 실패 | 허용된 대체 Provider로 전환하고 출력 계약 재검증 |
| 외부 Tool 연결 실패 | 등록된 대체 Tool 또는 보조 데이터 소스로 전환 |
| 잘못된 입력 | 재시도하지 않고 사용자에게 수정 요청 |
| 인증·권한 오류 | 즉시 중단하고 오류 기록 |
| 선택 Agent 실패 | 실패 사실을 표시하고 가능한 경우 계속 진행 |
| 필수 Agent 실패 | 다음 단계와 최종 통합 중단 |
| 반복 실패 | 사용자 또는 담당자에게 이관 |

### LLM Provider Failover

OpenAI, Gemini 또는 로컬 모델과 연결할 때는 한 Provider의 일시적인 장애가 전체 Workflow 실패로 이어지지 않도록 제한된 Failover 경로를 준비하면 좋겠습니다.

```text
기본 LLM 호출
 → 일시적 오류인지 확인
 → 같은 Provider에 제한적으로 재시도
 → 계속 실패하면 허용된 대체 Provider 확인
 → 대체 Provider 호출
 → 동일한 출력 계약으로 다시 검증
 → 성공 또는 안전한 중단
```

예를 들어 다음과 같은 정책을 사용할 수 있습니다.

```yaml
llm_failover:
  travel_agent:
    primary: openai
    fallback: gemini
    max_attempts_per_provider: 2
    allowed_error_codes: [timeout, rate_limit, server_error]
```

Failover는 모든 오류에 적용하지 않는 것이 좋겠습니다.

- Timeout, 429, 500과 503처럼 일시적인 오류에만 적용합니다.
- 400 입력 오류와 401·403 인증 오류는 다른 Provider로 숨기지 않고 중단합니다.
- 대체 Provider도 원래 Agent의 출력 계약을 통과해야 합니다.
- 모델 변경으로 품질, 비용과 데이터 전송 위치가 달라질 수 있음을 기록합니다.
- 민감정보를 외부 Provider로 보낼 수 있는지 먼저 정책으로 확인합니다.
- 어떤 Provider가 실제로 사용됐는지 Trace에 남깁니다.

LLM Failover의 목적은 무조건 응답을 만드는 것이 아니라, 허용된 범위에서 동일한 계약과 보안 정책을 유지하며 실행을 계속하는 것입니다.

### 외부 Tool과 데이터 소스의 대체 경로

MCP Tool, 검색 API, 데이터베이스 또는 사내 서비스가 일시적으로 연결되지 않을 때 사용할 대체 경로도 미리 등록하면 좋겠습니다.

```text
기본 Tool 호출
 → 연결 실패 또는 Timeout
 → 같은 Tool에 제한적으로 재연결
 → 계속 실패하면 등록된 대체 Tool 확인
 → 대체 Tool의 결과 계약 검증
 → 계속 진행 또는 부분 실패 처리
```

예를 들어 날씨 조회는 다음과 같이 구성할 수 있습니다.

```yaml
tool_fallback:
  get_weather:
    primary: open_meteo
    fallback: weather_cache
    fallback_result_ttl_minutes: 60
```

대체 Tool을 적용할 때는 다음 기준을 두는 것이 좋겠습니다.

- 대체 Tool은 서버 Allowlist에 미리 등록합니다.
- 기본 Tool과 대체 Tool이 같은 결과 계약을 반환하도록 변환 계층을 둡니다.
- 오래된 캐시를 사용할 경우 데이터 시각과 신선도를 결과에 표시합니다.
- 조회 Tool은 자동 전환할 수 있지만 저장·결제 같은 변경 Tool은 자동 전환하지 않습니다.
- 대체 Tool이 다른 데이터 범위나 권한을 사용하면 사용자 또는 관리자 승인을 받습니다.
- 기본 Tool, 재연결 횟수, 대체 Tool과 최종 결과를 Trace에 기록합니다.
- 대체 경로도 실패하면 추측한 값을 만들지 않고 부분 실패 또는 중단으로 처리합니다.

특히 변경 작업에는 다음 원칙을 적용하는 것이 좋겠습니다.

> 조회 작업은 검증된 대체 데이터 소스로 전환할 수 있지만, 데이터 저장·삭제·결제와 같은 변경 작업은 임의의 대체 Tool로 전환하지 않고 다시 승인받는다.

### 재시도와 Failover의 구분

두 개념은 다음과 같이 구분하면 좋겠습니다.

| 구분 | 의미 | 예시 |
| --- | --- | --- |
| Retry | 같은 Provider 또는 Tool을 다시 호출 | OpenAI Timeout 후 OpenAI 재호출 |
| Reconnect | 연결 세션을 새로 만든 뒤 같은 Tool 호출 | MCP Session 재연결 후 날씨 재조회 |
| Failover | 다른 Provider 또는 서비스로 전환 | OpenAI 실패 후 Gemini 사용 |
| Fallback | 기능이 제한된 대체 결과 사용 | 실시간 날씨 실패 후 최근 캐시 사용 |

이 순서를 공통 실행 정책으로 관리하면 Agent마다 서로 다른 방식으로 오류를 처리하는 문제를 줄일 수 있습니다.

```text
Retry → Reconnect → Failover 또는 Fallback → 부분 결과 → 안전한 중단
```

처음부터 별도의 Diagnosis Agent, Recovery Planner Agent와 Rollback Agent를 모두 만들 필요는 없습니다. 공통 실행 함수에서 Timeout, 재시도 횟수, 허용된 대체 Provider·Tool과 중단 조건을 관리하는 정도로 시작하는 것을 제안합니다.

---

## 5. 프로젝트 선정 추천

### 가장 추천하는 주제

**멀티 에이전트 고객지원 시스템**을 가장 먼저 추천합니다.

이 주제는 지금까지 학습한 주요 패턴을 자연스럽게 연결할 수 있습니다.

- 고객 문의에 따른 Agent Routing
- 주문과 환불 정보의 병렬 조회
- 전문 Agent로의 Handoff
- Agent별 최소 Context 전달
- 외부 Tool 권한 검사
- 민감정보 제거
- 상담원 이관
- 최종 응답 검증
- Audit Trace

프로젝트 목표는 다음과 같이 정리할 수 있습니다.

> 여러 Agent가 고객 문의를 분류하고 필요한 정보를 조회하며, 전문 Agent에게 책임을 넘기고, 검증된 결과를 하나의 답변으로 통합하는 시스템을 구현한다.

오류 대응은 다음 정도로 정의하면 충분합니다.

> 외부 Tool이 일시적으로 실패하면 제한적으로 재시도하고, 필수 정보를 확인할 수 없거나 자동 처리가 적절하지 않은 요청은 상담원에게 넘긴다.

### 기존 코드를 가장 많이 활용하고 싶을 때

**여행 계획 협업 시스템**을 추천합니다. 현재 작성한 Weather, Place, Budget, Lodging, Itinerary Agent와 MCP 구조를 확장할 수 있어 구현 부담이 가장 작습니다.

### 데이터 계약과 검증을 집중적으로 연습하고 싶을 때

**문서 처리 및 데이터 검증 시스템**을 추천합니다. 처리 전후 결과를 명확하게 비교할 수 있고 부분 실패와 검증 계약을 구체적으로 확인할 수 있습니다.

### LLM Agent 사이의 피드백 흐름을 연습하고 싶을 때

**콘텐츠 제작 및 품질 검수 시스템**을 추천합니다. 작성, 사실 확인, 정책 검사와 부분 재작성 과정을 통해 순환 Workflow를 학습할 수 있습니다.

---

## 6. 권장 프로젝트 진행 단계

프로젝트는 다음 순서로 진행하면 좋겠습니다.

### 1단계. 업무 시나리오 정의

- 사용자는 어떤 요청을 입력하는가?
- 최종 결과는 무엇인가?
- 자동으로 처리하면 안 되는 작업은 무엇인가?

### 2단계. Agent 역할 정의

- Agent별 책임을 한 문장으로 작성합니다.
- Agent가 사용할 Tool을 지정합니다.
- 입력과 출력 계약을 정의합니다.
- 필수 Agent와 선택 Agent를 구분합니다.

### 3단계. 오케스트레이션 설계

- 순차 실행이 필요한 단계는 무엇인가?
- 병렬로 실행할 수 있는 작업은 무엇인가?
- 어떤 조건에서 Routing이 달라지는가?
- 어떤 시점에 Handoff가 필요한가?
- 결과를 어디에서 Join할 것인가?

### 4단계. 안전 경계 설계

- Agent별 Tool Allowlist를 정의합니다.
- 전달할 최소 Context를 지정합니다.
- 데이터 변경과 외부 전송에는 승인 단계를 둡니다.
- 입력과 최종 응답을 별도로 검사합니다.

### 5단계. 기본 오류 대응 추가

- Timeout을 설정합니다.
- 재시도 가능한 오류를 구분합니다.
- 최대 재시도 횟수를 제한합니다.
- 필수 Agent 실패 시 중단합니다.
- 처리할 수 없는 요청은 사용자나 담당자에게 넘깁니다.

### 6단계. 관측과 평가

- 모든 실행에 `run_id`를 부여합니다.
- Agent 시작, 완료, 실패와 Handoff를 기록합니다.
- 어떤 Agent와 Tool이 실행되었는지 확인할 수 있게 합니다.
- 정상, 부분 실패와 전체 실패 시나리오를 테스트합니다.

---

## 7. 프로젝트 완료 기준 제안

다음 항목을 만족하면 프로젝트의 핵심 목표를 달성한 것으로 볼 수 있습니다.

- Agent별 역할과 책임이 명확하게 분리되어 있습니다.
- Agent 출력이 구조화 계약으로 검증됩니다.
- Routing, Parallel, Join 또는 Handoff 중 두 가지 이상을 실제로 사용합니다.
- Agent별 Tool 권한이 코드에서 강제됩니다.
- 전체 State가 아니라 최소 Context만 전달됩니다.
- 데이터 변경이나 외부 작업 전에 사용자 승인을 확인합니다.
- Timeout과 최대 재시도 횟수가 설정되어 있습니다.
- LLM 또는 외부 Tool 장애 시 허용된 대체 경로와 중단 조건이 정의되어 있습니다.
- 실제 사용한 Provider와 Tool을 Trace에서 확인할 수 있습니다.
- 필수 Agent와 선택 Agent의 실패 정책이 구분됩니다.
- 실행 과정과 실패 원인을 Trace에서 확인할 수 있습니다.
- 정상, 부분 실패, 전체 실패와 승인 거부 테스트가 존재합니다.

---

## 8. 마무리 제안

이번 프로젝트에서는 Auto-Healing 자체를 크게 구현하는 것보다, **업무를 제대로 분담하고 협업하는 멀티 에이전트 시스템**을 완성하는 데 집중하는 것이 좋겠습니다.

오류 대응은 다음 원칙을 지키는 정도로 시작하면 충분합니다.

> 일시적인 오류는 제한적으로 재시도하고, 필수 결과가 없으면 안전하게 중단하며, 자동으로 판단하기 어려운 요청은 사용자 또는 담당자에게 넘긴다.

이를 바탕으로 한 가지 업무 주제를 선정하고, Agent 역할과 실행 흐름을 먼저 설계한 뒤 Tool, 승인, 관측과 기본 오류 대응을 단계적으로 추가하는 방식을 제안합니다.
