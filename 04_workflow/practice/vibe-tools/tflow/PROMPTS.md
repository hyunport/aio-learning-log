# tflow 프롬프트 및 진행 기록 (PROMPTS.md)

## 0단계: 요구사항 분석 및 SPEC 작성
- **프롬프트**: `VIBE-REQ-TFLOW.md` 및 `VIBE-Q-TFLOW.md` 분석 후 사람의 말을 검증 가능한 6가지 요구(R1~R6) 및 숨은 요구(재수렴 순환 방지, Mermaid ID 정규화, Credential 보호, No-Key 동작 등)로 변환
- **결과**: `~/vibe/tflow/SPEC.md` 작성 및 커밋 완료

## 1단계: 인터페이스 설계 및 데이터 모델링 (agy3)
- **프롬프트**: 노드/연결 그래프 표현식, If/Switch 인덱스 분기 매핑, Agent AI 모델/툴 분리 규격을 담은 `DESIGN.md` 작성 지시
- **결과**: `~/vibe/tflow/DESIGN.md` (22KB) 작성 완료

## 2단계: 프로젝트 인프라 및 테스트 Fixture 셋업 (agy2)
- **프롬프트**: `uv init --app`, 의존성(`textual`, `openai`, `pytest`) 설치, 샘플 워크플로우 3종 및 R5 검증용 `broken.json` fixture 구축
- **결과**: `pyproject.toml`, `tests/fixtures/broken.json` 등 생성 완료

## 3단계: 1단계 핵심 파서 & Mermaid 마크다운 구현 (agy1)
- **프롬프트**: `DESIGN.md` 기반으로 `models.py`, `parser.py`, `renderer.py`, `validator.py`, `__init__.py` 구현. 텍스트 트리 출력 및 `--md` 생성
- **결과**: meeting-agent, it-agent, broken.json 테스트 및 `tests/test_stage1.py` 8개 테스트 통과

## 4단계: 2~3단계 Textual TUI & LLM 설명/캐시 구현 (agy1)
- **프롬프트**: Textual 2분할 TUI(`tui.py`), 경고 배너, `m`(md 저장), `q`(종료), Credential 제거 및 로컬 해시 디스크 캐시를 지원하는 `explainer.py` 구현
- **결과**: `tests/test_stage2.py` 12개 테스트 추가, 총 20개 테스트 전체 통과 (0.56s)
