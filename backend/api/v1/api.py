from fastapi import APIRouter
from backend.api.v1.endpoints import (
    auth,
    stations,
    measurements,
    alerts,
    compliance,
    satellite,
    reports,
    users
)

api_router = APIRouter()

# Authentication endpoints
api_router.include_router(
    auth.router,
    prefix="/auth",
    tags=["authentication"]
)

# Monitoring stations endpoints
api_router.include_router(
    stations.router,
    prefix="/stations",
    tags=["stations"]
)

# Water measurements endpoints
api_router.include_router(
    measurements.router,
    prefix="/measurements",
    tags=["measurements"]
)

# Alert management endpoints
api_router.include_router(
    alerts.router,
    prefix="/alerts",
    tags=["alerts"]
)

# Compliance monitoring endpoints
api_router.include_router(
    compliance.router,
    prefix="/compliance",
    tags=["compliance"]
)

# Satellite data endpoints
api_router.include_router(
    satellite.router,
    prefix="/satellite",
    tags=["satellite"]
)

# Community reports endpoints
api_router.include_router(
    reports.router,
    prefix="/reports",
    tags=["reports"]
)

# User management endpoints
api_router.include_router(
    users.router,
    prefix="/users",
    tags=["users"]
)