# AGENTS.md · 다이어트 칼로리 계산 & 코칭 키트 작업 규칙

이 파일은 **CLI 코딩 에이전트**(Antigravity, Claude Code, Codex 등)가 이 폴더에서 n8n 워크플로우를 만들 때 따르는 규칙입니다.

## 1. 작업 순서 (항상 이 순서)

1. 요청을 읽고, 만들 워크플로우의 **입력 · 노드 순서 · 결과 모양**을 3~5줄로 먼저 정리해 보여 준다. 모듈을 쓰면 **모듈 → 입력 → 결과 → 쓰는 곳** 표도 함께 보여 준다.
2. 워크플로우 JSON을 `my-work/<이름>.json`에 쓴다. 이미 있으면 그 파일을 고친다.
3. `uv run tools/flow.py check my-work/<이름>.json` → 오류(✘)가 없을 때까지 고친다.
4. 끝나면 한국어로 짧게 보고한다: 바꾼 노드, check 결과, 그리고 사람이 실행할 명령 두 줄.
   ```bash
   uv run tools/flow.py push my-work/<이름>.json
   uv run tools/flow.py test cases/<요청에 나온 테스트 파일>.json -v
   ```

## 2. 만들 워크플로우의 계약 (설계 기준)

| 무엇 | 파일 · 부르는 법 | 입력 | 결과 |
| --- | --- | --- | --- |
| 다이어트 키트 | `my-work/diet-kit.json` · `POST /webhook/my-diet-kit` | `kind`(필수), `facts`(필수, 식단 기록), `request` | `{"kind", "total_kcal", "needs_check_count", "route", "published", "coaching", "codes"}` |
| 식단 규칙 검사 모듈 | `my-work/diet-rule-check.json` · **Execute Workflow** (id `modDietRuleCheck01`) | `facts`, `draft`, `total_kcal`(숫자), `max_kcal`(숫자), `max_length`(숫자), `required_phrases`(목록) | `{"passed", "codes", "issues"}` |
| 모듈 시험용 웹훅 | `my-work/diet-rule-check-test.json` · `POST /webhook/my-diet-rule-check` | 모듈 입력과 같음 (본문) | 모듈 결과 그대로 |
| 식단 SMS | `my-work/diet-sms.json` · `POST /webhook/my-diet-sms` | `facts`(필수), `total_kcal`(숫자) | `{"sms", "published", "codes"}` |

### 설정 표 (`Kind settings` Code 노드 기준)
- 다이어트 종류 `kind`:
  - `cutting` (체지방 감량): `prefix: "[감량 식단 코칭]"`, `max_kcal: 1500`, `max_length: 600`, `required_phrases: ["수분 섭취(물 2L)를 잊지 마세요."]`
  - `bulk` (벌크업 증량): `prefix: "[벌크업 식단 코칭]"`, `max_kcal: 2800`, `max_length: 600`, `required_phrases: ["운동 직후 탄수화물과 단백질을 보충하세요."]`
  - `keto` (키토제닉): `prefix: "[키토제닉 코칭]"`, `max_kcal: 1800`, `max_length: 500`, `required_phrases: ["당류와 정제 탄수화물 제한을 유지하세요."]`
- 검사 코드 (`codes`):
  - `over_calorie`: `total_kcal`이 `max_kcal`을 초과함
  - `extreme_fasting`: `total_kcal`이 `1000` 미만이거나 초안에 극단적 단식 권유가 포함됨
  - `personal_info`: 전화번호·이메일 등 개인정보 포함
  - `too_long`: 초안 글자 수가 `max_length`를 초과함
  - `missing_phrase`: `required_phrases` 문장이 초안에 누락됨
