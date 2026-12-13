# FastAPI 백엔드 가상환경 및 패키지 설치 가이드

## 1. 문제 증상

서버 실행 시 다음과 같은 오류가 순서대로 발생할 수 있습니다.

```text
ModuleNotFoundError: No module named 'dotenv'
ModuleNotFoundError: No module named 'google'
ModuleNotFoundError: No module named 'supabase'
```

이는 FastAPI나 Uvicorn 자체의 문제가 아니라, 현재 서버를 실행하는 가상환경에 필요한 패키지가 설치되지 않았다는 뜻입니다.

Python은 코드를 위에서부터 불러오다가 처음 발견한 누락 패키지에서 실행을 멈춥니다. 따라서 하나를 설치하고 다시 실행하면 다음 누락 패키지 오류가 나타날 수 있습니다.

## 2. 핵심 원인

`requirements.txt`는 필요한 패키지와 버전을 기록한 목록일 뿐입니다. 파일이 존재한다고 해서 패키지가 자동으로 설치되지는 않습니다.

반드시 가상환경을 먼저 만들고 활성화한 다음, 해당 가상환경의 Python으로 `requirements.txt`를 설치해야 합니다.

잘못된 순서의 예:

```text
requirements 설치 → 가상환경 생성
```

이 경우 패키지가 기본 Python 환경에 설치되고, 나중에 만든 가상환경에는 패키지가 들어 있지 않을 수 있습니다.

또한 다음 명령은 올바른 requirements 설치 명령이 아닙니다.

```powershell
pip install requirements.txt
```

requirements 파일을 읽어서 설치하려면 반드시 `-r` 옵션이 필요합니다.

## 3. 올바른 최초 설치 순서

PowerShell에서 프로젝트의 `backend` 폴더로 이동합니다.

```powershell
cd C:\Port_수업자료\mini_frontend\mini_frontend_reserch\backend
```

가상환경을 생성합니다.

```powershell
python -m venv .venv
```

가상환경을 활성화합니다.

```powershell
.\.venv\Scripts\Activate.ps1
```

터미널 앞에 `(.venv)`가 표시되는지 확인합니다.

```text
(.venv) PS C:\...\backend>
```

가상환경의 pip를 업데이트하고 전체 의존성을 설치합니다.

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

설치 명령이 끝날 때 오류가 없어야 합니다. 빨간 오류가 발생했다면 설치가 완료된 것이 아닙니다.

## 4. 설치 환경 확인

현재 사용 중인 Python 경로를 확인합니다.

```powershell
python -c "import sys; print(sys.executable)"
```

정상적인 경우 다음 경로로 끝나야 합니다.

```text
backend\.venv\Scripts\python.exe
```

pip 역시 같은 가상환경을 사용하는지 확인합니다.

```powershell
python -m pip --version
```

출력 경로에 다음 내용이 포함되어야 합니다.

```text
backend\.venv\Lib\site-packages
```

`pip` 명령만 사용하는 것보다 다음 형식을 권장합니다.

```powershell
python -m pip install -r requirements.txt
```

이 형식을 사용하면 현재 선택된 Python에 정확히 패키지가 설치됩니다.

## 5. 설치 결과 검증

의존성 충돌 여부를 검사합니다.

```powershell
python -m pip check
```

정상이라면 다음과 같이 출력됩니다.

```text
No broken requirements found.
```

주요 패키지를 직접 불러와 확인할 수도 있습니다.

```powershell
python -c "import dotenv; from google import genai; import supabase; print('필수 패키지 정상')"
```

설치된 패키지와 버전은 다음 명령으로 확인합니다.

```powershell
python -m pip list
```

특정 패키지만 확인하려면 다음 명령을 사용합니다.

```powershell
python -m pip show python-dotenv google-genai supabase
```

## 6. 서버 실행

설치와 검증이 끝나면 `backend` 폴더에서 서버를 실행합니다.

```powershell
python -m uvicorn app.main:app --reload
```

정상 실행 시 다음과 같은 메시지가 표시됩니다.

```text
Uvicorn running on http://127.0.0.1:8000
Application startup complete.
```

브라우저에서 API 문서를 확인할 수 있습니다.

```text
http://127.0.0.1:8000/docs
```

## 7. 패키지가 계속 하나씩 누락될 때

`dotenv`, `google`, `supabase` 등을 하나씩 설치하기보다 전체 requirements를 다시 적용합니다.

```powershell
python -m pip install -r requirements.txt
```

파일에 지정된 버전과 현재 설치 버전이 서로 다르다면 다음 명령으로 지정 버전을 다시 적용할 수 있습니다.

```powershell
python -m pip install --force-reinstall -r requirements.txt
```

다만 `--force-reinstall`은 모든 패키지를 다시 설치하므로 일반 설치가 실패하거나 버전이 맞지 않을 때 사용합니다.

## 8. 가장 확실한 초기화 방법

가상환경 상태가 많이 꼬였다면 새 가상환경을 만드는 것이 가장 확실합니다. 실행 중인 Uvicorn을 `Ctrl+C`로 먼저 종료한 뒤 진행합니다.

기존 `.venv` 삭제는 복구가 어려운 작업이므로, 필요한 경우 삭제 전에 경로가 반드시 `backend\.venv`인지 확인해야 합니다.

새 가상환경을 만든 후 다음 순서를 다시 수행합니다.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
python -m uvicorn app.main:app --reload
```

## 9. 요약

정상 설치의 핵심 순서는 다음과 같습니다.

```text
가상환경 생성
    ↓
가상환경 활성화
    ↓
python -m pip install -r requirements.txt
    ↓
python -m pip check
    ↓
Uvicorn 실행
```

`requirements.txt`가 있어도 자동 설치되지는 않으며, 설치 대상은 반드시 현재 서버가 사용하는 가상환경이어야 합니다. 설치 중 오류가 발생했다면 Uvicorn의 `ModuleNotFoundError`보다 먼저 `pip install -r requirements.txt`의 마지막 오류를 확인해야 합니다.
