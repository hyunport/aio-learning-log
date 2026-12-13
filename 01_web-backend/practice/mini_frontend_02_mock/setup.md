# 통합 개발 환경 설정 및 실행 안내

이 문서는 `frontend`와 `backend` 프로젝트를 로컬 Windows 환경에서 함께 설치하고 실행하는 방법을 설명한다.

## 1. 프로젝트 구성

```text
mini_frontend_02_mock/
├─ frontend/       # Streamlit 사용자 화면
├─ backend/        # FastAPI API 서버
├─ plan.md         # 개발 계획서
└─ setup.md        # 통합 설치 및 실행 안내
```

프런트엔드와 백엔드는 사용하는 패키지와 버전이 다르므로 각각 별도의 Python 가상환경을 사용한다.

## 2. 사전 준비

- Windows 10 또는 11
- PowerShell
- Python 3.11 이상
- 인터넷 연결
- Gemini 채팅 기능을 사용할 경우 Gemini API 키

설치된 Python 버전을 확인한다.

```powershell
python --version
```

이후 명령은 프로젝트 루트에서 시작한다.

```powershell
cd C:\mini_frontend\mini_frontend_02_mock
```

## 3. 백엔드 설정

### 3.1 가상환경 생성

```powershell
cd backend
python -m venv .venv
```

### 3.2 가상환경 활성화

```powershell
.\.venv\Scripts\Activate.ps1
```

PowerShell에서 스크립트 실행이 차단되면 현재 터미널에서만 실행 정책을 변경한 뒤 다시 활성화한다.

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 3.3 패키지 설치

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 3.4 환경 변수 설정

`backend` 디렉터리에 `.env` 파일을 생성하고 다음 값을 입력한다.

```env
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-2.5-flash-lite
```

- `GEMINI_API_KEY`는 실제 발급받은 키로 교체한다.
- `.env`에는 비밀 정보가 들어가므로 Git에 커밋하지 않는다.
- Gemini 채팅 기능을 사용하지 않는 경우에도 백엔드는 실행할 수 있지만, 채팅 API 호출은 실패할 수 있다.

### 3.5 백엔드 실행

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

정상적으로 실행되면 다음 주소를 사용할 수 있다.

- API 문서: <http://127.0.0.1:8000/docs>
- OpenAPI 명세: <http://127.0.0.1:8000/openapi.json>

현재 프런트엔드에는 `GET /health` 호출 화면이 있지만 백엔드의 `/health` API는 아직 구현되지 않았다. 해당 화면은 개발 계획의 기본 연결 단계가 완료된 후 정상 동작한다.

### 3.6 백엔드 테스트

백엔드 서버 실행 여부와 관계없이 별도 PowerShell에서 실행할 수 있다.

```powershell
cd C:\mini_frontend\mini_frontend_02_mock\backend
.\.venv\Scripts\Activate.ps1
python -m pytest
```

## 4. 프런트엔드 설정

백엔드 실행 터미널은 그대로 두고 새로운 PowerShell을 연다.

### 4.1 가상환경 생성

```powershell
cd C:\mini_frontend\mini_frontend_02_mock\frontend
python -m venv .venv
```

### 4.2 가상환경 활성화

```powershell
.\.venv\Scripts\Activate.ps1
```

PowerShell에서 스크립트 실행이 차단되면 다음 명령을 사용한다.

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 4.3 패키지 설치

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4.4 프런트엔드 실행

```powershell
python -m streamlit run app.py
```

브라우저가 자동으로 열리지 않으면 다음 주소로 접속한다.

- Streamlit 화면: <http://localhost:8501>

현재 임시 로그인 정보는 다음과 같다.

```text
ID: id01
PWD: pwd01
```

이 로그인은 프런트엔드에 하드코딩된 개발용 기능이며 실제 회원 데이터베이스와 연결되어 있지 않다.

## 5. 전체 실행 순서

두 개의 PowerShell 터미널을 사용한다.

### 터미널 1: 백엔드

```powershell
cd C:\mini_frontend\mini_frontend_02_mock\backend
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 터미널 2: 프런트엔드

```powershell
cd C:\mini_frontend\mini_frontend_02_mock\frontend
.\.venv\Scripts\Activate.ps1
python -m streamlit run app.py
```

실행 흐름은 다음과 같다.

```text
브라우저
   │
   ▼
Streamlit frontend
http://localhost:8501
   │
   ▼
FastAPI backend
http://127.0.0.1:8000
   │
   └─ Gemini API
```

## 6. 서버 종료

각 서버가 실행 중인 PowerShell에서 `Ctrl+C`를 누른다.

가상환경을 종료하려면 다음 명령을 실행한다.

```powershell
deactivate
```

## 7. 문제 해결

### 가상환경 활성화가 차단되는 경우

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

현재 PowerShell에만 적용되며 창을 닫으면 원래 정책으로 돌아간다.

### `ModuleNotFoundError`가 발생하는 경우

현재 위치와 활성화된 가상환경을 확인한 뒤 패키지를 다시 설치한다.

```powershell
python -m pip install -r requirements.txt
```

프런트엔드와 백엔드의 가상환경을 서로 바꾸어 사용하지 않는다.

### 백엔드에 연결할 수 없는 경우

1. 백엔드 터미널에서 오류 없이 서버가 실행 중인지 확인한다.
2. 브라우저에서 <http://127.0.0.1:8000/docs>가 열리는지 확인한다.
3. 백엔드가 `8000` 포트를 사용 중인지 확인한다.
4. 프런트엔드의 API 기본 주소가 `http://127.0.0.1:8000`인지 확인한다.

### Gemini 채팅 요청이 실패하는 경우

1. `backend/.env` 파일이 존재하는지 확인한다.
2. `GEMINI_API_KEY` 값이 올바른지 확인한다.
3. 백엔드 서버를 재시작해 변경된 환경 변수를 다시 불러온다.
4. 인터넷 연결과 Gemini API 사용 한도를 확인한다.

### 한글이 깨지는 경우

- 소스와 문서를 UTF-8로 저장한다.
- PowerShell 출력만 깨진다면 다음 명령을 실행한 후 다시 확인한다.

```powershell
chcp 65001
```

## 8. 최초 설치 확인 목록

- [ ] Python 3.11 이상이 설치되어 있다.
- [ ] `backend/.venv`가 생성되고 패키지가 설치되었다.
- [ ] 필요한 경우 `backend/.env`에 Gemini 설정을 입력했다.
- [ ] FastAPI 문서 화면이 열린다.
- [ ] 백엔드 테스트가 통과한다.
- [ ] `frontend/.venv`가 생성되고 패키지가 설치되었다.
- [ ] Streamlit 화면이 열린다.
- [ ] 임시 계정으로 로그인할 수 있다.
- [ ] 백엔드 구현 완료 후 상태 확인 화면이 정상 응답을 표시한다.

