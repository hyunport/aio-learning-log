"""사용자 질문 하나를 공통 Provider에 전달한다."""

import sys

from providers import create_provider

question = " ".join(sys.argv[1:]) or "FastAPI를 한 문장으로 설명해줘."
provider = create_provider()
print(provider.generate([{"role": "user", "content": question}]))

