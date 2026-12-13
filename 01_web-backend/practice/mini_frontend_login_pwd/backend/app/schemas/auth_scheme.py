# auth_scheme.py
from pydantic import BaseModel, Field

class AuthCreate(BaseModel):
    id:str
    pwd:str
    name:str

class AuthLogin(BaseModel):
    id:str
    pwd:str

class AuthPublic(BaseModel):
    id:str
    name:str | None = None

class AuthPasswordUpdate(BaseModel):
    id: str
    current_pwd: str
    # new_pwd: str
    new_pwd: str = Field(min_length=4)
    # 새 비밀번호가 최소 4글자 이상인지 백엔드에서도 검사합니다.