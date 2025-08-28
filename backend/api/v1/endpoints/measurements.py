from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field
from backend.core.database import get_async_session
from backend.core.security import oauth2_scheme, decode_token, has_permission, Permissions
import redis.asyncio as redis
import json

router = APIRouter()


class WaterMeasurement(BaseModel):
    station_id: str
    timestamp: datetime
    water_level_m: Optional[float] = Field(None, ge=0, le=1000)
    flow_rate_ls: Optional[float] = Field(None, ge=0)
    temperature_c: Optional[float] = Field(None, ge=-10, le=50)
    conductivity_us: Optional[float] = Field(None, ge=0)
    ph_level: Optional[float] = Field(None, ge=0, le=14)
    dissolved_oxygen_mgl: Optional[float] = Field(None, ge=0)
    turbidity_ntu: Optional[float] = Field(None, ge=0)
    arsenic_ppb: Optional[float] = Field(None, ge=0)
    lithium_ppm: Optional[float] = Field(None, ge=0)
    boron_ppm: Optional[float] = Field(None, ge=0)
    chloride_mgl: Optional[float] = Field(None, ge=0)
    sulfate_mgl: Optional[float] = Field(None, ge=0)
    source_type: str = Field("sensor", pattern="^(sensor|satellite|manual|api|model)$")
    quality_flag: int = Field(1, ge=0, le=5)
    metadata: Optional[Dict[str, Any]] = None


class MeasurementResponse(WaterMeasurement):
    id: int
    measurement_uuid: str
    location: Dict[str, float]  # {"lat": -23.5, "lon": -68.3}
    created_at: datetime


class MeasurementStatistics(BaseModel):
    station_id: str
    period: str
    start_date: datetime
    end_date: datetime
    measurements_count: int
    water_level: Dict[str, float]  # min, max, avg, std
    flow_rate: Dict[str, float]
    quality_metrics: Dict[str, float]
    compliance_status: str


@router.get("/latest", response_model=Dict[str, MeasurementResponse])
async def get_latest_measurements(
    request: Request,
    station_ids: Optional[List[str]] = Query(None),
    include_private: bool = False,
    token: Optional[str] = Depends(oauth2_scheme)
):
    """Get latest measurements from all or specified stations"""
    
    # Check permissions for private data
    if include_private and token:
        try:
            payload = decode_token(token)
            role = payload.get("role", "anonymous")
            if not has_permission(role, Permissions.READ_SENSITIVE_DATA):
                include_private = False
        except:
            include_private = False
    
    # Try to get from Redis cache first
    if hasattr(request.app.state, "redis"):
        redis_client: redis.Redis = request.app.state.redis
        cached_data = {}
        
        # If specific stations requested
        if station_ids:
            for station_id in station_ids:
                cache_key = f"latest:{station_id}"
                cached = await redis_client.get(cache_key)
                if cached:
                    cached_data[station_id] = json.loads(cached)
        else:
            # Get all latest measurements
            # TODO: Implement pattern matching for all stations
            pass
        
        if cached_data:
            return cached_data
    
    # TODO: Query from database if not in cache
    # Mock data for demonstration
    mock_data = {
        "STATION_001": MeasurementResponse(
            id=1,
            measurement_uuid="123e4567-e89b-12d3-a456-426614174000",
            station_id="STATION_001",
            timestamp=datetime.utcnow(),
            location={"lat": -23.5, "lon": -68.3},
            water_level_m=45.2,
            flow_rate_ls=12.5,
            temperature_c=18.5,
            ph_level=7.2,
            arsenic_ppb=8.5,
            lithium_ppm=0.25,
            source_type="sensor",
            quality_flag=1,
            created_at=datetime.utcnow()
        )
    }
    
    return mock_data


@router.post("/", response_model=MeasurementResponse)
async def create_measurement(
    measurement: WaterMeasurement,
    request: Request,
    db: AsyncSession = Depends(get_async_session),
    token: str = Depends(oauth2_scheme)
):
    """Create a new water measurement"""
    
    # Check permissions
    payload = decode_token(token)
    role = payload.get("role", "anonymous")
    
    if not has_permission(role, Permissions.WRITE_MEASUREMENTS):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to create measurements"
        )
    
    # TODO: Insert into database
    # TODO: Check alert thresholds
    # TODO: Update cache
    
    # Mock response
    response = MeasurementResponse(
        id=1,
        measurement_uuid="123e4567-e89b-12d3-a456-426614174000",
        **measurement.dict(),
        location={"lat": -23.5, "lon": -68.3},
        created_at=datetime.utcnow()
    )
    
    # Cache latest measurement
    if hasattr(request.app.state, "redis"):
        redis_client: redis.Redis = request.app.state.redis
        cache_key = f"latest:{measurement.station_id}"
        await redis_client.setex(
            cache_key,
            300,  # 5 minutes TTL
            json.dumps(response.dict(), default=str)
        )
    
    return response


