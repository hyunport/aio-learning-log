# 역할 설계서 · IT 공지문 작성 팀

- 이름: k5h00
- 사용한 CLI 에이전트: agy (agy3 / Gemini 4 Argon)
- 이 파일을 `my-work/DESIGN.md`로 복사해 채웁니다.

## 1. 역할 카드 (Lab 01 예제 1)

| 칸 | 작성자 | 검토자 | 정리자 |
| --- | --- | --- | --- |
| 하는 일 (한 줄) | 사실(`facts`)만을 바탕으로 IT 공지 초안을 작성한다 | 초안이 사실과 검토 규칙을 지켰는지 검사하여 코드로 판정한다 | 검토를 통과한 공지문을 게시용 제목과 메신저 안내문 등 채널별로 다듬는다 |
| 받는 것 | `request`, `facts`(필수, 없으면 400), 재작성 시 `previous_draft`, `feedback` | `facts`, `draft` (둘 다 필수, 없으면 400) | 검토를 통과한 최종 `notice` |
| 내놓는 것 | `{"draft": "..."}` | `{"passed": true/false, "codes": [...], "issues": [{"code", "detail"}]}` | `title` (공지 제목), `chat` (메신저용 요약 안내문) |
| **하지 않는 일** | 스스로 통과 판정(검토)하지 않음, 사실에 없는 약속·보상을 덧붙이지 않음 | 초안을 직접 고쳐 쓰지 않음 (문제 코드와 상세 사유만 반환) | 통과된 공지의 핵심 사실·날짜·내용을 바꾸거나 새 정보를 추가하지 않음 |
| 잘했는지 아는 법 (테스트) | 날짜·시간·마감일 원문 유지, 대괄호 제목 포함, 빈 `facts` 시 400 (`cases/lab01.json`) | 정상 초안 통과 및 오류 초안 5종(시간 누락·개인정보·없는 약속·길이 초과·빈 초안) 정확히 감지 (`cases/lab01-challenge.json`) | 메신저 글에 핵심 날짜 포함, 개인 연락처 미포함 (`cases/lab02-challenge.json`) |
| LLM이 필요한가 · 규칙으로 되나 | **LLM 필요** (요청과 사실 문장을 자연스러운 공지문 형식으로 작성 및 피드백 반영 수정) | **규칙(Code) + LLM 분담** (날짜/시간 누락·개인정보·글자 수는 Code 정규식/길이 검사, 없는 약속·보상은 LLM 의미 판단) | **LLM 필요** (통과된 공지 본문을 채널 특성에 맞게 제목·메신저 문구로 요약·변환) |

## 2. 검토 규칙 (Lab 01 과제)

| 코드 | 규칙 | 규칙(Code) · LLM | 확인한 테스트 |
| --- | --- | --- | --- |
| `missing_fact` | 사실(`facts`)에 나온 날짜(`10월 23일`)·시간(`22:00`)이 초안(`draft`)에 그대로 들어 있지 않음 | 규칙 (`Code`, 정규식 비교) | `requests/review-missing-time.json` (`cases/lab01-challenge.json`) |
| `personal_info` | 초안에 개인 전화번호(`010-...`)나 이메일 주소가 포함됨 | 규칙 (`Code`, 정규식 패턴) | `requests/review-personal-info.json` (`cases/lab01-challenge.json`) |
| `too_long` | 초안 길이가 600자를 넘음 | 규칙 (`Code`, `draft.length > 600`) | `requests/review-too-long.json` (`cases/lab01-challenge.json`) |
| `unsupported_claim` | 사실(`facts`)에 없는 약속·보상·날짜·연락처 등을 임의로 추가함 | **LLM** (`gpt-4.1-mini` 의미 대조) + Code 보조 검증 | `requests/review-added-promise.json` (`cases/lab01-challenge.json`) |

## 3. 협업 흐름 (Lab 02, mermaid)

