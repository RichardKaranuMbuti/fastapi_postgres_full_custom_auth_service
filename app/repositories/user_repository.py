from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import and_, or_
from datetime import datetime

from app.repositories.base import BaseRepository
from app.models.database import User
from app.models.user import UserCreate, UserUpdate


class UserRepository(BaseRepository[User, UserCreate, UserUpdate]):
    def __init__(self):
        super().__init__(User)

    async def get_by_email(self, db: AsyncSession, email: str) -> Optional[User]:
        """Get user by email"""
        result = await db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def get_by_username(self, db: AsyncSession, username: str) -> Optional[User]:
        """Get user by username"""
        result = await db.execute(select(User).where(User.username == username))
        return result.scalar_one_or_none()

    async def get_by_email_or_username(
        self, 
        db: AsyncSession, 
        email_or_username: str
    ) -> Optional[User]:
        """Get user by email or username"""
        result = await db.execute(
            select(User).where(
                or_(User.email == email_or_username, User.username == email_or_username)
            )
        )
        return result.scalar_one_or_none()

    async def create_user(
        self, 
        db: AsyncSession, 
        user_create: UserCreate, 
        hashed_password: str
    ) -> User:
        """Create a new user with hashed password"""
        user_data = user_create.dict()
        user_data.pop('password', None)  # Remove plain password
        user_data['hashed_password'] = hashed_password
        
        db_user = User(**user_data)
        db.add(db_user)
        await db.commit()
        await db.refresh(db_user)
        return db_user

    async def verify_email(self, db: AsyncSession, user: User) -> User:
        """Mark user's email as verified"""
        user.is_verified = True
        user.email_verified_at = datetime.utcnow()
        user.verification_token = None
        
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user

    async def update_last_login(self, db: AsyncSession, user: User) -> User:
        """Update user's last login timestamp"""
        user.last_login = datetime.utcnow()
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user

    async def set_verification_token(
        self, 
        db: AsyncSession, 
        user: User, 
        token: str
    ) -> User:
        """Set email verification token"""
        user.verification_token = token
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user

    async def update_password(
        self, 
        db: AsyncSession, 
        user: User, 
        hashed_password: str
    ) -> User:
        """Update user password"""
        user.hashed_password = hashed_password
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user

    async def deactivate_user(self, db: AsyncSession, user: User) -> User:
        """Deactivate user account"""
        user.is_active = False
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user

    async def activate_user(self, db: AsyncSession, user: User) -> User:
        """Activate user account"""
        user.is_active = True
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user

    async def get_active_users(
        self, 
        db: AsyncSession, 
        skip: int = 0, 
        limit: int = 100
    ):
        """Get all active users"""
        result = await db.execute(
            select(User)
            .where(User.is_active == True)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def check_user_exists(
        self, 
        db: AsyncSession, 
        email: str, 
        username: str
    ) -> dict:
        """Check if user exists by email or username in single query"""
        result = await db.execute(
            select(User.email, User.username).where(
                or_(User.email == email, User.username == username)
            )
        )
        existing = result.fetchall()
        
        return {
            "email_exists": any(row[0] == email for row in existing),
            "username_exists": any(row[1] == username for row in existing)
        }


# Repository instance
user_repository = UserRepository()