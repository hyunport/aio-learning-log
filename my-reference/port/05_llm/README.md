# LLM 호출과 RAG

| 파일 | 이 파일에서 배우는 내용 |
|---|---|
| `providers/base.py` | 모델 제공자가 공통으로 구현할 호출 계약 |
| `providers/config.py` | 환경변수로 제공자와 모델을 선택하는 방법 |
| `providers/openai_provider.py` | OpenAI Responses API 호출 |
| `providers/gemini_provider.py` | Gemini SDK 호출 |
| `providers/ollama_provider.py` | 로컬 Ollama HTTP 호출 |
| `01_single_turn.py` | 하나의 질문을 선택한 모델에 전달하는 흐름 |
| `02_multi_turn.py` | 이전 메시지를 포함해 문맥을 유지하는 방법 |
| `03_parameters.py` | temperature와 최대 출력 길이의 전달 위치 |
| `04_structured_output.py` | JSON 응답을 검증 가능한 객체로 변환하는 방법 |
| `05_rag.py` | Vector RAG 전 단계로 사용하는 키워드 검색 기준선 |
| `06_prompt_patterns.py` | Template·Few-shot·Delimiter·역할 메시지 구성 |
| `07_prompt_injection.py` | 외부 문서를 명령이 아닌 데이터로 제한하는 방법 |
| `08_image_analysis.py` | 이미지와 텍스트를 함께 모델에 전달하는 방법 |
| `09_text_to_speech.py` | 텍스트를 음성 파일로 변환하는 방법 |
| `rag/` | Chunking·Embedding·Vector·pgvector·PDF·Cache 전체 흐름 |
| `cost-and-key-safety.md` | 키 노출과 무제한 호출을 방지하는 기준 |

```powershell
cd port/05_llm
python 01_single_turn.py "질문"
```

`LLM_PROVIDER`를 `openai`, `gemini`, `ollama` 중 하나로 설정합니다. 세 제공자의 SDK 차이는 `providers` 안에만 존재하며 학습 예제는 공통 인터페이스를 사용합니다.

`05_rag.py`는 검색 개념을 설명하기 위한 키워드 기준선입니다. 실제 의미 기반 RAG는 `rag` 폴더에서 단계별로 구현합니다.

