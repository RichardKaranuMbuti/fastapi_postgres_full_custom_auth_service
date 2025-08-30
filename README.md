# FastAPI + Supabase Auth Backend

A production-ready authentication backend built with FastAPI and Supabase, featuring clean architecture, dependency injection, and comprehensive auth features.

## Features

- ✅ User registration and login
- ✅ JWT-based authentication (access + refresh tokens)
- ✅ Email verification
- ✅ Password reset
- ✅ Clean architecture with dependency injection
- ✅ Production-ready error handling
- ✅ Email service integration
- ✅ Comprehensive testing structure
- ✅ Type hints throughout
- ✅ Modular and extensible design

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Environment

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

### 3. Configure Supabase

1. Create a new Supabase project
2. Run the SQL schema from `supabase_schema.sql` in your Supabase SQL editor
3. Get your project URL and API keys from Supabase dashboard
4. Update `.env` with your Supabase credentials

### 4. Configure Email (Optional)

For email verification and password reset:
- Set up SMTP credentials in `.env`
- Or disable email features by handling the exceptions

### 5. Run the Application

```bash
# Development
uvicorn app.main:app --reload

# Production
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## API Endpoints

### Authentication

- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login user
- `POST /api/v1/auth/refresh` - Refresh access token
- `POST /api/v1/auth/verify-email` - Verify email
- `POST /api/v1/auth/resend-verification` - Resend verification email
- `POST /api/v1/auth/forgot-password` - Request password reset
- `POST /api/v1/auth/reset-password` - Reset password

### Users

- `GET /api/v1/users/me` - Get current user profile
- `PUT /api/v1/users/me` - Update current user profile
- `GET /api/v1/users/{user_id}` - Get user by ID (protected)

## Using Protected Endpoints

```python
from fastapi import Depends
from app.core.dependencies import get_current_user, get_current_active_user, get_current_verified_user

@router.get("/protected")
async def protected_endpoint(
    current_user: User = Depends(get_current_user)
):
    # This endpoint requires authentication
    return {"user_id": current_user.id}

@router.get("/active-only")
async def active_only_endpoint(
    current_user: User = Depends(get_current_active_user)
):
    # This endpoint requires authentication + active user
    return {"user_id": current_user.id}

@router.get("/verified-only")
async def verified_only_endpoint(
    current_user: User = Depends(get_current_verified_user)
):
    # This endpoint requires authentication + active + verified user
    return {"user_id": current_user.id}
```

## Architecture

### Directory Structure

```
app/
├── config/          # Configuration and settings
├── core/            # Core functionality (security, dependencies, exceptions)
├── models/          # Pydantic models
├── services/        # Business logic layer
├── repositories/    # Data access layer
├── api/            # API endpoints
└── utils/          # Utilities and helpers
```

### Key Design Patterns

1. **Repository Pattern**: Clean separation between business logic and data access
2. **Service Layer**: Business logic encapsulation
3. **Dependency Injection**: Easy testing and modularity
4. **Clean Architecture**: Clear separation of concerns

## Testing

```bash
# Run tests
pytest

# Run with coverage
pytest --cov=app tests/
```

## Production Deployment

### Environment Variables

Make sure to set these in production:

```bash
# Security
SECRET_KEY=your-super-secret-key-here
DEBUG=False

# Database
SUPABASE_URL=your-production-supabase-url
SUPABASE_KEY=your-production-anon-key
SUPABASE_SERVICE_ROLE_KEY=your-production-service-role-key

# Email
SMTP_HOST=your-smtp-host
SMTP_USER=your-smtp-user
SMTP_PASSWORD=your-smtp-password
```

### Docker Deployment

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Security Considerations

1. **Secret Key**: Use a strong, random secret key in production
2. **CORS**: Configure CORS origins appropriately
3. **HTTPS**: Always use HTTPS in production
4. **Rate Limiting**: Consider adding rate limiting middleware
5. **Environment Variables**: Never commit secrets to version control

## Extending the Backend

### Adding New Endpoints

1. Create new endpoint in `app/api/v1/endpoints/`
2. Add to router in `app/api/v1/router.py`
3. Use dependency injection for authentication

### Adding New Services

1. Create service class in `app/services/`
2. Follow the pattern of existing services
3. Inject dependencies as needed

### Custom Authentication Logic

Modify `app/core/dependencies.py` to add custom authentication requirements:

```python
async def require_admin_user(
    current_user: User = Depends(get_current_verified_user)
) -> User:
    if not current_user.is_admin:  # Add is_admin field to user model
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user
```

## API Documentation

When running the application, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Contributing

1. Follow the existing code structure
2. Add tests for new features
3. Update documentation
4. Ensure type hints are used
5. Follow Python best practices

## License

This project is licensed under the MIT License.