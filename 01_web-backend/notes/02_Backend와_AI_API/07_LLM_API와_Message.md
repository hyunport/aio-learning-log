# LLM API·Prompt·Message·Context

## LLM API 기본 개념

### LLM API란 무엇인가요?

LLM API는 Python 코드나 FastAPI 서버가 Gemini, OpenAI 같은 모델 서비스에 요청을 보내고 응답을 받는 방식입니다.

```text
사용자 입력
-> Python 코드 또는 FastAPI endpoint
-> LLM API 요청
-> 모델 응답
-> 서비스 응답으로 가공
-> 사용자 화면에 표시
```

웹 서비스 입장에서는 LLM도 외부 API 중 하나입니다. 다만 일반 API와 달리 자연어 입력을 받고 자연어 또는 구조화된 텍스트를 생성한다는 특징이 있습니다.

### Prompt, Message, Response

```text
Prompt:
  모델에게 전달하는 지시문 또는 질문입니다.

Message:
  role과 content를 함께 가진 대화 단위입니다.

Response:
  모델이 생성해서 돌려주는 결과입니다.
```

간단한 질문 하나만 보내는 경우에는 prompt라는 표현을 많이 씁니다. 대화형 API에서는 보통 여러 message를 목록으로 묶어 보냅니다.

### Message 구조

LLM API는 보통 아래와 같은 메시지 구조를 사용합니다.

```json
[
  {
    "role": "system",
    "content": "당신은 Python과 FastAPI를 쉽게 설명하는 학습 도우미입니다."
  },
  {
    "role": "user",
    "content": "FastAPI에서 GET과 POST의 차이를 설명해 주세요."
  }
]
```

### Role의 의미

| role | 의미 | 예시 |
| --- | --- | --- |
| `system` | 모델이 따라야 할 기본 역할과 규칙 | 한국어로 답하기, 초보자 기준으로 설명하기 |
| `user` | 사용자가 입력한 질문이나 요청 | GET과 POST의 차이를 설명해 주세요 |
| `assistant` | 이전에 모델이 답변했던 내용 | 이전 답변을 대화 이력으로 다시 전달 |

`system` 메시지는 답변의 방향을 정합니다. 실제 서비스에서는 말투, 금지 사항, 출력 형식 같은 규칙을 여기에 넣을 수 있습니다.

`user` 메시지는 사용자가 실제로 입력한 질문입니다. Streamlit 입력창, 웹 화면, FastAPI 요청 Body에서 받은 값이 여기에 해당합니다.

`assistant` 메시지는 멀티턴 대화에서 이전 모델 답변을 다시 전달할 때 사용합니다.

### Single-turn과 Multi-turn

```text
Single-turn:
  현재 질문 하나를 중심으로 응답을 생성합니다.

Multi-turn:
  이전 사용자 질문과 모델 답변을 함께 보내서 대화 흐름을 이어 갑니다.
```

Single-turn 예시:

```text
user:
  FastAPI에서 GET과 POST의 차이를 설명해 주세요.
```

Multi-turn 예시:

```text
user:
  FastAPI에서 GET과 POST의 차이를 설명해 주세요.

assistant:
  GET은 조회, POST는 생성에 사용합니다.

user:
  그럼 PUT과 DELETE도 이어서 설명해 주세요.
```

멀티턴 대화에서는 이전 대화를 모두 계속 보낼 수 있지만, 대화가 길어질수록 token 사용량과 비용이 늘어날 수 있습니다.

### Context란 무엇인가요?

Context는 모델이 답변을 만들 때 참고해야 하는 배경 정보입니다.

```text
사용자 질문:
  이 사용자의 최근 메모를 바탕으로 할 일을 정리해 주세요.

context:
  Supabase에서 조회한 최근 메모 목록
  이전 대화 이력
  서비스 로그
  사용자가 선택한 문서 내용
```

이 과정에서는 이후 Supabase에 저장된 사용자 정보, 대화 이력, 메모 데이터를 context로 사용하는 흐름까지 확장합니다.

