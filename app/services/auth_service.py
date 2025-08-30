from datetime import timedelta
from typing import Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import SecurityUtils
from app.core.exceptions import (
    InvalidCredentialsException,
    InvalidTokenException,
    UserNotFoundException,
    EmailNotVerifiedException
)
from app.models.auth import TokenResponse, LoginRequest
from app.models.user import UserCreate, UserResponse
from app.models.database import User
from app.services.user_service import user_service
from app.config.settings import settings


class AuthService:
    def __init__(self):
        self.user_service = user_service

    async def register(self, db: AsyncSession, user_create: UserCreate) -> Dict[str, Any]:
        """Register a new user"""
        user = await self.user_service.create_user(db, user_create)
        return {
            "message": "User registered successfully. Please check your email to verify your account.",
            "user_id": user.id
        }

    async def login(self, db: AsyncSession, login_request: LoginRequest) -> TokenResponse:
        """Authenticate user and return tokens"""
        # Authenticate user
        user = await self.user_service.authenticate_user(
            db, login_request.email, login_request.password
        )

        # Generate tokens with UUID converted to string for JSON serialization
        access_token = SecurityUtils.create_access_token(
            data={"user_id": str(user.id), "email": user.email}
        )
        
        refresh_token = SecurityUtils.create_refresh_token(
            data={"user_id": str(user.id), "email": user.email}
        )

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60  # Convert to seconds
        )

    async def refresh_token(self, db: AsyncSession, refresh_token: str) -> TokenResponse:
        """Refresh access token using refresh token"""
        try:
            # Decode refresh token
            payload = SecurityUtils.decode_token(refresh_token)
            
            # Verify token type
            if not SecurityUtils.verify_token_type(payload, "refresh"):
                raise InvalidTokenException()

            user_id_str = payload.get("user_id")
            email = payload.get("email")
            
            if not user_id_str or not email:
                raise InvalidTokenException()

            # Convert string back to UUID
            import uuid
            user_id = uuid.UUID(user_id_str)

            # Verify user still exists and is active
            user = await self.user_service.get_user_by_email(db, email)
            if not user or not user.is_active or user.id != user_id:
                raise InvalidTokenException()

            # Generate new tokens
            access_token = SecurityUtils.create_access_token(
                data={"user_id": str(user.id), "email": user.email}
            )
            
            new_refresh_token = SecurityUtils.create_refresh_token(
                data={"user_id": str(user.id), "email": user.email}
            )

            return TokenResponse(
                access_token=access_token,
                refresh_token=new_refresh_token,
                expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
            )

        except Exception:
            raise InvalidTokenException()

    async def verify_email(self, db: AsyncSession, token: str) -> Dict[str, str]:
        """Verify user email"""
        success = await self.user_service.verify_email(db, token)
        if success:
            return {"message": "Email verified successfully"}
        else:
            raise InvalidTokenException()

    async def resend_verification_email(self, db: AsyncSession, email: str) -> Dict[str, str]:
        """Resend verification email"""
        success = await self.user_service.resend_verification_email(db, email)
        if success:
            return {"message": "Verification email sent successfully"}
        else:
            raise UserNotFoundException()

    async def request_password_reset(self, db: AsyncSession, email: str) -> Dict[str, str]:
        """Request password reset"""
        await self.user_service.request_password_reset(db, email)
        return {"message": "If the email exists, a password reset link has been sent"}

    async def reset_password(
        self, 
        db: AsyncSession, 
        token: str, 
        new_password: str
    ) -> Dict[str, str]:
        """Reset password using token"""
        success = await self.user_service.reset_password(db, token, new_password)
        if success:
            return {"message": "Password reset successfully"}
        else:
            raise InvalidTokenException()

    async def change_password(
        self, 
        db: AsyncSession, 
        user_id: int, 
        current_password: str, 
        new_password: str
    ) -> Dict[str, str]:
        """Change user password"""
        success = await self.user_service.change_password(
            db, user_id, current_password, new_password
        )
        if success:
            return {"message": "Password changed successfully"}
        else:
            raise InvalidCredentialsException()

    async def get_current_user(self, db: AsyncSession, token: str) -> User:
        """Get current user from access token"""
        try:
            payload = SecurityUtils.decode_token(token)
            
            # Verify token type
            if not SecurityUtils.verify_token_type(payload, "access"):
                raise InvalidTokenException()

            user_id_str = payload.get("user_id")
            if not user_id_str:
                raise InvalidTokenException()

            # Convert string back to UUID
            import uuid
            user_id = uuid.UUID(user_id_str)

            user = await self.user_service.get_user_by_id(db, user_id)
            if not user:
                raise UserNotFoundException()

            # Get the actual User model from repository
            user_db = await user_service.repository.get(db, user_id)
            if not user_db or not user_db.is_active:
                raise InvalidTokenException()

            return user_db

        except Exception:
            raise InvalidTokenException()

    async def logout(self, db: AsyncSession, token: str) -> Dict[str, str]:
        """Logout user (token invalidation would be handled by client)"""
        # In a production app, you might want to add token blacklisting
        # For now, we just verify the token is valid
        await self.get_current_user(db, token)
        return {"message": "Logged out successfully"}


# Service instance
auth_service = AuthService()