@router.get("/statistics", response_model=MeasurementStatistics)
async def get_measurement_statistics(
    station_id: str,
    period: str = Query("day", pattern="^(hour|day|week|month|year)$"),
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: AsyncSession = Depends(get_async_session)
):
    """Get statistical summary of measurements for a station"""
    
    # Default date range based on period
    if not end_date:
        end_date = datetime.utcnow()
    
    if not start_date:
        if period == "hour":
            start_date = end_date - timedelta(hours=24)
        elif period == "day":
            start_date = end_date - timedelta(days=7)
        elif period == "week":
            start_date = end_date - timedelta(weeks=4)
        elif period == "month":
            start_date = end_date - timedelta(days=365)
        else:  # year
            start_date = end_date - timedelta(days=365*5)
    
    # TODO: Query from TimescaleDB continuous aggregates
    
    # Mock statistics
    return MeasurementStatistics(
        station_id=station_id,
        period=period,
        start_date=start_date,
        end_date=end_date,
        measurements_count=1440,
        water_level={
            "min": 42.1,
            "max": 48.5,
            "avg": 45.3,
            "std": 1.2
        },
        flow_rate={
            "min": 10.2,
            "max": 15.8,
            "avg": 12.5,
            "std": 0.8
        },
        quality_metrics={
            "ph_avg": 7.2,
            "arsenic_max": 9.8,
            "arsenic_avg": 8.5,
            "lithium_avg": 0.25
        },
        compliance_status="compliant"
    )


@router.get("/timeseries")
async def get_timeseries_data(
    station_id: str,
    parameter: str,
    start_date: datetime,
    end_date: datetime,
    resolution: str = Query("raw", pattern="^(raw|hour|day|week|month)$"),
    db: AsyncSession = Depends(get_async_session)
):
    """Get time series data for a specific parameter"""
    
    # Validate parameter name
    valid_parameters = [
        "water_level_m", "flow_rate_ls", "temperature_c", "ph_level",
        "arsenic_ppb", "lithium_ppm", "conductivity_us"
    ]
    
    if parameter not in valid_parameters:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid parameter. Must be one of: {valid_parameters}"
        )
    
    # TODO: Query from database based on resolution
    # Use continuous aggregates for better performance
    
    # Mock time series data
    import numpy as np
    
    # Generate sample data points
    hours = int((end_date - start_date).total_seconds() / 3600)
    timestamps = [start_date + timedelta(hours=i) for i in range(min(hours, 168))]
    
    # Generate realistic water level data with daily pattern
    base_value = 45.0
    daily_variation = 2.0
    noise = 0.5
    
    values = []
    for ts in timestamps:
        hour_of_day = ts.hour
        daily_factor = np.sin(2 * np.pi * hour_of_day / 24) * daily_variation
        random_noise = np.random.normal(0, noise)
        value = base_value + daily_factor + random_noise
        values.append(value)
    
    return {
        "station_id": station_id,
        "parameter": parameter,
        "resolution": resolution,
        "data": [
            {"timestamp": ts.isoformat(), "value": val}
            for ts, val in zip(timestamps, values)
        ]
    }


@router.get("/export")
async def export_measurements(
    station_ids: List[str] = Query(...),
    start_date: datetime = Query(...),
    end_date: datetime = Query(...),
    format: str = Query("csv", pattern="^(csv|json|excel)$"),
    parameters: Optional[List[str]] = Query(None),
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_async_session)
):
    """Export measurements data in various formats"""
    
    # Check permissions
    payload = decode_token(token)
    role = payload.get("role", "anonymous")
    
    if not has_permission(role, Permissions.EXPORT_DATA):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to export data"
        )
    
    # Check rate limits based on subscription tier
    subscription_tier = payload.get("subscription_tier", "community")
    
    # TODO: Implement actual data export
    # Query data from database
    # Format based on requested format
    # Return file or download link
    
    return {
        "message": "Export initiated",
        "format": format,
        "stations": station_ids,
        "date_range": f"{start_date.date()} to {end_date.date()}",
        "download_url": f"/api/v1/downloads/export_{datetime.utcnow().timestamp()}.{format}"
    }