"""같은 질문에 생성 파라미터만 다르게 전달한다."""

from providers import create_provider

provider = create_provider()
messages = [{"role": "user", "content": "서울 여행 제목을 하나 만들어줘."}]

print("안정적:", provider.generate(messages, temperature=0.1, max_output_tokens=50))
print("다양함:", provider.generate(messages, temperature=0.9, max_output_tokens=50))

