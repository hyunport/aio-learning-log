# `reference/` 폴더 가이드 (단계별 참조용 정답/체크포인트 워크플로우)

실습 도중 특정 단계에서 막혔을 때 이어서 진행하거나 내 작업물(`my-work/*.json`)과 비교해 볼 수 있는 기준 워크플로우 JSON 파일들이 들어갑니다.

## 들어갈 파일 구성 예시
- `lab01-example2-diet-kit.json`: 1단계 설정 표(`Kind settings`)가 적용된 다이어트 키트 완성본
- `lab02-example1-rule-check.json`: 2단계 `modDietRuleCheck01` 서브 워크플로우 모듈 완성본
- `lab02-example1-rule-check-test.json`: 2단계 모듈 단독 시험용 웹훅 완성본
- `lab02-example2-kit-module.json`: `modDietRuleCheck01`을 호출하도록 리팩토링된 다이어트 키트 완성본
- `lab03-example1-rule-check.json`: 3단계 `banned_foods` 하위 호환 기능이 추가된 v1.1 모듈
- `lab03-example2-rule-check-v2.json`: 3단계 `blocking`/`warnings`로 출력 구조가 변경된 `modDietRuleCheck02` v2 모듈
- `lab03-example2-kit-v2.json`: `modDietRuleCheck02`를 연동한 다이어트 키트 v2 완성본
