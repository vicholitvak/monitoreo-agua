from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, EmailStr
from backend.core.database import get_async_session
from backend.core.security import (
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    get_password_hash,
    oauth2_scheme,
    UserRole
)
from backend.core.config import settings
import redis.asyncio as redis

router = APIRouter()


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user_role: str
    subscription_tier: str


class TokenRefresh(BaseModel):
    refresh_token: str


class UserLogin(BaseModel):
    username: str
    password: str
    language: Optional[str] = "es"


class UserRegister(BaseModel):
    username: str
    email: EmailStr
    password: str
    full_name: str
    organization: Optional[str] = None
    role: str = UserRole.COMMUNITY_MEMBER
    language: str = "es"
    phone: Optional[str] = None


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    full_name: str
    organization: Optional[str]
    role: str
    subscription_tier: str
    is_active: bool
    language: str


@router.post("/login", response_model=Token)
async def login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_async_session)
):
    """Login endpoint for authentication"""
    
    # TODO: Implement actual user lookup in database
    # For now, using a mock user for demonstration
    mock_users = {
        "admin": {
            "password_hash": get_password_hash("admin123"),
            "role": UserRole.ADMIN,
            "subscription_tier": "enterprise",
            "id": 1
        },
        "community_user": {
            "password_hash": get_password_hash("community123"),
            "role": UserRole.COMMUNITY_MEMBER,
            "subscription_tier": "community",
            "id": 2
        },
        "mining_company": {
            "password_hash": get_password_hash("mining123"),
            "role": UserRole.MINING_COMPANY,
            "subscription_tier": "enterprise",
            "id": 3
        }
    }
    
    user = mock_users.get(form_data.username)
    
    if not user or not verify_password(form_data.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create tokens
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        subject=user["id"],
        expires_delta=access_token_expires,
        additional_claims={
            "username": form_data.username,
            "role": user["role"],
            "subscription_tier": user["subscription_tier"]
        }
    )
    
    refresh_token = create_refresh_token(subject=user["id"])
    
    # Store refresh token in Redis (optional)
    if hasattr(request.app.state, "redis"):
        redis_client: redis.Redis = request.app.state.redis
        await redis_client.setex(
            f"refresh_token:{user['id']}",
            settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
            refresh_token
        )
    
    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user_role=user["role"],
        subscription_tier=user["subscription_tier"]
    )


@router.post("/register", response_model=UserResponse)
async def register(
    user_data: UserRegister,
    db: AsyncSession = Depends(get_async_session)
):
    """Register a new user"""
    
    # TODO: Implement actual user creation in database
    # Check if user exists
    # Create user
    # Send verification email
    
    # Mock response for demonstration
    return UserResponse(
        id=1,
        username=user_data.username,
        email=user_data.email,
        full_name=user_data.full_name,
        organization=user_data.organization,
        role=user_data.role,
        subscription_tier="community",
        is_active=True,
        language=user_data.language
    )


@router.post("/refresh", response_model=Token)
async def refresh_token(
    request: Request,
    token_data: TokenRefresh
):
    """Refresh access token using refresh token"""
    
    try:
        payload = decode_token(token_data.refresh_token)
        
        if payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token type"
            )
        
        user_id = payload.get("sub")
        
        # Verify refresh token in Redis (optional)
        if hasattr(request.app.state, "redis"):
            redis_client: redis.Redis = request.app.state.redis
            stored_token = await redis_client.get(f"refresh_token:{user_id}")
            
            if stored_token != token_data.refresh_token:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid refresh token"
                )
        
        # TODO: Get actual user data from database
        # For now, using mock data
        user_role = UserRole.COMMUNITY_MEMBER
        subscription_tier = "community"
        
        # Create new access token
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            subject=user_id,
            expires_delta=access_token_expires,
            additional_claims={
                "role": user_role,
                "subscription_tier": subscription_tier
            }
        )
        
        return Token(
            access_token=access_token,
            refresh_token=token_data.refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user_role=user_role,
            subscription_tier=subscription_tier
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )


@router.post("/logout")
async def logout(
    request: Request,
    token: str = Depends(oauth2_scheme)
):
    """Logout endpoint to invalidate tokens"""
    
    try:
        payload = decode_token(token)
        user_id = payload.get("sub")
        
        # Remove refresh token from Redis
        if hasattr(request.app.state, "redis"):
            redis_client: redis.Redis = request.app.state.redis
            await redis_client.delete(f"refresh_token:{user_id}")
            
            # Add access token to blacklist (optional)
            ttl = payload.get("exp", 0) - int(datetime.utcnow().timestamp())
            if ttl > 0:
                await redis_client.setex(
                    f"blacklist:{token}",
                    ttl,
                    "1"
                )
        
        return {"message": "Successfully logged out"}
        
    except Exception as e:
        return {"message": "Logout completed"}


@router.get("/me", response_model=UserResponse)
async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_async_session)
):
    """Get current user information"""
    
    try:
        payload = decode_token(token)
        user_id = payload.get("sub")
        username = payload.get("username", "unknown")
        role = payload.get("role", UserRole.ANONYMOUS)
        subscription_tier = payload.get("subscription_tier", "community")
        
        # TODO: Get actual user from database
        # For now, returning mock data
        return UserResponse(
            id=int(user_id),
            username=username,
            email=f"{username}@example.com",
            full_name=f"User {username}",
            organization=None,
            role=role,
            subscription_tier=subscription_tier,
            is_active=True,
            language="es"
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )