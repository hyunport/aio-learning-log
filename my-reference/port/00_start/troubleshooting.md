# 문제 해결 순서

1. 현재 경로와 실행 파일의 위치를 확인합니다.
2. 가상환경이 활성화되었는지 확인합니다.
3. 패키지가 현재 Python에 설치되었는지 확인합니다.
4. `.env`의 변수 이름과 값 존재 여부를 확인합니다.
5. 외부 서비스의 주소와 상태를 확인합니다.
6. API 입력 형식과 서버 로그를 함께 확인합니다.

```powershell
Get-Location
python -c "import sys; print(sys.executable)"
python -m pip list
```

오류를 한꺼번에 수정하지 말고 Python → 애플리케이션 → DB/Redis → 외부 API 순서로 분리해서 확인합니다.

