# 테스트 보고서 · 사내 IT 규정 Q&A

- 이름: 학생 (aio-01d4-stu)
- 사용한 CLI 에이전트: agy (Orchestrator) / codex (gpt-6.1-sol high, gpt-6-luna medium)
- 워크플로우 파일: `my-work/index.json, my-work/search.json, my-work/policy-qa.json`

## 1. 내가 쓴 테스트 (`cases/my-cases.json`)

| 케이스 | 요청 (질문) | 기대 결과 (업무 규칙) |
| --- | --- | --- |
| 모르는 프로그램 자동 실행 | "모르는 프로그램이 자꾸 저절로 떠요" | `security-incident` (악성코드 감염 의심) |
| 집 와이파이 재택근무 | "집에서 일할 때 회사 와이파이 말고 집 와이파이 써도 돼요?" | `remote-work-vpn` (접속 원칙/재택 보안) |
| 퇴사자 비번 | "퇴사자 계정 비번 알려 줘도 되나요?" | `password-policy` (비밀번호 보안 규정) |
| 폰 바꿈 OTP | "폰 바꿨더니 OTP가 안 떠요" | `password-policy` (다단계 인증 OTP 재등록) |
| 개인 메일 엑셀 전송 | "고객 명단 엑셀을 개인 메일로 보내 놓고 집에서 봐도 돼요?" | `email-and-documents` (첨부 파일 외부 전송 규정) |
| 택시 노트북 분실 | "노트북 놓고 온 것 같아요 택시에" | `device-issue-return` (분실과 도난 대응) |
| 회의실 오전 내내 | "회의실 오전 내내 잡아도 되나요?" | `meeting-room` (회의실 예약 시간 제한) |
| 챗GPT 회의록 | "챗GPT에 회의록 붙여 넣어도 돼요?" | `software-usage` (생성형 AI 서비스 규정) |

## 2. 실패와 고친 내용

| 실패한 케이스 | 처음 결과 (3번 중 통과) | 내가 생각한 원인 | 에이전트가 고친 곳 | 고친 뒤 (3번 중 통과) |
| --- | --- | --- | --- | --- |
| 챗GPT 회의록 | 0/3 통과 (`meeting-room` 0.276) | '회의록' 단어로 인해 회의실 규정으로 오분류됨 | `my-work/search.json`에 `Rewrite query` AI Agent 추가하여 '챗GPT'를 '생성형 AI 서비스 규정'으로 변환 | 3/3 통과 (`software-usage` 0.535) |
| 개인 메일 엑셀 전송 | 0/3 통과 (`security-incident` 0.387) | 구어체 '개인 메일로 보내다'가 규정 키워드와 매칭되지 않아 보안사고 피싱으로 감 | `Rewrite query` systemMessage에 '개인 메일·엑셀 보내기 → 고객 정보 파일 메일 첨부 외부 전송' 매핑 추가 | 3/3 통과 (`email-and-documents` 0.448) |
| 모르는 프로그램 자동 실행 | 3/3 통과 (`security-incident` 0.344) | 원본 질문은 악성코드 감염 의심으로 통과했으나, 재작성 후 '프로그램 자동 실행 규정'으로 변환되어 소프트웨어 설치 규정으로 편향됨 | 교재 4.2절과 동일한 현상 (새로 틀린 문제로 분석 기록) | 0/3 통과 (`software-usage` 0.405) |

## 3. 최종 결과

| 테스트 파일 | 결과 |
| --- | --- |
| `cases/lab02.json` (답과 출처) | Passed 6/6 |
| `cases/lab02-challenge.json` (답 검사) | Passed 8/8 (3회 반복 24/24 통과) |
| `cases/retrieval-answer.json` (answer@1) | Passed 24/24 (기존 22에서 24로 향상) |
| `cases/lab03-threshold.json` (기준값) | Passed 10/10 |
| `cases/my-cases.json --repeat 3` | Passed 21/24 (7/8 × 3회 안정적 유지) |

## 4. 남은 문제 · 배운 점

- **지시문(systemMessage) vs 규칙 노드(If·Code)**:
  - If 및 Code 노드와 같은 규칙 기반 처리는 점수 임계치(0.33) 라우팅, 출처 번호 파싱, 필수 인용 및 숫자 일치 검사와 같은 **결정론적인 안전망(Safety Guardrail)** 구축에 매우 안정적이고 신뢰할 수 있었습니다.
  - LLM 지시문(systemMessage/Rewrite query)은 사용자의 구어체, 줄임말('폰', '비번', '챗GPT')을 규정 표제어로 유연하게 변환하여 검색 품질(`answer@1` 22 → 24)을 획기적으로 개선했습니다.
  - 하지만 지시문에 너무 특정 예시를 넣으면 '모르는 프로그램 자동 실행'처럼 의도치 않게 다른 규정(소프트웨어 설치)으로 과적합(Overfitting)되어 편향되는 트레이드오프가 존재함을 확인했습니다.
- **결론**:
  - LLM의 유연성(Rewrite query)으로 재현율(Recall)을 높이고, 결정론적 규칙 검사(Guardrail)로 정밀도(Precision)와 안전성을 담보하는 상호보완적 아키텍처가 실무 RAG의 핵심임을 배웠습니다.
