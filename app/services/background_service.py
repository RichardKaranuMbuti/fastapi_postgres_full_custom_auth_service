import asyncio
import logging
from typing import Callable, Any
from app.services.email_service import email_service

logger = logging.getLogger(__name__)


class BackgroundTaskService:
    """Service for handling background tasks"""
    
    @staticmethod
    def create_task(coro: Callable, *args, **kwargs) -> asyncio.Task:
        """Create a background task that doesn't block the response"""
        async def safe_task():
            try:
                if asyncio.iscoroutinefunction(coro):
                    await coro(*args, **kwargs)
                else:
                    coro(*args, **kwargs)
            except Exception as e:
                logger.error(f"Background task failed: {e}", exc_info=True)
        
        return asyncio.create_task(safe_task())
    
    @staticmethod
    def send_verification_email_bg(email: str, token: str) -> asyncio.Task:
        """Send verification email in background"""
        return BackgroundTaskService.create_task(
            email_service.send_verification_email,
            email,
            token
        )
    
    @staticmethod
    def send_welcome_email_bg(email: str, first_name: str) -> asyncio.Task:
        """Send welcome email in background"""
        return BackgroundTaskService.create_task(
            email_service.send_welcome_email,
            email,
            first_name
        )
    
    @staticmethod
    def send_password_reset_email_bg(email: str, token: str) -> asyncio.Task:
        """Send password reset email in background"""
        return BackgroundTaskService.create_task(
            email_service.send_password_reset_email,
            email,
            token
        )


# Service instance
background_service = BackgroundTaskService()