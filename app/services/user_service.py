from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
import uuid
import asyncio

from app.core.security import SecurityUtils
from app.core.exceptions import (
    UserNotFoundException,
    UserAlreadyExistsException,
    InvalidCredentialsException,
    EmailNotVerifiedException,
    InvalidTokenException
)
from app.models.user import UserCreate, UserUpdate, UserResponse
from app.models.database import User
from app.repositories.user_repository import user_repository
from app.services.background_service import background_service


class UserService:
    def __init__(self):
        self.repository = user_repository
        self.background_service = background_service

    async def create_user(self, db: AsyncSession, user_create: UserCreate) -> UserResponse:
        """Create a new user - optimized for speed"""
        # Check if user already exists in single query
        exists_check = await self.repository.check_user_exists(
            db, user_create.email, user_create.username
        )
        
        if exists_check["email_exists"]:
            raise UserAlreadyExistsException()
        if exists_check["username_exists"]:
            raise UserAlreadyExistsException()

        # Hash password asynchronously (this doesn't use the DB session)
        hashed_password = await SecurityUtils.hash_password_async(user_create.password)
        
        # Create user
        user = await self.repository.create_user(db, user_create, hashed_password)
        
        # Generate verification token
        verification_token = SecurityUtils.create_email_verification_token(user.email)
        await self.repository.set_verification_token(db, user, verification_token)
        
        # Send verification email in background (non-blocking)
        self.background_service.send_verification_email_bg(user.email, verification_token)
        
        return UserResponse.from_orm(user)

    async def get_user_by_id(self, db: AsyncSession, user_id: uuid.UUID) -> UserResponse:
        """Get user by ID"""
        user = await self.repository.get(db, user_id)
        if not user:
            raise UserNotFoundException()
        return UserResponse.from_orm(user)

    async def get_user_by_email(self, db: AsyncSession, email: str) -> Optional[User]:
        """Get user by email (for internal use)"""
        return await self.repository.get_by_email(db, email)

    async def get_user_by_username(self, db: AsyncSession, username: str) -> Optional[User]:
        """Get user by username (for internal use)"""
        return await self.repository.get_by_username(db, username)

    async def get_user_by_email_or_username(
        self, 
        db: AsyncSession, 
        email_or_username: str
    ) -> Optional[User]:
        """Get user by email or username (for internal use)"""
        return await self.repository.get_by_email_or_username(db, email_or_username)

    async def update_user(
        self, 
        db: AsyncSession, 
        user_id: uuid.UUID, 
        user_update: UserUpdate
    ) -> UserResponse:
        """Update user information"""
        user = await self.repository.get(db, user_id)
        if not user:
            raise UserNotFoundException()

        # Check if username is being updated and not taken
        if user_update.username and user_update.username != user.username:
            existing_user = await self.repository.get_by_username(db, user_update.username)
            if existing_user:
                raise UserAlreadyExistsException()

        updated_user = await self.repository.update(db, user, user_update)
        return UserResponse.from_orm(updated_user)

    async def change_password(
        self, 
        db: AsyncSession, 
        user_id: uuid.UUID, 
        current_password: str, 
        new_password: str
    ) -> bool:
        """Change user password"""
        user = await self.repository.get(db, user_id)
        if not user:
            raise UserNotFoundException()

        # Verify current password
        if not SecurityUtils.verify_password(current_password, user.hashed_password):
            raise InvalidCredentialsException()

        # Hash new password and update
        hashed_password = SecurityUtils.hash_password(new_password)
        await self.repository.update_password(db, user, hashed_password)
        return True

    async def verify_email(self, db: AsyncSession, token: str) -> bool:
        """Verify user email with token"""
        try:
            payload = SecurityUtils.decode_token(token)
            
            if not SecurityUtils.verify_token_type(payload, "email_verification"):
                raise InvalidTokenException()
            
            email = payload.get("email")
            if not email:
                raise InvalidTokenException()

            user = await self.repository.get_by_email(db, email)
            if not user:
                raise UserNotFoundException()

            if user.is_verified:
                return True  # Already verified

            # Verify email
            await self.repository.verify_email(db, user)
            
            # Send welcome email
            await self.email_service.send_welcome_email(user.email, user.first_name)
            
            return True

        except Exception:
            raise InvalidTokenException()

    async def resend_verification_email(self, db: AsyncSession, email: str) -> bool:
        """Resend verification email"""
        user = await self.repository.get_by_email(db, email)
        if not user:
            raise UserNotFoundException()

        if user.is_verified:
            return True  # Already verified

        # Generate new verification token
        verification_token = SecurityUtils.create_email_verification_token(user.email)
        await self.repository.set_verification_token(db, user, verification_token)
        
        # Send verification email
        return await self.email_service.send_verification_email(user.email, verification_token)

    async def request_password_reset(self, db: AsyncSession, email: str) -> bool:
        """Request password reset"""
        user = await self.repository.get_by_email(db, email)
        if not user:
            # Don't reveal if email exists
            return True

        # Generate reset token
        reset_token = SecurityUtils.create_email_verification_token(user.email)
        
        # Send reset email
        return await self.email_service.send_password_reset_email(user.email, reset_token)

    async def reset_password(self, db: AsyncSession, token: str, new_password: str) -> bool:
        """Reset password with token"""
        try:
            payload = SecurityUtils.decode_token(token)
            
            if not SecurityUtils.verify_token_type(payload, "email_verification"):
                raise InvalidTokenException()
            
            email = payload.get("email")
            if not email:
                raise InvalidTokenException()

            user = await self.repository.get_by_email(db, email)
            if not user:
                raise UserNotFoundException()

            # Hash new password and update
            hashed_password = SecurityUtils.hash_password(new_password)
            await self.repository.update_password(db, user, hashed_password)
            
            return True

        except Exception:
            raise InvalidTokenException()

    async def deactivate_user(self, db: AsyncSession, user_id: uuid.UUID) -> bool:
        """Deactivate user account"""
        user = await self.repository.get(db, user_id)
        if not user:
            raise UserNotFoundException()

        await self.repository.deactivate_user(db, user)
        return True

    async def activate_user(self, db: AsyncSession, user_id: uuid.UUID) -> bool:
        """Activate user account"""
        user = await self.repository.get(db, user_id)
        if not user:
            raise UserNotFoundException()

        await self.repository.activate_user(db, user)
        return True

    async def get_users(
        self, 
        db: AsyncSession, 
        skip: int = 0, 
        limit: int = 100
    ) -> List[UserResponse]:
        """Get list of users (admin only)"""
        users = await self.repository.get_multi(db, skip, limit)
        return [UserResponse.from_orm(user) for user in users]

    async def authenticate_user(self, db: AsyncSession, email: str, password: str) -> User:
        """Authenticate user for login"""
        user = await self.repository.get_by_email(db, email)
        if not user:
            raise InvalidCredentialsException()

        if not SecurityUtils.verify_password(password, user.hashed_password):
            raise InvalidCredentialsException()

        if not user.is_active:
            raise InvalidCredentialsException()

        if not user.is_verified:
            raise EmailNotVerifiedException()

        # Update last login
        await self.repository.update_last_login(db, user)
        
        return user


# Service instance
user_service = UserService()