```mermaid
flowchart LR
  W(["요청"]) --> HF{"Has facts?"}
  HF -- "아니오" --> REJ["Reject empty (400)"]
  HF -- "예" --> WD["Write draft"]
  WD --> RD["Review draft"]
  RD --> P1{"통과?"}
  P1 -- "예" --> AP1["게시 가능 (rounds: 1)"]
  P1 -- "아니오" --> RVD["Revise draft (피드백 반영)"]
  RVD --> RVA["Review again (원본 facts)"]
  RVA --> P2{"2차 통과?"}
  P2 -- "예" --> AP2["수정 후 게시 가능 (rounds: 2)"]
  P2 -- "아니오" --> ESC["담당자 확인 (published: false)"]
  AP1 --> FN["Final notice"]
  AP2 --> FN
  FN --> MT["Make title"]
  FN --> MC["Make chat message"]
  MT --> JE["Join (Merge)"]
  MC --> JE
  JE --> CS["Combine & Send"]
  ESC --> SEND["Send result"]
  CS --> SEND
```

- **고쳐 쓰기는 몇 번까지? 그래도 안 되면?**
  - **고쳐 쓰기는 최대 1회(총 2라운드)로 엄격히 제한**합니다. n8n 워크플로우에서 루프(고리)로 되돌리지 않고 `Revise draft` → `Review again` 노드를 명시적으로 한 번만 두어 무한 루프를 방지하며, 재작성 과정에서 사실에 없는 새 정보(임의의 내선번호, 보상 등)가 환각으로 추가되는 것을 막습니다.
  - 2차 검토에서도 통과하지 못하면 자동 게시하지 않고 **`route: "담당자 확인"`, `published: false`로 사람(담당자)에게 이관하는 Fail-Safe**를 적용합니다.
- **검토자가 응답하지 않으면? (Lab 03)**
  - 검토자 웹훅이 꺼져 있거나 오류(404/500/타임아웃)를 반환하면, **검토 없는 공지 배포를 막기 위해 Fail-Closed 원칙**을 적용합니다 (`neverError: true`로 응답을 받아 `passed === true`가 아니면 통과로 보지 않고 즉시 `담당자 확인` 및 `published: false`로 안전하게 차단).
- **정리자의 "하지 않는 일"**:
  - 정리자(`Make title`, `Make chat message`)는 **이미 검토를 통과한 글(`Final notice`)**을 채널 양식에 맞게 다듬는 역할이므로, **새로운 정보를 추가하거나 날짜·시간·핵심 사실을 임의로 변경하지 않습니다.**

## 4. 역할 분리의 값 (Lab 03 과제, 측정값으로)

| 구분 | 역할 팀 (`my-notice`) | 단일 Agent (`my-single`) |
| :--- | :---: | :---: |
| **어려운 케이스 통과** | **15/15 (100% 통과)** | **9/15 (60% 통과, 6건 실패)**<br>(공백 요청 거절 실패, 거짓 보상 쿠폰 임의 날조) |
| **단일 Agent 결과를 검토자로 다시 보면** | — | **실패 (`personal_info` 검출)**<br>(개인 연락처가 포함되었음에도 스스로 통과 도장) |
| **요청 하나 소요 시간** | 약 **4.0 ~ 7.8초** (안전 확보) | 약 **0.9 ~ 2.1초** (빠름) |
| **LLM 호출 수 (요청 하나)** | 4회 (작성 1 + 검토 1 + 제목 1 + 메신저 1)<br>*수정 발생 시 6회* | 1회 |
| **실패했을 때 어디가 문제인지 아는가** | **정확히 파악 가능**<br>(`steps`, `first_codes`, 역할별 독립 실행 로그) | **파악 불가능**<br>(글 작성과 자가 검열이 한 노드에서 뭉뚱그려짐) |

### 💡 결론 및 시사점
- **속도와 비용**: 단일 Agent가 3배 이상 빠르고 LLM 호출 비용도 1/4 수준으로 저렴합니다.
- **신뢰성과 안전성**: 단일 Agent는 자기가 쓴 글을 스스로 검열하기 때문에, 개인정보 유출이나 사실에 없는 보상(쿠폰) 날조를 전혀 잡아내지 못하고 스스로 `codes: []`를 찍는 치명적인 결함이 있습니다.
- **결론**: 사내 전체 공지, 대외 발표, 보안/개인정보가 중요한 업무에는 **반드시 역할 분리 파이프라인(작성 ➔ 검토 ➔ 승인)**을 사용해야 하며, 단순 질의응답이나 위험이 낮은 내부 초안 작성에는 단일 Agent를 쓰는 것이 경제적입니다.
