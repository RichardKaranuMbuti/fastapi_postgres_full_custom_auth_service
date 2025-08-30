# app/api/v1/endpoints/users.py - Updated for UUID
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, Query, Path
from sqlalchemy.ext.asyncio import AsyncSession
import uuid

from app.api.deps import (
    get_db, 
    get_current_verified_user, 
    get_current_superuser,
    RequirePermissions,
    ValidateRequest
)
from app.models.user import UserResponse, UserUpdate, UserListResponse
from app.models.auth import MessageResponse
from app.models.database import User
from app.services.user_service import user_service
from app.core.exceptions import (
    UserNotFoundException,
    UserAlreadyExistsException,
    PermissionDeniedException
)

router = APIRouter()

@router.get("/me", response_model=UserResponse)
async def get_my_profile(
    current_user: User = Depends(get_current_verified_user)
):
    """Get current user's profile information."""
    return UserResponse.from_orm(current_user)

@router.put("/me", response_model=UserResponse)
async def update_my_profile(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Update current user's profile information."""
    try:
        return await user_service.update_user(db, current_user.id, user_update)
    except UserAlreadyExistsException:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken"
        )

@router.delete("/me", response_model=MessageResponse)
async def deactivate_my_account(
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Deactivate current user's account."""
    await user_service.deactivate_user(db, current_user.id)
    return MessageResponse(message="Account deactivated successfully")

@router.get("/{user_id}", response_model=UserResponse)
async def get_user_by_id(
    user_id: uuid.UUID = Path(..., description="User UUID"),  # Updated to UUID
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user by UUID."""
    # Check permissions: user can view their own profile or superuser can view any
    if current_user.id != user_id and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions to view this user"
        )
    
    try:
        return await user_service.get_user_by_id(db, user_id)
    except UserNotFoundException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

@router.put("/{user_id}", response_model=UserResponse)
async def update_user_by_id(
    user_id: uuid.UUID = Path(..., description="User UUID"),  # Updated to UUID
    user_update: UserUpdate = ...,
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Update user by UUID."""
    # Check permissions: user can update their own profile or superuser can update any
    if current_user.id != user_id and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions to update this user"
        )
    
    try:
        return await user_service.update_user(db, user_id, user_update)
    except UserNotFoundException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    except UserAlreadyExistsException:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken"
        )

# Admin-only endpoints remain similar but with UUID parameters
@router.get("/", response_model=List[UserListResponse])
async def list_users(
    pagination: dict = Depends(ValidateRequest.validate_pagination),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
):
    """List all users (Admin only)."""
    users = await user_service.get_users(
        db, 
        skip=pagination["skip"], 
        limit=pagination["limit"]
    )
    return [UserListResponse.from_orm(user) for user in users]

@router.post("/{user_id}/activate", response_model=MessageResponse)
async def activate_user(
    user_id: uuid.UUID = Path(..., description="User UUID"),  # Updated to UUID
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
):
    """Activate user account (Admin only)."""
    try:
        await user_service.activate_user(db, user_id)
        return MessageResponse(message="User activated successfully")
    except UserNotFoundException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

@router.post("/{user_id}/deactivate", response_model=MessageResponse)
async def deactivate_user(
    user_id: uuid.UUID = Path(..., description="User UUID"),  # Updated to UUID
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
):
    """Deactivate user account (Admin only)."""
    # Prevent superuser from deactivating themselves
    if current_user.id == user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot deactivate your own account"
        )
    
    try:
        await user_service.deactivate_user(db, user_id)
        return MessageResponse(message="User deactivated successfully")
    except UserNotFoundException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

@router.get("/search/", response_model=List[UserListResponse])
async def search_users(
    q: str = Query(..., min_length=2, description="Search query (username, email, or name)"),
    pagination: dict = Depends(ValidateRequest.validate_pagination),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
):
    """Search users (Admin only)."""
    users = await user_service.get_users(
        db,
        skip=pagination["skip"],
        limit=pagination["limit"]
    )
    
    # Simple filtering by query (in production, use database search)
    filtered_users = [
        user for user in users
        if (q.lower() in user.username.lower() or 
            q.lower() in user.email.lower() or
            q.lower() in f"{user.first_name} {user.last_name}".lower())
    ]
    
    return [UserListResponse.from_orm(user) for user in filtered_users]