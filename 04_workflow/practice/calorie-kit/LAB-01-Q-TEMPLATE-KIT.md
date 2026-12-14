# 1단계 가이드 · 모드별 설정 표(`Kind settings`)와 칼로리 합산 키트

## 이 문서의 역할
70일차 `LAB-01-Q-TEMPLATE-KIT.md`와 66일차 `1 → N → 1` 구조를 결합한 1단계 실습 시나리오 문서입니다.

## 개발 시 들어갈 주요 내용
1. **예제 1 (복사본 3개 비교)**:
   - `samples/diet-cutting.json`, `samples/diet-bulk.json`, `samples/diet-keto.json`을 비교하여 공통 노드(식단 파싱, 칼로리 합산, 코칭문 작성, 규칙 검사)와 모드별 차이점(머리말, 목표 칼로리 `max_kcal`, 필수 문구 `required_phrases`)을 `my-work/DESIGN.md` 1절에 정리
2. **예제 2 (다이어트 코칭 키트 `my-work/diet-kit.json` 구현)**:
   - `Kind settings` Code 노드에 `cutting`, `bulk`, `keto` 설정 표 구성
   - 식단 텍스트(`facts`)에서 음식별 칼로리를 추출·합산(`total_kcal`)하고 양이 불명확한 항목(`needs_check_count`)을 계산
   - `cases/lab01.json`으로 테스트
3. **과제 (신규 다이어트 모드 추가 및 미등록 모드 방어)**:
   - 설정 표에 `intermittent`(간헐적 단식, `[16:8 단식 코칭]`, `max_kcal: 1600`, 필수 문구: `["공복 시간에는 물과 블랙커피만 허용됩니다."]`) 한 줄 추가
   - 표에 없는 `kind`(예: `starving`) 요청 시 HTTP 400과 허용된 `kinds` 목록 반환
   - `cases/lab01-challenge.json`으로 테스트
