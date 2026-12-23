# AIO Learning Log

엔코아 AI 오케스트레이션 과정(AIO 1기, 2026.07 ~ 2027.01)에서 배운 것과 실습 기록입니다.
이진만 강사님(7~10월), 채문창 강사님(10~11월) 수업 자료를 바탕으로 했습니다.

## 과목별

| 과목 | 기간 | 얻은 것 | 폴더 |
| --- | --- | --- | --- |
| 웹 서비스 기초 및 AI 백엔드 개발 | 2026.07 ~ 08 | 서비스에 필요한 API와 DB 테이블을 설계하고, 문서로 팀과 맞출 수 있다 | [01_web-backend](01_web-backend/) |
| 단일 에이전트 추론 및 AI 오케스트레이션 | 2026.08 ~ 09 | 외부 데이터나 도구를 AI에 연결하고, 쌓인 자료를 검색해서 답하게 만들 수 있다 | [02_single-agent](02_single-agent/) |
| 멀티 에이전트 협업 및 서비스 운영 | 2026.09 ~ 10 | 서비스를 컨테이너로 묶어 다른 컴퓨터나 서버에 그대로 띄우고, 배포를 자동으로 돌릴 수 있다 | [03_multi-agent-ops](03_multi-agent-ops/) |
| 노코드 멀티 에이전트 워크플로우 설계 및 운영 | 2026.10 ~ 11 | 반복 업무를 자동화 흐름으로 바꾸고, AI가 낸 결과를 숫자와 테스트로 검증할 수 있다 | [04_workflow](04_workflow/) |

마지막 과목인 최종 프로젝트는 팀 프로젝트 "놀다가"로 진행하고 있습니다.

## 폴더 구성

과목 폴더마다 세 칸으로 나눴습니다.

- `course/` — 수업 자료
- `practice/` — 내가 한 실습
- `notes/` — 내가 정리한 공부 노트 (수업 자료를 NotebookLM에 넣어 공부하려고 주제별로 묶은 문서, 수업 다음 날 아침에 읽으려고 만든 회고록)

과목 폴더 밖에는 개인 참고서 폴더를 따로 뒀습니다.

- [my-reference/](my-reference/) — `aidevs`를 내 방식으로 다시 정리한 개인 학습 레퍼런스(`port/`)

## 커밋 기록

- 수업 중에 올리던 `aidevs`(2026-07-10 ~ 10-02)와 `mini_agent`(2026-09-15 ~ 09-21) 저장소를 커밋 기록째 합쳤습니다. 그 커밋들은 원래 날짜 그대로입니다.
- 나머지는 노트북·맥북 백업에 있던 것을 2026-12-13에 옮겼습니다. 커밋 메시지에 "백업에서 옮김"이라고 적었습니다.
- 실행에 필요한 키는 들어 있지 않습니다. 각 폴더의 `.env.example`을 복사해 직접 채워야 합니다.

## 핵심 정리 (Velog)

