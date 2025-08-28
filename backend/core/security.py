from datetime import datetime, timedelta
from typing import Optional, Union, Dict, Any
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from backend.core.config import settings
import secrets
import hashlib


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/login")


class UserRole:
    """User roles for the platform"""
    ADMIN = "admin"
    MINING_COMPANY = "mining_company"
    GOVERNMENT = "government"
    MUNICIPALITY = "municipality"
    NGO = "ngo"
    RESEARCHER = "researcher"
    COMMUNITY_MEMBER = "community_member"
    ANONYMOUS = "anonymous"


class Permissions:
    """Permission definitions for role-based access control"""
    
    # Data access permissions
    READ_PUBLIC_DATA = "read:public_data"
    READ_SENSITIVE_DATA = "read:sensitive_data"
    READ_COMPLIANCE_DATA = "read:compliance_data"
    
    # Write permissions
    WRITE_MEASUREMENTS = "write:measurements"
    WRITE_STATIONS = "write:stations"
    WRITE_REPORTS = "write:reports"
    
    # Admin permissions
    MANAGE_USERS = "manage:users"
    MANAGE_ALERTS = "manage:alerts"
    MANAGE_SYSTEM = "manage:system"
    
    # Analysis permissions
    RUN_ANALYSIS = "run:analysis"
    EXPORT_DATA = "export:data"
    ACCESS_API = "access:api"


# Role-permission mapping
ROLE_PERMISSIONS = {
    UserRole.ADMIN: [
        Permissions.READ_PUBLIC_DATA,
        Permissions.READ_SENSITIVE_DATA,
        Permissions.READ_COMPLIANCE_DATA,
        Permissions.WRITE_MEASUREMENTS,
        Permissions.WRITE_STATIONS,
        Permissions.WRITE_REPORTS,
        Permissions.MANAGE_USERS,
        Permissions.MANAGE_ALERTS,
        Permissions.MANAGE_SYSTEM,
        Permissions.RUN_ANALYSIS,
        Permissions.EXPORT_DATA,
        Permissions.ACCESS_API,
    ],
    UserRole.MINING_COMPANY: [
        Permissions.READ_PUBLIC_DATA,
        Permissions.READ_COMPLIANCE_DATA,
        Permissions.WRITE_MEASUREMENTS,
        Permissions.WRITE_REPORTS,
        Permissions.RUN_ANALYSIS,
        Permissions.EXPORT_DATA,
        Permissions.ACCESS_API,
    ],
    UserRole.GOVERNMENT: [
        Permissions.READ_PUBLIC_DATA,
        Permissions.READ_SENSITIVE_DATA,
        Permissions.READ_COMPLIANCE_DATA,
        Permissions.WRITE_STATIONS,
        Permissions.MANAGE_ALERTS,
        Permissions.RUN_ANALYSIS,
        Permissions.EXPORT_DATA,
        Permissions.ACCESS_API,
    ],
    UserRole.MUNICIPALITY: [
        Permissions.READ_PUBLIC_DATA,
        Permissions.WRITE_REPORTS,
        Permissions.RUN_ANALYSIS,
        Permissions.EXPORT_DATA,
        Permissions.ACCESS_API,
    ],
    UserRole.NGO: [
        Permissions.READ_PUBLIC_DATA,
        Permissions.WRITE_REPORTS,
        Permissions.RUN_ANALYSIS,
        Permissions.EXPORT_DATA,
        Permissions.ACCESS_API,
    ],
    UserRole.RESEARCHER: [
        Permissions.READ_PUBLIC_DATA,
        Permissions.RUN_ANALYSIS,
        Permissions.EXPORT_DATA,
        Permissions.ACCESS_API,
    ],
    UserRole.COMMUNITY_MEMBER: [
        Permissions.READ_PUBLIC_DATA,
        Permissions.WRITE_REPORTS,
        Permissions.EXPORT_DATA,
    ],
    UserRole.ANONYMOUS: [
        Permissions.READ_PUBLIC_DATA,
    ],
}


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash a password"""
    return pwd_context.hash(password)


def create_access_token(
    subject: Union[str, Any],
    expires_delta: Optional[timedelta] = None,
    additional_claims: Optional[Dict[str, Any]] = None
) -> str:
    """Create JWT access token"""
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "type": "access"
    }
    
    if additional_claims:
        to_encode.update(additional_claims)
    
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def create_refresh_token(
    subject: Union[str, Any],
    expires_delta: Optional[timedelta] = None
) -> str:
    """Create JWT refresh token"""
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    
    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "type": "refresh"
    }
    
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> Dict[str, Any]:
    """Decode and validate JWT token"""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


def generate_api_key() -> str:
    """Generate a secure API key"""
    return secrets.token_urlsafe(32)


def hash_api_key(api_key: str) -> str:
    """Hash an API key for storage"""
    return hashlib.sha256(api_key.encode()).hexdigest()


def verify_api_key(api_key: str, hashed_key: str) -> bool:
    """Verify an API key against its hash"""
    return hash_api_key(api_key) == hashed_key


class PermissionChecker:
    """Dependency for checking user permissions"""
    
    def __init__(self, required_permissions: list[str]):
        self.required_permissions = required_permissions
    
    def __call__(self, user_role: str) -> bool:
        """Check if user role has required permissions"""
        user_permissions = ROLE_PERMISSIONS.get(user_role, [])
        return all(perm in user_permissions for perm in self.required_permissions)


def has_permission(user_role: str, permission: str) -> bool:
    """Check if a user role has a specific permission"""
    return permission in ROLE_PERMISSIONS.get(user_role, [])


def get_user_permissions(user_role: str) -> list[str]:
    """Get all permissions for a user role"""
    return ROLE_PERMISSIONS.get(user_role, [])