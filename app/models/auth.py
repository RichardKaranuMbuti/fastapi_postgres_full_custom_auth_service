from pydantic import BaseModel, EmailStr
from typing import Optional
import uuid


# Login Request Schema
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


# Token Response Schema
class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # in seconds


# Token Refresh Request Schema
class TokenRefresh(BaseModel):
    refresh_token: str


# Token Payload Schema (for internal use)
class TokenPayload(BaseModel):
    user_id: Optional[uuid.UUID] = None  # Changed from int to UUID
    email: Optional[str] = None
    exp: Optional[int] = None
    type: Optional[str] = None


# Email Verification Request Schema
class EmailVerificationRequest(BaseModel):
    email: EmailStr


# Email Verification Confirm Schema
class EmailVerificationConfirm(BaseModel):
    token: str


# Password Reset Request Schema
class PasswordResetRequest(BaseModel):
    email: EmailStr


# Generic Message Response Schema
class MessageResponse(BaseModel):
    message: str


# Registration Response Schema
class RegistrationResponse(BaseModel):
    message: str
    user_id: uuid.UUID  # Changed from int to UUID