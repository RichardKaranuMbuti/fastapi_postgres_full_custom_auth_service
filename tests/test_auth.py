import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import User
from app.core.security import SecurityUtils


class TestAuthEndpoints:
    """Test authentication endpoints."""

    async def test_register_success(self, client: AsyncClient, sample_user_data: dict):
        """Test successful user registration."""
        response = await client.post("/api/v1/auth/register", json=sample_user_data)
        
        assert response.status_code == 201
        data = response.json()
        assert "user_id" in data
        assert "message" in data
        assert "verification" in data["message"].lower()

    async def test_register_duplicate_email(self, client: AsyncClient, test_user: User, sample_user_data: dict):
        """Test registration with duplicate email."""
        sample_user_data["email"] = test_user.email
        response = await client.post("/api/v1/auth/register", json=sample_user_data)
        
        assert response.status_code == 400
        assert "already exists" in response.json()["detail"]

    async def test_register_duplicate_username(self, client: AsyncClient, test_user: User, sample_user_data: dict):
        """Test registration with duplicate username."""
        sample_user_data["username"] = test_user.username
        response = await client.post("/api/v1/auth/register", json=sample_user_data)
        
        assert response.status_code == 400
        assert "already exists" in response.json()["detail"]

    async def test_register_invalid_password(self, client: AsyncClient, sample_user_data: dict):
        """Test registration with weak password."""
        sample_user_data["password"] = "weak"
        response = await client.post("/api/v1/auth/register", json=sample_user_data)
        
        assert response.status_code == 422

    async def test_login_success(self, client: AsyncClient, test_user: User):
        """Test successful login."""
        login_data = {
            "email": test_user.email,
            "password": "TestPassword123!"
        }
        response = await client.post("/api/v1/auth/login", json=login_data)
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        assert "expires_in" in data

    async def test_login_invalid_credentials(self, client: AsyncClient, test_user: User):
        """Test login with invalid credentials."""
        login_data = {
            "email": test_user.email,
            "password": "wrongpassword"
        }
        response = await client.post("/api/v1/auth/login", json=login_data)
        
        assert response.status_code == 401
        assert "Invalid" in response.json()["detail"]

    async def test_login_nonexistent_user(self, client: AsyncClient):
        """Test login with nonexistent user."""
        login_data = {
            "email": "nonexistent@example.com",
            "password": "password123"
        }
        response = await client.post("/api/v1/auth/login", json=login_data)
        
        assert response.status_code == 401

    async def test_refresh_token_success(self, client: AsyncClient, test_user: User):
        """Test successful token refresh."""
        # First login to get tokens
        login_data = {
            "email": test_user.email,
            "password": "TestPassword123!"
        }
        login_response = await client.post("/api/v1/auth/login", json=login_data)
        tokens = login_response.json()
        
        # Use refresh token
        refresh_data = {"refresh_token": tokens["refresh_token"]}
        response = await client.post("/api/v1/auth/refresh", json=refresh_data)
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data

    async def test_refresh_token_invalid(self, client: AsyncClient):
        """Test refresh with invalid token."""
        refresh_data = {"refresh_token": "invalid_token"}
        response = await client.post("/api/v1/auth/refresh", json=refresh_data)
        
        assert response.status_code == 401

    async def test_get_current_user(self, client: AsyncClient, auth_headers: dict, test_user: User):
        """Test getting current user information."""
        response = await client.get("/api/v1/auth/me", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == test_user.email
        assert data["username"] == test_user.username
        assert data["id"] == test_user.id

    async def test_get_current_user_unauthorized(self, client: AsyncClient):
        """Test getting current user without authentication."""
        response = await client.get("/api/v1/auth/me")
        
        assert response.status_code == 401

    async def test_get_current_user_invalid_token(self, client: AsyncClient):
        """Test getting current user with invalid token."""
        headers = {"Authorization": "Bearer invalid_token"}
        response = await client.get("/api/v1/auth/me", headers=headers)
        
        assert response.status_code == 401

    async def test_change_password_success(self, client: AsyncClient, auth_headers: dict):
        """Test successful password change."""
        password_data = {
            "current_password": "TestPassword123!",
            "new_password": "NewPassword123!"
        }
        response = await client.post("/api/v1/auth/change-password", json=password_data, headers=auth_headers)
        
        assert response.status_code == 200
        assert "success" in response.json()["message"].lower()

    async def test_change_password_wrong_current(self, client: AsyncClient, auth_headers: dict):
        """Test password change with wrong current password."""
        password_data = {
            "current_password": "wrongpassword",
            "new_password": "NewPassword123!"
        }
        response = await client.post("/api/v1/auth/change-password", json=password_data, headers=auth_headers)
        
        assert response.status_code == 400
        assert "incorrect" in response.json()["detail"].lower()

    async def test_verify_email_success(self, client: AsyncClient, db_session: AsyncSession):
        """Test successful email verification."""
        # Create an unverified user
        from app.repositories.user_repository import user_repository
        from app.models.user import UserCreate
        
        user_create = UserCreate(
            email="unverified@example.com",
            username="unverified",
            first_name="Test",
            last_name="User",
            password="TestPassword123!"
        )
        
        hashed_password = SecurityUtils.hash_password(user_create.password)
        user = await user_repository.create_user(db_session, user_create, hashed_password)
        
        # Create verification token
        token = SecurityUtils.create_email_verification_token(user.email)
        
        # Verify email
        verify_data = {"token": token}
        response = await client.post("/api/v1/auth/verify-email", json=verify_data)
        
        assert response.status_code == 200
        assert "verified" in response.json()["message"].lower()

    async def test_verify_email_invalid_token(self, client: AsyncClient):
        """Test email verification with invalid token."""
        verify_data = {"token": "invalid_token"}
        response = await client.post("/api/v1/auth/verify-email", json=verify_data)
        
        assert response.status_code == 400

    async def test_logout(self, client: AsyncClient, auth_headers: dict):
        """Test logout endpoint."""
        response = await client.post("/api/v1/auth/logout", headers=auth_headers)
        
        assert response.status_code == 200
        assert "success" in response.json()["message"].lower()

    async def test_forgot_password(self, client: AsyncClient, test_user: User):
        """Test password reset request."""
        reset_data = {"email": test_user.email}
        response = await client.post("/api/v1/auth/forgot-password", json=reset_data)
        
        assert response.status_code == 200
        # Should always return success to not reveal if email exists

    async def test_reset_password_success(self, client: AsyncClient, test_user: User):
        """Test successful password reset."""
        # Create reset token
        reset_token = SecurityUtils.create_email_verification_token(test_user.email)
        
        reset_data = {
            "token": reset_token,
            "new_password": "ResetPassword123!"
        }
        response = await client.post("/api/v1/auth/reset-password", json=reset_data)
        
        assert response.status_code == 200
        assert "success" in response.json()["message"].lower()

    async def test_reset_password_invalid_token(self, client: AsyncClient):
        """Test password reset with invalid token."""
        reset_data = {
            "token": "invalid_token",
            "new_password": "ResetPassword123!"
        }
        response = await client.post("/api/v1/auth/reset-password", json=reset_data)
        
        assert response.status_code == 400