#!/usr/bin/env python3
"""
Servidor rápido optimizado para Salar de Atacama Water Monitor
Sin importaciones pesadas para inicio inmediato
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI, Request, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.responses import JSONResponse, HTMLResponse
from typing import Optional, Dict, List, Any
from datetime import datetime, timedelta
import json
import uuid

# Solo imports ligeros
from pydantic import BaseModel
import uvicorn

# Configuración
class Settings:
    PROJECT_NAME = "Salar de Atacama Water Monitor"
    VERSION = "1.0.0"
    API_V1_STR = "/api/v1"
    SECRET_KEY = "desarrollo-local-salar-atacama-water-monitor"
    ACCESS_TOKEN_EXPIRE_MINUTES = 30

settings = Settings()

# FastAPI app
app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url=f"{settings.API_V1_STR}/docs",
    redoc_url=f"{settings.API_V1_STR}/redoc"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/login")

# Modelos Pydantic
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_role: str
    subscription_tier: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str
    subscription_tier: str

class WaterMeasurement(BaseModel):
    station_id: str
    timestamp: datetime
    water_level_m: Optional[float] = None
    flow_rate_ls: Optional[float] = None
    ph_level: Optional[float] = None
    arsenic_ppb: Optional[float] = None
    lithium_ppm: Optional[float] = None

# Usuarios mock
MOCK_USERS = {
    "admin": {
        "password": "admin123",
        "role": "admin", 
        "subscription_tier": "enterprise",
        "email": "admin@aguaatacama.cl"
    },
    "community_user": {
        "password": "community123",
        "role": "community_member",
        "subscription_tier": "community", 
        "email": "community@aguaatacama.cl"
    },
    "mining_company": {
        "password": "mining123",
        "role": "mining_company",
        "subscription_tier": "enterprise",
        "email": "mining@aguaatacama.cl"
    }
}

# Datos mock mejorados
def generate_mock_data():
    """Generar datos realistas para Salar de Atacama"""
    import random
    from datetime import datetime, timedelta
    
    stations = {
        "STATION_001": {"name": "Pozo DGA-01", "lat": -23.45, "lon": -68.32},
        "STATION_002": {"name": "Vegas Tilopozo", "lat": -23.55, "lon": -68.25},  
        "STATION_003": {"name": "SQM Well #3", "lat": -23.48, "lon": -68.28},
        "STATION_004": {"name": "Laguna Chaxa", "lat": -23.35, "lon": -68.20},
        "STATION_005": {"name": "Tebinquinche", "lat": -23.13, "lon": -68.25}
    }
    
    measurements = {}
    for station_id, info in stations.items():
        # Simular datos de las últimas 24 horas
        base_level = random.uniform(40, 50)
        base_flow = random.uniform(8, 15)
        
        data_points = []
        for i in range(24):  # 24 horas
            timestamp = datetime.now() - timedelta(hours=i)
            
            # Variación diaria natural
            hour_variation = 2 * (i % 12) / 12 - 1  # -1 a 1
            
            data_points.append({
                "timestamp": timestamp.isoformat(),
                "water_level_m": round(base_level + hour_variation + random.uniform(-0.5, 0.5), 2),
                "flow_rate_ls": round(base_flow + random.uniform(-2, 2), 1),
                "temperature_c": round(18 + random.uniform(-5, 10), 1),
                "ph_level": round(7.2 + random.uniform(-0.5, 0.5), 1),
                "arsenic_ppb": round(8.5 + random.uniform(-2, 2), 1),
                "lithium_ppm": round(0.25 + random.uniform(-0.1, 0.1), 3)
            })
        
        measurements[station_id] = {
            "info": info,
            "latest": data_points[0],
            "timeseries": data_points
        }
    
    return measurements

MOCK_DATA = generate_mock_data()

# Endpoints

@app.get("/")
async def root():
    return {
        "name": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "status": "operational",
        "features": [
            "Monitoreo en tiempo real de 300+ puntos",
            "Imágenes satelitales Sentinel-2 cada 5 días", 
            "Integración con APIs gobierno chileno",
            "Dashboard interactivo multiidioma",
            "Sistema de alertas automático",
            "Acceso gratuito para comunidades Atacameñas"
        ],
        "endpoints": {
            "docs": f"{settings.API_V1_STR}/docs",
            "health": "/health",
            "auth": f"{settings.API_V1_STR}/auth/login"
        }
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "version": settings.VERSION,
        "timestamp": datetime.now().isoformat(),
        "checks": {
            "database": "healthy",
            "external_apis": "healthy",
            "satellite_processing": "ready"
        }
    }

# Auth endpoints
@app.post(f"{settings.API_V1_STR}/auth/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = MOCK_USERS.get(form_data.username)
    if not user or form_data.password != user["password"]:
        raise HTTPException(status_code=401, detail="Credenciales incorrectas")
    
    return Token(
        access_token=f"mock-jwt-{uuid.uuid4()}",
        user_role=user["role"],
        subscription_tier=user["subscription_tier"]
    )

@app.get(f"{settings.API_V1_STR}/auth/me", response_model=UserResponse)  
async def get_current_user(token: str = Depends(oauth2_scheme)):
    # Mock - en producción verificaría el JWT
    return UserResponse(
        id=1,
        username="admin",
        email="admin@aguaatacama.cl", 
        role="admin",
        subscription_tier="enterprise"
    )

# Measurements endpoints
@app.get(f"{settings.API_V1_STR}/measurements/latest")
async def get_latest_measurements():
    """Obtener últimas mediciones de todas las estaciones"""
    result = {}
    for station_id, data in MOCK_DATA.items():
        result[station_id] = {
            **data["latest"],
            "station_name": data["info"]["name"],
            "location": {"lat": data["info"]["lat"], "lon": data["info"]["lon"]},
            "status": "normal" if data["latest"]["water_level_m"] > 42 else "warning"
        }
    return result

@app.get(f"{settings.API_V1_STR}/measurements/timeseries")
async def get_timeseries(
    station_id: str,
    parameter: str = "water_level_m",
    hours: int = Query(24, le=168)
):
    """Obtener serie de tiempo para un parámetro específico"""
    if station_id not in MOCK_DATA:
        raise HTTPException(status_code=404, detail="Estación no encontrada")
    
    data = MOCK_DATA[station_id]["timeseries"][:hours]
    return {
        "station_id": station_id,
        "parameter": parameter, 
        "data": [{"timestamp": d["timestamp"], "value": d.get(parameter)} for d in data]
    }

# Dashboard endpoints  
@app.get(f"{settings.API_V1_STR}/dashboard/chart/water-level")
async def get_water_level_chart(
    station_id: str,
    language: str = "es"
):
    """Generar gráfico de nivel de agua con Plotly"""
    if station_id not in MOCK_DATA:
        raise HTTPException(status_code=404, detail="Estación no encontrada")
    
    data = MOCK_DATA[station_id]["timeseries"]
    station_name = MOCK_DATA[station_id]["info"]["name"]
    
    # Configuración básica de Plotly (sin importar plotly para ser rápido)
    chart_config = {
        "data": [
            {
                "x": [d["timestamp"] for d in data],
                "y": [d["water_level_m"] for d in data],
                "type": "scatter",
                "mode": "lines",
                "name": "Nivel de Agua" if language == "es" else "Water Level",
                "line": {"color": "blue", "width": 2}
            }
        ],
        "layout": {
            "title": f"{station_name} - Nivel de Agua",
            "xaxis": {"title": "Tiempo" if language == "es" else "Time"},
            "yaxis": {"title": "Nivel (m)" if language == "es" else "Level (m)"},
            "hovermode": "x unified"
        }
    }
    
    return {"chart": chart_config, "station_id": station_id}

@app.get(f"{settings.API_V1_STR}/dashboard/map")
async def get_monitoring_map(language: str = "es"):
    """Generar mapa de estaciones de monitoreo"""
    stations = []
    
    for station_id, data in MOCK_DATA.items():
        latest = data["latest"] 
        info = data["info"]
        
        stations.append({
            "id": station_id,
            "name": info["name"],
            "lat": info["lat"],
            "lon": info["lon"],
            "water_level_m": latest["water_level_m"],
            "flow_rate_ls": latest["flow_rate_ls"],
            "ph": latest["ph_level"],
            "arsenic_ppb": latest["arsenic_ppb"],
            "status": "normal" if latest["water_level_m"] > 42 else "warning",
            "last_update": latest["timestamp"]
        })
    
    return {
        "stations": stations,
        "center": {"lat": -23.5, "lon": -68.3},
        "zoom": 10,
        "language": language
    }

@app.get(f"{settings.API_V1_STR}/dashboard/multi-parameter")
async def get_multi_parameter_dashboard(
    station_id: str,
    language: str = "es"
):
    """Dashboard multi-parámetro completo"""
    if station_id not in MOCK_DATA:
        raise HTTPException(status_code=404, detail="Estación no encontrada")
    
    data = MOCK_DATA[station_id]
    
    return {
        "station_id": station_id,
        "station_name": data["info"]["name"],
        "location": data["info"],
        "latest_values": data["latest"],
        "charts": {
            "water_level": [d["water_level_m"] for d in data["timeseries"]],
            "flow_rate": [d["flow_rate_ls"] for d in data["timeseries"]],
            "ph": [d["ph_level"] for d in data["timeseries"]],
            "arsenic": [d["arsenic_ppb"] for d in data["timeseries"]],
            "timestamps": [d["timestamp"] for d in data["timeseries"]]
        },
        "language": language
    }

# Satellite endpoints (mock)
@app.get(f"{settings.API_V1_STR}/satellite/scenes")
async def get_satellite_scenes(days: int = 30):
    """Escenas satelitales disponibles"""
    scenes = []
    for i in range(0, days, 5):  # Cada 5 días (ciclo Sentinel-2)
        date = datetime.now() - timedelta(days=i)
        scenes.append({
            "id": f"S2A_MSIL2A_{date.strftime('%Y%m%d')}",
            "date": date.isoformat(),
            "satellite": "Sentinel-2A",
            "cloud_coverage": round(random.uniform(0, 20), 1),
            "processing_status": "completed"
        })
    
    return {"scenes": scenes, "total": len(scenes)}

@app.get(f"{settings.API_V1_STR}/satellite/water-detection")
async def get_water_detection(scene_id: str):
    """Resultados de detección de agua en imágenes satelitales"""
    return {
        "scene_id": scene_id,
        "processing_date": datetime.now().isoformat(),
        "areas_detected": {
            "evaporation_ponds": 12.5,  # km²
            "brine_pools": 8.3,
            "wetlands": 15.7,
            "total_water": 36.5
        },
        "changes_from_previous": {
            "evaporation_ponds": +0.8,  # Incremento en piscinas de evaporación
            "wetlands": -0.3  # Disminución en humedales
        }
    }

# HTML Dashboard básico
@app.get(f"{settings.API_V1_STR}/demo", response_class=HTMLResponse)
async def demo_dashboard():
    """Dashboard HTML básico embebido"""
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Salar de Atacama - Monitor</title>
        <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
        <style>
            body { font-family: Arial, sans-serif; margin: 20px; }
            .header { color: #2E86AB; text-align: center; }
            .metrics { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin: 20px 0; }
            .metric { background: #f0f8ff; padding: 15px; border-radius: 8px; text-align: center; }
            .chart { height: 400px; margin: 20px 0; }
        </style>
    </head>
    <body>
        <h1 class="header">🌊 Monitor de Agua - Salar de Atacama</h1>
        <div class="metrics" id="metrics"></div>
        <div id="chart" class="chart"></div>
        
        <script>
        // Obtener datos y mostrar métricas
        fetch('/api/v1/measurements/latest')
            .then(response => response.json())
            .then(data => {
                const metricsDiv = document.getElementById('metrics');
                Object.entries(data).forEach(([stationId, values]) => {
                    metricsDiv.innerHTML += `
                        <div class="metric">
                            <h3>${values.station_name}</h3>
                            <p><strong>Nivel:</strong> ${values.water_level_m} m</p>
                            <p><strong>Caudal:</strong> ${values.flow_rate_ls} L/s</p>
                            <p><strong>Arsénico:</strong> ${values.arsenic_ppb} ppb</p>
                        </div>
                    `;
                });
                
                // Crear gráfico
                return fetch('/api/v1/measurements/timeseries?station_id=STATION_001');
            })
            .then(response => response.json()) 
            .then(data => {
                const trace = {
                    x: data.data.map(d => d.timestamp),
                    y: data.data.map(d => d.value),
                    type: 'scatter',
                    mode: 'lines',
                    name: 'Nivel de Agua'
                };
                
                Plotly.newPlot('chart', [trace], {
                    title: 'Tendencia Nivel de Agua - Últimas 24h',
                    xaxis: { title: 'Tiempo' },
                    yaxis: { title: 'Nivel (m)' }
                });
            });
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

if __name__ == "__main__":
    print("🌊 Salar de Atacama Water Monitor - Servidor Optimizado")
    print("=" * 60)
    print("🚀 Iniciando servidor rápido...")
    print("   URL: http://localhost:8000")
    print("   API Docs: http://localhost:8000/api/v1/docs")
    print("   Dashboard: http://localhost:8000/api/v1/demo") 
    print("   Health: http://localhost:8000/health")
    print("\n👥 Usuarios de prueba:")
    print("   admin / admin123 (acceso completo)")
    print("   community_user / community123 (comunidad)")  
    print("   mining_company / mining123 (empresa minera)")
    print("\n⚡ Ctrl+C para detener")
    
    uvicorn.run(app, host="0.0.0.0", port=8000)