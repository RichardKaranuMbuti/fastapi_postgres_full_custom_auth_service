import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import User


class TestUserEndpoints:
    """Test user management endpoints."""

    async def test_get_my_profile(self, client: AsyncClient, auth_headers: dict, test_user: User):
        """Test getting own profile."""
        response = await client.get("/api/v1/users/me", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == test_user.email
        assert data["username"] == test_user.username
        assert data["id"] == test_user.id

    async def test_update_my_profile_success(self, client: AsyncClient, auth_headers: dict):
        """Test successful profile update."""
        update_data = {
            "first_name": "Updated",
            "last_name": "Name"
        }
        response = await client.put("/api/v1/users/me", json=update_data, headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["first_name"] == "Updated"
        assert data["last_name"] == "Name"

    async def test_update_my_profile_username(self, client: AsyncClient, auth_headers: dict):
        """Test updating username."""
        update_data = {
            "username": "newusername"
        }
        response = await client.put("/api/v1/users/me", json=update_data, headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["username"] == "newusername"

    async def test_update_my_profile_duplicate_username(self, client: AsyncClient, auth_headers: dict, test_superuser: User):
        """Test updating to existing username."""
        update_data = {
            "username": test_superuser.username
        }
        response = await client.put("/api/v1/users/me", json=update_data, headers=auth_headers)
        
        assert response.status_code == 400
        assert "taken" in response.json()["detail"].lower()

    async def test_deactivate_my_account(self, client: AsyncClient, auth_headers: dict):
        """Test account deactivation."""
        response = await client.delete("/api/v1/users/me", headers=auth_headers)
        
        assert response.status_code == 200
        assert "deactivated" in response.json()["message"].lower()

    async def test_get_user_by_id_self(self, client: AsyncClient, auth_headers: dict, test_user: User):
        """Test getting own user by ID."""
        response = await client.get(f"/api/v1/users/{test_user.id}", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_user.id

    async def test_get_user_by_id_other_forbidden(self, client: AsyncClient, auth_headers: dict, test_superuser: User):
        """Test getting other user by ID (should be forbidden for regular user)."""
        response = await client.get(f"/api/v1/users/{test_superuser.id}", headers=auth_headers)
        
        assert response.status_code == 403

    async def test_get_user_by_id_admin_allowed(self, client: AsyncClient, admin_headers: dict, test_user: User):
        """Test admin getting any user by ID."""
        response = await client.get(f"/api/v1/users/{test_user.id}", headers=admin_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_user.id

    async def test_get_user_by_id_not_found(self, client: AsyncClient, admin_headers: dict):
        """Test getting non-existent user."""
        response = await client.get("/api/v1/users/99999", headers=admin_headers)
        
        assert response.status_code == 404

    async def test_update_user_by_id_self(self, client: AsyncClient, auth_headers: dict, test_user: User):
        """Test updating own user by ID."""
        update_data = {
            "first_name": "SelfUpdated"
        }
        response = await client.put(f"/api/v1/users/{test_user.id}", json=update_data, headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["first_name"] == "SelfUpdated"

    async def test_update_user_by_id_other_forbidden(self, client: AsyncClient, auth_headers: dict, test_superuser: User):
        """Test updating other user by ID (should be forbidden for regular user)."""
        update_data = {
            "first_name": "Hacked"
        }
        response = await client.put(f"/api/v1/users/{test_superuser.id}", json=update_data, headers=auth_headers)
        
        assert response.status_code == 403

    async def test_update_user_by_id_admin_allowed(self, client: AsyncClient, admin_headers: dict, test_user: User):
        """Test admin updating any user by ID."""
        update_data = {
            "first_name": "AdminUpdated"
        }
        response = await client.put(f"/api/v1/users/{test_user.id}", json=update_data, headers=admin_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["first_name"] == "AdminUpdated"

    # Admin-only endpoint tests
    async def test_list_users_admin(self, client: AsyncClient, admin_headers: dict):
        """Test listing users as admin."""
        response = await client.get("/api/v1/users/", headers=admin_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 2  # At least test_user and test_superuser

    async def test_list_users_forbidden(self, client: AsyncClient, auth_headers: dict):
        """Test listing users as regular user (should be forbidden)."""
        response = await client.get("/api/v1/users/", headers=auth_headers)
        
        assert response.status_code == 403

    async def test_list_users_pagination(self, client: AsyncClient, admin_headers: dict):
        """Test user listing with pagination."""
        response = await client.get("/api/v1/users/?skip=0&limit=1", headers=admin_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) <= 1

    async def test_list_users_invalid_pagination(self, client: AsyncClient, admin_headers: dict):
        """Test user listing with invalid pagination."""
        response = await client.get("/api/v1/users/?skip=-1&limit=0", headers=admin_headers)
        
        assert response.status_code == 400

    async def test_activate_user_admin(self, client: AsyncClient, admin_headers: dict, test_user: User):
        """Test activating user as admin."""
        response = await client.post(f"/api/v1/users/{test_user.id}/activate", headers=admin_headers)
        
        assert response.status_code == 200
        assert "activated" in response.json()["message"].lower()

    async def test_activate_user_forbidden(self, client: AsyncClient, auth_headers: dict, test_user: User):
        """Test activating user as regular user (should be forbidden)."""
        response = await client.post(f"/api/v1/users/{test_user.id}/activate", headers=auth_headers)
        
        assert response.status_code == 403

    async def test_deactivate_user_admin(self, client: AsyncClient, admin_headers: dict, test_user: User):
        """Test deactivating user as admin."""
        response = await client.post(f"/api/v1/users/{test_user.id}/deactivate", headers=admin_headers)
        
        assert response.status_code == 200
        assert "deactivated" in response.json()["message"].lower()

    async def test_deactivate_self_admin_forbidden(self, client: AsyncClient, admin_headers: dict, test_superuser: User):
        """Test admin trying to deactivate themselves (should be forbidden)."""
        response = await client.post(f"/api/v1/users/{test_superuser.id}/deactivate", headers=admin_headers)
        
        assert response.status_code == 400
        assert "own account" in response.json()["detail"].lower()

    async def test_deactivate_user_forbidden(self, client: AsyncClient, auth_headers: dict, test_user: User):
        """Test deactivating user as regular user (should be forbidden)."""
        response = await client.post(f"/api/v1/users/{test_user.id}/deactivate", headers=auth_headers)
        
        assert response.status_code == 403

    async def test_search_users_admin(self, client: AsyncClient, admin_headers: dict, test_user: User):
        """Test searching users as admin."""
        response = await client.get(f"/api/v1/users/search/?q={test_user.username[:3]}", headers=admin_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    async def test_search_users_forbidden(self, client: AsyncClient, auth_headers: dict):
        """Test searching users as regular user (should be forbidden)."""
        response = await client.get("/api/v1/users/search/?q=test", headers=auth_headers)
        
        assert response.status_code == 403

    async def test_search_users_short_query(self, client: AsyncClient, admin_headers: dict):
        """Test searching users with too short query."""
        response = await client.get("/api/v1/users/search/?q=a", headers=admin_headers)
        
        assert response.status_code == 422

    # Unauthorized access tests
    async def test_get_profile_unauthorized(self, client: AsyncClient):
        """Test getting profile without authentication."""
        response = await client.get("/api/v1/users/me")
        
        assert response.status_code == 401

    async def test_update_profile_unauthorized(self, client: AsyncClient):
        """Test updating profile without authentication."""
        update_data = {"first_name": "Hacker"}
        response = await client.put("/api/v1/users/me", json=update_data)
        
        assert response.status_code == 401

    async def test_deactivate_account_unauthorized(self, client: AsyncClient):
        """Test deactivating account without authentication."""
        response = await client.delete("/api/v1/users/me")
        
        assert response.status_code == 401