from pydantic import BaseModel
from typing import List, Dict, Any, Optional

class UserRegister(BaseModel):
    nickname: str
    name: str
    password: str

class UserLogin(BaseModel):
    nickname: str
    password: str

class TokenResponse(BaseModel):
    token: str
    message: str

class UserProfileResponse(BaseModel):
    nickname: str
    name: str

class FriendStatusResponse(BaseModel):
    nickname: str
    status: str

class InitialDataResponse(BaseModel):
    friends: List[FriendStatusResponse]
    pending: List[str]

class CallInvite(BaseModel):
    target_nickname: str

class CallAccept(BaseModel):
    caller_nickname: str

class CallAcceptResponse(BaseModel):
    relay_ip: str
    relay_port: int
    token: str
    callee_nickname: str

class GenericResponse(BaseModel):
    success: bool
    message: str