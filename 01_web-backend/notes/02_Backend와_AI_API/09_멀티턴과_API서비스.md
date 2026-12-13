# 멀티턴 대화와 FastAPI LLM 서비스

## 멀티턴의 흐름과 이력

### 핵심 요약

```text
싱글턴 호출:
  현재 질문 1개만 모델에 보냅니다.

멀티턴 호출:
  이전 질문과 답변을 messages 또는 contents 목록에 함께 넣어 보냅니다.

대화 메모리:
  사용자의 이전 질문과 AI 답변을 저장하고 다시 불러오는 구조입니다.

Gemini SDK 중심 구조:
  실제 프로젝트에서는 SDK 방식으로 먼저 구현합니다.
```

### 멀티턴 호출 흐름

```text
사용자 질문 입력
-> 이전 대화 이력 조회
-> system/user/assistant 또는 user/model 메시지 목록 구성
-> 최신 user 메시지 추가
-> Gemini SDK 호출
-> assistant 응답 저장
-> 응답 반환
```

### 대화 이력은 어디에 저장하나요?

이 단원에서는 Python 코드 안의 목록으로 대화 이력을 표현합니다. 실제 서비스에서는 이 구조가 다음처럼 확장됩니다.

```text
메모리 리스트
-> Supabase conversations/messages 테이블
-> 사용자별 대화 이력 조회
-> 최근 메시지 또는 요약 메시지 구성
-> Gemini SDK 호출
```

### 멀티턴 호출이 필요한 경우

```text
1. 이어지는 질문에 답해야 할 때
2. 사용자가 "그 내용", "방금 말한 것"처럼 문맥을 참조할 때
3. 사용자별 대화 흐름을 유지해야 할 때
4. 이전 답변을 바탕으로 추가 설명이나 수정 요청을 받을 때
```

### 주의할 점

```text
1. 대화가 길어질수록 입력 토큰이 늘어납니다.
2. 비용과 응답 시간이 증가할 수 있습니다.
3. 오래된 메시지를 모두 보내는 것이 항상 좋은 것은 아닙니다.
4. 필요한 경우 최근 메시지만 보내거나 요약본을 만들어야 합니다.
5. 실제 서비스에서는 사용자별로 대화 이력을 구분해야 합니다.
```

### 확인 질문

```text
1. 멀티턴 호출은 모델이 자동으로 기억하는 방식인가요?
2. 이전 assistant/model 답변을 다시 보내야 하는 이유는 무엇인가요?
3. 대화가 길어지면 왜 최근 메시지만 자르거나 요약해야 하나요?
4. Gemini의 role="model"과 OpenAI의 role="assistant"는 어떤 관계인가요?
5. 이후 프로젝트에서 Gemini SDK 방식을 기본으로 사용하는 이유는 무엇인가요?
```

## LLM endpoint와 서비스 확장

### FastAPI endpoint 흐름

```text
사용자 질문 입력
-> POST /ai/chat 요청
-> Pydantic 요청 검증
-> prompt/context 구성
-> Gemini SDK 호출 또는 mock 응답 생성
-> provider/model/actual_api_called/answer 반환
```

### 실제 서비스로 확장할 때 필요한 것

```text
1. 사용자 인증
2. 사용자별 대화 이력 조회
3. Supabase에 질문/응답 저장
4. 서비스 로그 저장
5. API 호출 실패 처리
6. 호출 제한과 비용 관리
7. SSE 기반 실시간 응답 스트리밍
```

SSE 기반 AI 응답 스트리밍은 AI 서비스 미니 프로젝트 과정에서 백엔드, Streamlit 화면, Supabase 저장 흐름과 함께 통합 실습으로 다룹니다.

### 확인 질문

```text
1. FastAPI endpoint에서 LLM API를 직접 호출할 때 왜 요청 검증이 필요한가요?
2. actual_api_called 값을 응답에 포함하면 어떤 점이 좋나요?
3. mock endpoint를 먼저 만드는 이유는 무엇인가요?
4. Gemini SDK endpoint를 프로젝트 기본 구현으로 두는 이유는 무엇인가요?
5. 작은 Gemini SDK endpoint와 안내형 Gemini SDK endpoint는 어떤 차이가 있나요?
```

## Provider 오류 사례

### Gemini 503 UNAVAILABLE 오류

실제 Gemini API를 호출할 때 아래와 같은 오류가 날 수 있습니다.

```text
503 UNAVAILABLE
This model is currently experiencing high demand.
```

이 오류는 Python 코드 문법 오류가 아니라 Gemini API 서버가 일시적으로 바쁘거나 해당 모델 수요가 높은 상태라는 뜻입니다.

이럴 때는 아래 순서로 확인합니다.

```text
1. 잠시 뒤 같은 명령을 다시 실행합니다.
2. .env의 GEMINI_MODEL 값이 현재 사용 가능한 모델인지 확인합니다.
3. Google AI Studio에서 quota, rate limit, billing 상태를 확인합니다.
```
