import pytest
import asyncio
from typing import AsyncGenerator
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.core.database import get_db_session
from app.models.database import Base, User
from app.core.security import SecurityUtils
from app.models.user import UserCreate
from app.services.user_service import user_service

# Test database URL (in-memory SQLite for testing)
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

# Create test engine
test_engine = create_async_engine(
    TEST_DATABASE_URL,
    poolclass=StaticPool,
    connect_args={"check_same_thread": False},
    echo=False,
)

# Create test session factory
TestAsyncSession = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Create a test database session."""
    # Create tables
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Create session
    async with TestAsyncSession() as session:
        yield session
    
    # Drop tables after test
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create a test client with database dependency override."""
    
    async def override_get_db():
        yield db_session
    
    app.dependency_overrides[get_db_session] = override_get_db
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client
    
    app.dependency_overrides.clear()


@pytest.fixture
async def test_user(db_session: AsyncSession) -> User:
    """Create a test user."""
    user_create = UserCreate(
        email="test@example.com",
        username="testuser",
        first_name="Test",
        last_name="User",
        password="TestPassword123!"
    )
    
    hashed_password = SecurityUtils.hash_password(user_create.password)
    user_data = user_create.dict()
    user_data.pop('password')
    user_data['hashed_password'] = hashed_password
    user_data['is_verified'] = True  # Pre-verify for testing
    
    user = User(**user_data)
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    
    return user


@pytest.fixture
async def test_superuser(db_session: AsyncSession) -> User:
    """Create a test superuser."""
    user_create = UserCreate(
        email="admin@example.com",
        username="admin",
        first_name="Admin",
        last_name="User",
        password="AdminPassword123!"
    )
    
    hashed_password = SecurityUtils.hash_password(user_create.password)
    user_data = user_create.dict()
    user_data.pop('password')
    user_data['hashed_password'] = hashed_password
    user_data['is_verified'] = True
    user_data['is_superuser'] = True
    
    user = User(**user_data)
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    
    return user


@pytest.fixture
async def auth_headers(test_user: User) -> dict:
    """Create authentication headers for test user."""
    access_token = SecurityUtils.create_access_token(
        data={"user_id": test_user.id, "email": test_user.email}
    )
    return {"Authorization": f"Bearer {access_token}"}


@pytest.fixture
async def admin_headers(test_superuser: User) -> dict:
    """Create authentication headers for test superuser."""
    access_token = SecurityUtils.create_access_token(
        data={"user_id": test_superuser.id, "email": test_superuser.email}
    )
    return {"Authorization": f"Bearer {access_token}"}


@pytest.fixture
def sample_user_data() -> dict:
    """Sample user data for testing."""
    return {
        "email": "newuser@example.com",
        "username": "newuser",
        "first_name": "New",
        "last_name": "User",
        "password": "NewPassword123!"
    }