### Mock 예제를 먼저 사용하는 이유

실제 LLM API를 바로 호출하면 아래 문제가 생길 수 있습니다.

```text
1. API key 설정에서 막힐 수 있습니다.
2. provider 서버 상태나 호출 제한의 영향을 받을 수 있습니다.
3. 실습 중 반복 호출로 비용이 발생할 수 있습니다.
4. API 오류와 내 코드 오류를 구분하기 어려울 수 있습니다.
```

그래서 이 과정은 mock-first 방식으로 진행합니다.

```text
1. mock 응답으로 요청/응답 구조를 먼저 이해합니다.
2. FastAPI endpoint와 화면 연결 흐름을 먼저 완성합니다.
3. 이후 API key와 비용 기준을 확인한 뒤 실제 Gemini 호출로 바꿉니다.
```

### 이 단원에서 꼭 이해할 것

```text
1. LLM API는 외부 API 호출이다.
2. 메시지는 role과 content를 가진다.
3. system 메시지는 모델의 역할과 규칙을 정한다.
4. user 메시지는 실제 사용자 질문이다.
5. assistant 메시지는 이전 모델 답변을 대화 이력으로 보낼 때 사용한다.
6. single-turn은 현재 질문 중심, multi-turn은 이전 대화 포함 방식이다.
7. context가 길어질수록 token과 비용이 늘 수 있다.
8. 실제 호출 전에는 mock 예제로 구조를 먼저 확인한다.
```

### 확인 질문

```text
1. Prompt와 message는 어떻게 다른가요?
2. system, user, assistant role은 각각 어떤 역할을 하나요?
3. single-turn과 multi-turn은 무엇이 다른가요?
4. context가 길어지면 어떤 문제가 생길 수 있나요?
5. temperature와 max_tokens는 응답에 어떤 영향을 줄 수 있나요?
6. 실제 API 호출 전에 mock 예제를 먼저 사용하는 이유는 무엇인가요?
```

## 메시지 예시와 Provider 차이

### role의 의미

| role | 의미 |
| --- | --- |
| `system` | AI의 역할, 말투, 규칙을 정합니다. |
| `user` | 사용자의 질문이나 요청입니다. |
| `assistant` | AI가 이전에 답한 내용입니다. |

### Single-turn 메시지 예시

```python
messages = [
    {
        "role": "system",
        "content": "너는 Python 백엔드를 쉽게 설명하는 튜터입니다.",
    },
    {
        "role": "user",
        "content": "FastAPI가 뭐야?",
    },
]
```

### Multi-turn 메시지 예시

```python
messages = [
    {
        "role": "system",
        "content": "너는 Python 백엔드를 쉽게 설명하는 튜터입니다.",
    },
    {
        "role": "user",
        "content": "FastAPI가 뭐야?",
    },
    {
        "role": "assistant",
        "content": "FastAPI는 Python으로 API 서버를 만들 때 사용하는 웹 프레임워크입니다.",
    },
    {
        "role": "user",
        "content": "그럼 Pydantic은 왜 같이 써?",
    },
]
```

### Provider별 메시지 형식 차이

LLM provider마다 내부 메시지 형식은 조금씩 다를 수 있습니다. 예를 들어 어떤 API에서는 이전 AI 응답을 `assistant`가 아니라 `model` 역할로 표현하는 경우가 있습니다.

따라서 실습에서는 다음처럼 구분합니다.

```text
먼저 이해할 공통 구조:
  system / user / assistant

실제 provider에 보낼 때:
  provider가 요구하는 SDK 또는 API 형식으로 변환
```

처음에는 공통 구조로 이해하고, 실제 provider에 보낼 때 SDK가 요구하는 형식으로 변환한다고 생각하면 쉽습니다.

### 저장 관점

Supabase에 대화 이력을 저장할 때는 최소한 다음 정보가 있으면 좋습니다.

```text
conversation_id
role
content
model
created_at
```

나중에 사용자별 대화 이력을 조회하려면 `user_id`도 함께 저장합니다.
