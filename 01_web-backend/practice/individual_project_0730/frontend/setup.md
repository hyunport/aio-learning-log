# 실행 순서

## 1. 백엔드

```powershell
cd backend
python -m uvicorn app.main:app --reload
```

## 2. 프론트엔드

새 PowerShell 창에서 실행합니다.

```powershell
cd frontend
python -m pip install -r requirements.txt
python -m streamlit run app.py
```
