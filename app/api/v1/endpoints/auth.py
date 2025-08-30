from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_verified_user, rate_limit
from app.models.auth import (
    LoginRequest, 
    TokenResponse, 
    TokenRefresh, 
    EmailVerificationRequest,
    EmailVerificationConfirm,
    PasswordResetRequest,
    MessageResponse,
    RegistrationResponse
)
from app.models.user import UserCreate, ChangePassword, ResetPassword, UserResponse
from app.models.database import User
from app.services.auth_service import auth_service
from app.core.exceptions import (
    InvalidCredentialsException,
    UserAlreadyExistsException,
    InvalidTokenException,
    UserNotFoundException,
    EmailNotVerifiedException
)

router = APIRouter()


@router.post("/register", response_model=RegistrationResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_create: UserCreate,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(rate_limit)
):
    """
    Register a new user account.
    
    - **email**: Valid email address
    - **username**: Unique username (3-30 characters, alphanumeric + underscore)
    - **first_name**: User's first name
    - **last_name**: User's last name  
    - **password**: Strong password (min 8 chars, uppercase, lowercase, digit, special char)
    
    Returns user ID and confirmation message. Email verification required before login.
    """
    try:
        result = await auth_service.register(db, user_create)
        return RegistrationResponse(**result)
    except UserAlreadyExistsException as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email or username already exists"
        )


@router.post("/login", response_model=TokenResponse)
async def login(
    login_request: LoginRequest,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(rate_limit)
):
    """
    Authenticate user and return access & refresh tokens.
    
    - **email**: User's email address
    - **password**: User's password
    
    Returns JWT tokens for API access. Email must be verified.
    """
    try:
        return await auth_service.login(db, login_request)
    except InvalidCredentialsException:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    except EmailNotVerifiedException:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Please verify your email before logging in"
        )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_access_token(
    token_refresh: TokenRefresh,
    db: AsyncSession = Depends(get_db)
):
    """
    Refresh access token using refresh token.
    
    - **refresh_token**: Valid refresh token
    
    Returns new access and refresh tokens.
    """
    try:
        return await auth_service.refresh_token(db, token_refresh.refresh_token)
    except InvalidTokenException:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )


@router.post("/verify-email", response_model=MessageResponse)
async def verify_email(
    verification: EmailVerificationConfirm,
    db: AsyncSession = Depends(get_db)
):
    """
    Verify user email address with token from email.
    
    - **token**: Email verification token from registration email
    
    Activates user account for login.
    """
    try:
        result = await auth_service.verify_email(db, verification.token)
        return MessageResponse(**result)
    except InvalidTokenException:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification token"
        )


@router.post("/resend-verification", response_model=MessageResponse)
async def resend_verification_email(
    request: EmailVerificationRequest,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(rate_limit)
):
    """
    Resend email verification link.
    
    - **email**: User's email address
    
    Sends new verification email if account exists and isn't verified.
    """
    try:
        result = await auth_service.resend_verification_email(db, request.email)
        return MessageResponse(**result)
    except UserNotFoundException:
        # Don't reveal if email exists
        return MessageResponse(message="If the email exists, a verification link has been sent")


@router.post("/forgot-password", response_model=MessageResponse)
async def request_password_reset(
    request: PasswordResetRequest,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(rate_limit)
):
    """
    Request password reset link.
    
    - **email**: User's email address
    
    Sends password reset email if account exists.
    """
    result = await auth_service.request_password_reset(db, request.email)
    return MessageResponse(**result)


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(
    reset_data: ResetPassword,
    db: AsyncSession = Depends(get_db)
):
    """
    Reset password using token from email.
    
    - **token**: Password reset token from email
    - **new_password**: New password (must meet strength requirements)
    
    Updates user password and invalidates reset token.
    """
    try:
        result = await auth_service.reset_password(
            db, reset_data.token, reset_data.new_password
        )
        return MessageResponse(**result)
    except InvalidTokenException:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token"
        )


@router.post("/change-password", response_model=MessageResponse)
async def change_password(
    password_data: ChangePassword,
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Change password for authenticated user.
    
    - **current_password**: Current password for verification
    - **new_password**: New password (must meet strength requirements)
    
    Requires valid authentication token.
    """
    try:
        result = await auth_service.change_password(
            db, 
            current_user.id, 
            password_data.current_password, 
            password_data.new_password
        )
        return MessageResponse(**result)
    except InvalidCredentialsException:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect"
        )


@router.post("/logout", response_model=MessageResponse)
async def logout(
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Logout current user.
    
    In a production app with token blacklisting, this would invalidate the token.
    For now, client should discard the token.
    """
    return MessageResponse(message="Logged out successfully")


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_verified_user)
):
    """
    Get current authenticated user information.
    
    Returns user profile data for authenticated user.
    """
    return UserResponse.from_orm(current_user)