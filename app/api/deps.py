# Re-export commonly used dependencies for API routes
from app.core.dependencies import (
    get_db,
    get_current_user,
    get_current_active_user,
    get_current_verified_user,
    get_current_superuser,
    get_current_user_optional,
    RequirePermissions,
    ValidateRequest,
    rate_limit
)

__all__ = [
    "get_db",
    "get_current_user", 
    "get_current_active_user",
    "get_current_verified_user",
    "get_current_superuser",
    "get_current_user_optional",
    "RequirePermissions",
    "ValidateRequest",
    "rate_limit"
]