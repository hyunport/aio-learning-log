# Python 프로젝트 구조

```text
project/
├─ app/
│  ├─ main.py       # 프로그램 조립과 시작
│  ├─ schemas.py    # 입력·출력 데이터 형태
│  └─ services.py   # 업무 로직
├─ tests/           # 자동 테스트
├─ .env.example     # 필요한 환경변수 이름
├─ requirements.txt # 실행 의존성
└─ README.md        # 실행법과 파일별 역할
```

파일 수를 늘리는 것이 목적이 아닙니다. HTTP, 데이터 구조, 업무 규칙, 테스트처럼 변경 이유가 다른 책임을 분리합니다.

