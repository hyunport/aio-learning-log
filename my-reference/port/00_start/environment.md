# 환경 준비

1. 저장소 루트의 `port`로 이동합니다.
2. `.venv` 가상환경을 만들고 활성화합니다.
3. `requirements.txt`를 설치합니다.
4. `.env.example`을 `.env`로 복사합니다.
5. 사용하는 외부 서비스의 값만 입력합니다.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

기본 선택은 로컬 Ollama입니다. OpenAI 또는 Gemini를 사용할 때는 `LLM_PROVIDER`와 해당 API 키를 변경합니다.

