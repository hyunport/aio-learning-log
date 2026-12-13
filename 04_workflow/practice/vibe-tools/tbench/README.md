# tbench

HTTP · 웹훅을 **N번** 호출해 응답 시간 분포(`p50` · `p95` · `max` · **첫 호출 제외 p50**), 실패 원인(`connect` · `timeout` · `http_5xx` · `http_4xx`), 단계별 `timings` 평균을 실시간 Textual TUI 표와 스파크라인(`▁▂▃█`)으로 보여 주고, 전·후 결과를 비교하거나 기준 통과 여부를 종료 코드로 알리는 벤치마크 도구입니다.

## 설치 (`R14`)

```bash
cd ~/vibe/tbench
uv tool install --editable .
which tbench   # ~/.local/bin/tbench
```

## 사용법

```bash
# 1. 실시간 Textual TUI 실행 (R2 · R5 · R6 · R9)
tbench http://localhost:5678/webhook/my-helpdesk --body-file requests/faq-vpn-nocache.json -n 20

# 2. 텍스트(--plain) 출력 및 워밍업 · 동시 호출 · 헤더 마스킹 저장 (R1 · R4 · R6 · R7 · R8 · R11)
tbench http://localhost:5678/webhook/my-helpdesk \
  --body-file requests/faq-vpn.json -n 10 --warmup 1 --concurrency 2 \
  --header "Authorization: Bearer sk-..." \
  --save before.json --log runs.jsonl --plain

# 3. 변경 전·후 결과 비교 (URL · 본문 해시 · N 불일치 경고 포함, R3)
tbench compare before.json after.json

# 4. 배포 전 기준 검사 (종료 코드 0=PASS, 1=FAIL, R10)
tbench http://localhost:5678/webhook/my-helpdesk --body-file requests/faq-vpn.json -n 5 --max-p95 2.5 --max-failures 0

# 5. 프로필 저장 및 어느 폴더에서나 이름으로 실행 (R12)
tbench profile save vpn http://localhost:5678/webhook/my-helpdesk --body-file requests/faq-vpn.json -n 5
tbench run vpn --plain

# 6. 저장된 측정 기록 목록 조회 (R13)
tbench history
```

## TUI 단축키

- `s` : 현재 측정 결과 저장 (`~/.tbench/history/`)
- `c` : 최근 저장된 두 결과 비교 표 표시
- `h` : 측정 기록 목록(`history`) 표시
- `r` : `requests/*.json` 목록에서 요청 본문 골라 다시 실행
- `q` : 종료

## 테스트 (`pytest` 로컬 가짜 서버)

```bash
uv run pytest -q
```
