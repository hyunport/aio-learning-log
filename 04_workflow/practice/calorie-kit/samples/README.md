# `samples/` 폴더 가이드 (비교용 원본 워크플로우)

이 폴더에는 **템플릿화(Lab 01) 전 단계**로, 다이어트 모드마다 복사해서 따로 만들어 둔 3개의 n8n 워크플로우 JSON 파일이 들어갑니다.

## 생성해야 할 파일 목록과 들어갈 내용

1. **`diet-cutting.json`** (체지방 감량 워크플로우)
   - 웹훅 경로: `POST /webhook/sample-diet-cutting`
   - 작성자 지시문: 머리말 `[감량 식단 코칭]`, 수분 섭취 안내 문구 포함 지시
   - 검사 규칙(Code): `total_kcal > 1500`이면 `over_calorie`, `max_length: 600`, 필수 문구 `"수분 섭취(물 2L)를 잊지 마세요."` 검사

2. **`diet-bulk.json`** (벌크업 증량 워크플로우)
   - 웹훅 경로: `POST /webhook/sample-diet-bulk`
   - 작성자 지시문: 머리말 `[벌크업 식단 코칭]`, 운동 직후 탄수화물·단백질 보충 문구 포함 지시
   - 검사 규칙(Code): `total_kcal > 2800`이면 `over_calorie`, `max_length: 600`, 필수 문구 `"운동 직후 탄수화물과 단백질을 보충하세요."` 검사

3. **`diet-keto.json`** (키토제닉 워크플로우)
   - 웹훅 경로: `POST /webhook/sample-diet-keto`
   - 작성자 지시문: 머리말 `[키토제닉 코칭]`, 당류 제한 문구 포함 지시
   - 검사 규칙(Code): `total_kcal > 1800`이면 `over_calorie`, `max_length: 500`, 필수 문구 `"당류와 정제 탄수화물 제한을 유지하세요."` 검사
