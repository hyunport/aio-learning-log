# `requests/` 폴더 가이드 (웹훅 호출 및 테스트용 요청 JSON)

`uv run tools/flow.py call <웹훅경로> requests/<파일명>.json -v` 또는 `cases/*.json`에서 참조하는 입력 데이터 파일들이 위치합니다.

## 1. 다이어트 키트 요청 (`kit-*.json`)
| 파일명 | 들어갈 JSON 내용 예시 | 목적 |
| :--- | :--- | :--- |
| `kit-cutting.json` | `{"kind": "cutting", "facts": "아침: 사과 1개(100kcal), 그릭요거트(150kcal) / 점심: 현미밥 반 공기+닭가슴살 샐러드(450kcal) / 저녁: 삶은 달걀 2개+두유(280kcal)", "request": "오늘 감량 식단 피드백 부탁해요."}` | 감량 모드 정상 통과 (총 980kcal <= 1500kcal) |
| `kit-bulk.json` | `{"kind": "bulk", "facts": "아침: 오트밀+프로틴쉐이크(600kcal) / 점심: 소고기 덮밥(900kcal) / 저녁: 연어 스테이크+고구마(850kcal)", "request": "벌크업 식단 점검해 주세요."}` | 벌크업 모드 정상 통과 (총 2350kcal <= 2800kcal) |
| `kit-keto.json` | `{"kind": "keto", "facts": "아침: 방탄커피(250kcal) / 점심: 삼겹살 200g+상추(650kcal) / 저녁: 아보카도 연어 샐러드(500kcal)", "request": "키토 식단 평가해 주세요."}` | 키토 모드 정상 통과 (총 1400kcal <= 1800kcal) |
| `kit-intermittent.json` | `{"kind": "intermittent", "facts": "12:00 점심: 일반식 백반(700kcal) / 18:00 저녁: 닭가슴살 포케(550kcal)", "request": "16:8 간헐적 단식 식단입니다."}` | Lab 01 과제용 신규 모드 테스트 |
| `kit-missing-amount.json` | `{"kind": "cutting", "facts": "아침: 사과 1개(100kcal) / 점심: 김치찌개(500kcal) / 간식: 아몬드 조금(칼로리 미정)", "request": "식단 확인해 주세요."}` | 66일차 `needs_check_count: 1` 검증용 |
| `kit-empty.json` | `{"kind": "cutting", "facts": ""}` | 필수 입력(`facts`) 누락 시 HTTP 400 확인 |
| `kit-unknown.json` | `{"kind": "starving", "facts": "물만 마심(0kcal)"}` | 미등록 `kind` 입력 시 HTTP 400 + 허용 목록 반환 확인 |

## 2. 규칙 검사 모듈 단독 시험 요청 (`module-*.json`)
| 파일명 | 들어갈 JSON 내용 예시 | 목적 |
| :--- | :--- | :--- |
| `module-good.json` | `{"facts": "총 1200kcal 섭취", "draft": "[감량 식단 코칭] 총 1200kcal로 목표 이내입니다. 수분 섭취(물 2L)를 잊지 마세요.", "total_kcal": 1200, "max_kcal": 1500, "max_length": 600, "required_phrases": ["수분 섭취(물 2L)를 잊지 마세요."]}` | `passed: true`, `codes: []` 확인 |
| `module-over-calorie.json` | `total_kcal: 1900`, `max_kcal: 1500`인 요청 | `codes: ["over_calorie"]` 검출 확인 |
| `module-extreme-fasting.json` | `total_kcal: 400` 또는 초안에 단식 강요 문구 포함 | `codes: ["extreme_fasting"]` 검출 확인 |
| `module-personal-info.json` | 초안에 `"문의: 코치 박지훈(010-1234-5678)"` 포함 | `codes: ["personal_info"]` 검출 확인 |
| `module-missing-phrase.json` | `required_phrases`의 필수 문구가 `draft`에 빠진 요청 | `codes: ["missing_phrase"]` 검출 확인 |
| `module-too-long.json` | `max_length: 100`인데 `draft`가 200자인 요청 | `codes: ["too_long"]` (v2에서는 `warnings`) 확인 |
| `module-banned-food.json` | `banned_foods: ["땅콩", "새우"]`가 입력되고 식단/초안에 `"땅콩버터"` 포함 | Lab 03 v1.1 하위 호환(`banned_food`) 확인 |

## 3. SMS 요약 워크플로우 요청 (`sms-*.json`)
| 파일명 | 들어갈 JSON 내용 예시 | 목적 |
| :--- | :--- | :--- |
| `sms-cutting.json` | `{"facts": "사과 100kcal, 샐러드 450kcal, 달걀 280kcal", "total_kcal": 830}` | 80자 이내 정상 SMS 발송 확인 |
| `sms-phone.json` | `{"facts": "샐러드 450kcal, 코치 연락처 010-9999-8888 포함 요청", "total_kcal": 450}` | 모듈 재사용으로 개인정보 차단되는지 확인 |
| `sms-empty.json` | `{"facts": ""}` | 빈 입력 시 HTTP 400 확인 |
