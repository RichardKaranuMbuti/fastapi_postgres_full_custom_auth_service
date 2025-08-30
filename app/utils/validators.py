import re
from typing import Any
from pydantic import validator


class ValidationUtils:
    """Utility class for common validation functions"""
    
    @staticmethod
    def validate_password_strength(password: str) -> str:
        """Validate password strength"""
        if len(password) < 8:
            raise ValueError("Password must be at least 8 characters long")
        
        if not re.search(r"[A-Z]", password):
            raise ValueError("Password must contain at least one uppercase letter")
        
        if not re.search(r"[a-z]", password):
            raise ValueError("Password must contain at least one lowercase letter")
        
        if not re.search(r"\d", password):
            raise ValueError("Password must contain at least one digit")
        
        if not re.search(r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>\/?]", password):
            raise ValueError("Password must contain at least one special character")
        
        return password
    
    @staticmethod
    def validate_username(username: str) -> str:
        """Validate username format"""
        if len(username) < 3:
            raise ValueError("Username must be at least 3 characters long")
        
        if len(username) > 30:
            raise ValueError("Username must be less than 30 characters")
        
        if not re.match(r"^[a-zA-Z0-9_]+$", username):
            raise ValueError("Username can only contain letters, numbers, and underscores")
        
        if username.startswith('_') or username.endswith('_'):
            raise ValueError("Username cannot start or end with underscore")
        
        return username.lower()
    
    @staticmethod
    def validate_name(name: str, field_name: str) -> str:
        """Validate first name or last name"""
        if len(name.strip()) < 1:
            raise ValueError(f"{field_name} is required")
        
        if len(name.strip()) > 50:
            raise ValueError(f"{field_name} must be less than 50 characters")
        
        if not re.match(r"^[a-zA-Z\s\-']+$", name.strip()):
            raise ValueError(f"{field_name} can only contain letters, spaces, hyphens, and apostrophes")
        
        return name.strip().title()
    
    @staticmethod
    def validate_email_format(email: str) -> str:
        """Additional email validation beyond Pydantic's EmailStr"""
        # Pydantic's EmailStr already does basic validation
        # Add any additional business rules here
        
        # Check for common disposable email domains (optional)
        disposable_domains = [
            '10minutemail.com', 'tempmail.org', 'guerrillamail.com',
            'mailinator.com', 'throwaway.email'
        ]
        
        domain = email.split('@')[1].lower()
        if domain in disposable_domains:
            raise ValueError("Disposable email addresses are not allowed")
        
        return email.lower()
    
    @staticmethod
    def sanitize_string(value: str, max_length: int = None) -> str:
        """Sanitize string input"""
        if not isinstance(value, str):
            raise ValueError("Value must be a string")
        
        # Strip whitespace
        value = value.strip()
        
        # Check length
        if max_length and len(value) > max_length:
            raise ValueError(f"Value must be less than {max_length} characters")
        
        # Remove any null bytes
        value = value.replace('\x00', '')
        
        return value


# Custom Pydantic validators that can be reused
def password_validator(cls, v):
    """Pydantic validator for password"""
    return ValidationUtils.validate_password_strength(v)


def username_validator(cls, v):
    """Pydantic validator for username"""
    if v is not None:
        return ValidationUtils.validate_username(v)
    return v


def name_validator(field_name: str):
    """Factory for name validators"""
    def validator_func(cls, v):
        if v is not None:
            return ValidationUtils.validate_name(v, field_name)
        return v
    return validator_func


def email_validator(cls, v):
    """Pydantic validator for email"""
    if v is not None:
        return ValidationUtils.validate_email_format(v)
    return v