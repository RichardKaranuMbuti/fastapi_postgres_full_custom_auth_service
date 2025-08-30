from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.core.database import get_db_session
from app.core.exceptions import InvalidTokenException, PermissionDeniedException
from app.models.database import User
from app.services.auth_service import auth_service

# HTTP Bearer token scheme
security = HTTPBearer()


async def get_db() -> AsyncSession:
    """Get database session dependency"""
    async for session in get_db_session():
        yield session


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """Get current authenticated user"""
    try:
        token = credentials.credentials
        user = await auth_service.get_current_user(db, token)
        return user
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """Get current active user"""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    return current_user


async def get_current_verified_user(
    current_user: User = Depends(get_current_active_user)
) -> User:
    """Get current verified user"""
    if not current_user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unverified user"
        )
    return current_user


async def get_current_superuser(
    current_user: User = Depends(get_current_verified_user)
) -> User:
    """Get current superuser"""
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    return current_user


# Optional authentication (for public endpoints that can benefit from user context)
async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
    db: AsyncSession = Depends(get_db)
) -> Optional[User]:
    """Get current user if authenticated, None otherwise"""
    if not credentials:
        return None
    
    try:
        token = credentials.credentials
        user = await auth_service.get_current_user(db, token)
        if user.is_active:
            return user
    except Exception:
        pass
    
    return None


# Permission-based dependencies
class RequirePermissions:
    """Factory for permission-based dependencies"""
    
    @staticmethod
    def require_verified():
        """Require verified user"""
        return Depends(get_current_verified_user)
    
    @staticmethod
    def require_active():
        """Require active user"""
        return Depends(get_current_active_user)
    
    @staticmethod
    def require_superuser():
        """Require superuser"""
        return Depends(get_current_superuser)
    
    @staticmethod
    def require_self_or_superuser(user_id_field: str = "user_id"):
        """Require user to be accessing their own resources or be a superuser"""
        async def _require_self_or_superuser(
            user_id: int,
            current_user: User = Depends(get_current_verified_user)
        ) -> User:
            if current_user.id != user_id and not current_user.is_superuser:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Not enough permissions"
                )
            return current_user
        
        return _require_self_or_superuser


# Rate limiting dependency (placeholder for future implementation)
async def rate_limit():
    """Rate limiting dependency - implement with Redis in production"""
    # This would typically check Redis for rate limiting
    # For now, it's a placeholder
    pass


# Validation dependencies
class ValidateRequest:
    """Request validation dependencies"""
    
    @staticmethod
    async def validate_pagination(skip: int = 0, limit: int = 100):
        """Validate pagination parameters"""
        if skip < 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Skip must be non-negative"
            )
        if limit <= 0 or limit > 1000:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Limit must be between 1 and 1000"
            )
        return {"skip": skip, "limit": limit}