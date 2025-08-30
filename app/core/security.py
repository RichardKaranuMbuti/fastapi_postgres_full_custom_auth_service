# app/core/security.py - Enhanced with environment-based bcrypt rounds

from datetime import datetime, timedelta
from typing import Any, Dict, Optional, Union
from jose import JWTError, jwt
from passlib.context import CryptContext
from app.config.settings import settings
from app.core.exceptions import InvalidTokenException, TokenExpiredException
import asyncio
from concurrent.futures import ThreadPoolExecutor


# Environment-based bcrypt rounds
bcrypt_rounds = 10 if settings.ENVIRONMENT == "development" else 12

# Password hashing with optimized rounds
pwd_context = CryptContext(
    schemes=["bcrypt"], 
    deprecated="auto",
    bcrypt__rounds=bcrypt_rounds
)

# Thread pool for CPU-intensive operations
thread_pool = ThreadPoolExecutor(max_workers=4)


class SecurityUtils:
    """Security utilities for password hashing and JWT operations"""
    
    @staticmethod
    async def hash_password_async(password: str) -> str:
        """Hash a password asynchronously to avoid blocking"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            thread_pool, 
            pwd_context.hash, 
            password
        )
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a password (synchronous version)"""
        return pwd_context.hash(password)
    
    @staticmethod
    async def verify_password_async(plain_password: str, hashed_password: str) -> bool:
        """Verify a password asynchronously"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            thread_pool,
            pwd_context.verify,
            plain_password,
            hashed_password
        )
    
    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash"""
        return pwd_context.verify(plain_password, hashed_password)
    
    @staticmethod
    def create_access_token(
        data: Dict[str, Any],
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """Create JWT access token"""
        to_encode = data.copy()
        
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(
                minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
            )
        
        to_encode.update({"exp": expire, "type": "access"})
        
        encoded_jwt = jwt.encode(
            to_encode,
            settings.SECRET_KEY,
            algorithm=settings.ALGORITHM
        )
        
        return encoded_jwt
    
    @staticmethod
    def create_refresh_token(
        data: Dict[str, Any],
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """Create JWT refresh token"""
        to_encode = data.copy()
        
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(
                days=settings.REFRESH_TOKEN_EXPIRE_DAYS
            )
        
        to_encode.update({"exp": expire, "type": "refresh"})
        
        encoded_jwt = jwt.encode(
            to_encode,
            settings.SECRET_KEY,
            algorithm=settings.ALGORITHM
        )
        
        return encoded_jwt
    
    @staticmethod
    def create_email_verification_token(email: str) -> str:
        """Create email verification token"""
        expire = datetime.utcnow() + timedelta(
            hours=settings.EMAIL_VERIFICATION_EXPIRE_HOURS
        )
        
        to_encode = {
            "email": email,
            "exp": expire,
            "type": "email_verification"
        }
        
        encoded_jwt = jwt.encode(
            to_encode,
            settings.SECRET_KEY,
            algorithm=settings.ALGORITHM
        )
        
        return encoded_jwt
    
    @staticmethod
    def decode_token(token: str) -> Dict[str, Any]:
        """Decode and validate JWT token"""
        try:
            payload = jwt.decode(
                token,
                settings.SECRET_KEY,
                algorithms=[settings.ALGORITHM]
            )
            
            # Check if token is expired
            exp = payload.get("exp")
            if exp and datetime.utcnow().timestamp() > exp:
                raise TokenExpiredException()
            
            return payload
            
        except JWTError:
            raise InvalidTokenException()
    
    @staticmethod
    def verify_token_type(payload: Dict[str, Any], expected_type: str) -> bool:
        """Verify token type matches expected type"""
        token_type = payload.get("type")
        return token_type == expected_type