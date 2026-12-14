"""이전 user/assistant 메시지를 함께 전달해 문맥을 유지한다."""

from providers import Message, create_provider

provider = create_provider()
history: list[Message] = [{"role": "system", "content": "간결한 여행 도우미입니다."}]

while question := input("user> ").strip():
    history.append({"role": "user", "content": question})
    answer = provider.generate(history)
    history.append({"role": "assistant", "content": answer})
    print(f"assistant> {answer}")