- [Course 1 | 웹 서비스 기본 구조: 화면 ↔ API ↔ 인증을 왜 나눠야 할까?](https://velog.io/@hyunport/Course-1-%EC%9B%B9-%EC%84%9C%EB%B9%84%EC%8A%A4-%EA%B8%B0%EB%B3%B8-%EA%B5%AC%EC%A1%B0-%ED%99%94%EB%A9%B4-API-%EC%9D%B8%EC%A6%9D%EC%9D%84-%EC%99%9C-%EB%82%98%EB%88%A0%EC%95%BC-%ED%95%A0%EA%B9%8C)
- [Course 2 | 데이터 저장 지도: PostgreSQL · Supabase · Redis · Vector DB 언제 뭘 쓰나?](https://velog.io/@hyunport/Course-2-%EB%8D%B0%EC%9D%B4%ED%84%B0-%EC%A0%80%EC%9E%A5-%EC%A7%80%EB%8F%84-PostgreSQL-Supabase-Redis-Vector-DB-%EC%96%B8%EC%A0%9C-%EB%AD%98-%EC%93%B0%EB%82%98)
- [Course 3 | AI에게 RAG · Tool · MCP · Memory, 언제 무엇을 붙여야 할까?](https://velog.io/@hyunport/Course-3-AI%EC%97%90%EA%B2%8C-RAG-Tool-MCP-Memory-%EC%96%B8%EC%A0%9C-%EB%AC%B4%EC%97%87%EC%9D%84-%EB%B6%99%EC%97%AC%EC%95%BC-%ED%95%A0%EA%B9%8C)
- [Course 4 | 단일 Agent에서 멀티 Agent로, 언제 나눠야 할까?](https://velog.io/@hyunport/Course-4-%EB%8B%A8%EC%9D%BC-Agent%EC%97%90%EC%84%9C-%EB%A9%80%ED%8B%B0-Agent%EB%A1%9C-%EC%96%B8%EC%A0%9C-%EB%82%98%EB%88%A0%EC%95%BC-%ED%95%A0%EA%B9%8C)
- [Course 5 | "내 PC에서는 되는데?"를 없애는 Docker Compose 핵심 3가지](https://velog.io/@hyunport/Course-5-%EB%82%B4-PC%EC%97%9C%EC%84%9C%EB%8A%94-%EB%90%98%EB%8A%94%EB%8D%B0%EB%A5%BC-%EC%97%86%EC%95%A0%EB%8A%94-Docker-Compose-%ED%95%B5%EC%8B%AC-3%EA%B0%80%EC%A7%80)
- [Course 6 | n8n 업무 자동화를 실전에 붙이기 전 챙긴 5가지 안전장치](https://velog.io/@hyunport/Course-6-n8n-%EC%97%85%EB%AC%B4-%EC%9E%90%EB%8F%99%ED%99%94%EB%A5%BC-%EC%8B%A4%EC%A0%84%EC%97%90-%EB%B6%99%EC%9D%B4%EA%B8%B0-%EC%A0%84-%EC%B1%99%EA%B8%B4-5%EA%B0%80%EC%A7%80-%EC%95%88%EC%A0%84%EC%9E%A5%EC%B9%98)
- [Course 7 | "잘 돌아가는데요?"로 안 끝난다: AI 실무 운영에서 재야 하는 4가지](https://velog.io/@hyunport/Course-7-%EC%9E%98-%EB%8F%8C%EC%95%84%EA%B0%80%EB%8A%94%EB%8D%B0%EC%9A%94%EB%A1%9C-%EC%95%88-%EB%81%9D%EB%82%9C%EB%8B%A4-AI-%EC%8B%A4%EB%AC%B4-%EC%9A%B4%EC%98%81%EC%97%90%EC%84%9C-%EC%9E%AC%EC%95%BC-%ED%95%98%EB%8A%94-4%EA%B0%80%EC%A7%80)
- [Dev Tools 1 | Git·GitHub 팀 협업 실전 정리본: 브랜치·PR·충돌·기록 이관까지](https://velog.io/@hyunport/Dev-Tools-1-GitGitHub-%ED%8C%80-%ED%98%91%EC%97%85-%EC%8B%A4%EC%A0%84-%EC%A0%95%EB%A6%AC%EB%B3%B8-%EB%B8%8C%EB%9E%9C%EC%B9%98PR%EC%B6%A9%EB%8F%8C%EA%B8%B0%EB%A1%9D-%EC%9D%B4%EA%B4%80%EA%B9%8C%EC%A7%80)
- [Dev Tools 2 | 3주 동안 매일 터미널 도구 12개를 바이브 코딩하며 바뀐 내 AI 지휘 방식](https://velog.io/@hyunport/Dev-Tools-2-3%EC%A3%BC-%EB%8F%99%EC%95%88-%EB%A7%A4%EC%9D%BC-%ED%84%B0%EB%AF%B8%EB%84%90-%EB%8F%84%EA%B5%AC-12%EA%B0%9C%EB%A5%BC-%EB%B0%94%EC%9D%B4%EB%B8%8C-%EC%BD%94%EB%94%A9%ED%95%98%EB%A9%B0-%EB%B0%94%EB%80%90-%EB%82%B4-AI-%EC%A7%80%ED%9C%98-%EB%B0%A9%EC%8B%9D)
- [Dev Tools 3 | Claude·Codex·Antigravity가 이어달리기 하게 만든 단일 인계서와 모델 선택 기준](https://velog.io/@hyunport/Dev-Tools-3-ClaudeCodexAntigravity%EA%B0%80-%EC%9D%B4%EC%96%B4%EB%8B%AC%EB%A6%AC%EA%B8%B0-%ED%95%98%EA%B2%8C-%EB%A7%8C%EB%93%A0-%EB%8B%A8%EC%9D%BC-%EC%9D%B8%EA%B3%84%EC%84%9C%EC%99%80-%EB%AA%A8%EB%8D%B8-%EC%84%A0%ED%83%9D-%EA%B8%B0%EC%A4%80)
