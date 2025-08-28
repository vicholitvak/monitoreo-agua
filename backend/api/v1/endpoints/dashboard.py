"""
Interactive dashboard API endpoints for water monitoring visualization
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import folium
from folium.plugins import HeatMapWithTime, MarkerCluster, MeasureControl
import pandas as pd
import numpy as np
import json
from backend.core.security import oauth2_scheme, decode_token
from backend.core.database import get_async_session
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter()


class DashboardService:
    """Service for generating interactive visualizations"""
    
    # Salar de Atacama coordinates
    SALAR_CENTER = {"lat": -23.5, "lon": -68.3}
    
    # Color schemes for different metrics
    WATER_LEVEL_COLORS = {
        "critical": "#FF0000",
        "warning": "#FFA500",
        "normal": "#00FF00",
        "excellent": "#0000FF"
    }
    
    # Translations
    LABELS = {
        "es": {
            "water_level": "Nivel de Agua",
            "flow_rate": "Caudal",
            "time": "Tiempo",
            "alert": "Alerta",
            "normal": "Normal",
            "warning": "Advertencia",
            "critical": "Crítico",
            "temperature": "Temperatura",
            "ph": "pH",
            "conductivity": "Conductividad",
            "arsenic": "Arsénico",
            "lithium": "Litio",
            "evaporation_ponds": "Pozas de Evaporación",
            "wetlands": "Vegas/Humedales",
            "brine_pools": "Piscinas de Salmuera",
            "monitoring_station": "Estación de Monitoreo",
            "last_update": "Última Actualización",
            "trend": "Tendencia",
            "compliance": "Cumplimiento",
            "extraction_rate": "Tasa de Extracción"
        },
        "en": {
            "water_level": "Water Level",
            "flow_rate": "Flow Rate",
            "time": "Time",
            "alert": "Alert",
            "normal": "Normal",
            "warning": "Warning",
            "critical": "Critical",
            "temperature": "Temperature",
            "ph": "pH",
            "conductivity": "Conductivity",
            "arsenic": "Arsenic",
            "lithium": "Lithium",
            "evaporation_ponds": "Evaporation Ponds",
            "wetlands": "Wetlands",
            "brine_pools": "Brine Pools",
            "monitoring_station": "Monitoring Station",
            "last_update": "Last Update",
            "trend": "Trend",
            "compliance": "Compliance",
            "extraction_rate": "Extraction Rate"
        },
        "kun": {  # Kunza (indigenous language) - simplified
            "water_level": "Puri Nivel",
            "flow_rate": "Puri Flujo",
            "time": "Tiempo",
            "alert": "Aviso",
            "normal": "Bien",
            "warning": "Cuidado",
            "critical": "Peligro"
        }
    }
    
    @staticmethod
    def create_water_level_chart(
        data: pd.DataFrame,
        station_name: str,
        language: str = "es",
        include_thresholds: bool = True
    ) -> str:
        """Create interactive water level chart with Plotly"""
        
        labels = DashboardService.LABELS.get(language, DashboardService.LABELS["es"])
        
        fig = go.Figure()
        
        # Add water level line
        fig.add_trace(go.Scatter(
            x=data['timestamp'],
            y=data['water_level_m'],
            mode='lines',
            name=labels['water_level'],
            line=dict(color='blue', width=2),
            hovertemplate=f"{labels['water_level']}: %{{y:.2f}} m<br>%{{x}}<extra></extra>"
        ))
        
        # Add threshold lines if requested
        if include_thresholds and 'threshold_min' in data.columns:
            fig.add_hline(
                y=data['threshold_min'].iloc[0],
                line_dash="dash",
                line_color="orange",
                annotation_text=labels['warning'],
                annotation_position="right"
            )
            
            fig.add_hline(
                y=data['threshold_critical'].iloc[0],
                line_dash="dash",
                line_color="red",
                annotation_text=labels['critical'],
                annotation_position="right"
            )
        
        # Add flow rate on secondary y-axis
        if 'flow_rate_ls' in data.columns:
            fig.add_trace(go.Scatter(
                x=data['timestamp'],
                y=data['flow_rate_ls'],
                mode='lines',
                name=labels['flow_rate'],
                line=dict(color='lightblue', width=1),
                yaxis='y2',
                hovertemplate=f"{labels['flow_rate']}: %{{y:.1f}} L/s<br>%{{x}}<extra></extra>"
            ))
        
        # Update layout
        fig.update_layout(
            title=f"{station_name} - {labels['water_level']}",
            xaxis_title=labels['time'],
            yaxis=dict(
                title=f"{labels['water_level']} (m)",
                side='left'
            ),
            yaxis2=dict(
                title=f"{labels['flow_rate']} (L/s)",
                overlaying='y',
                side='right'
            ),
            hovermode='x unified',
            template='plotly_white',
            height=400,
            showlegend=True,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            )
        )
        
        return fig.to_json()
    
    @staticmethod
    def create_multi_parameter_dashboard(
        data: pd.DataFrame,
        station_name: str,
        language: str = "es"
    ) -> str:
        """Create comprehensive multi-parameter dashboard"""
        
        labels = DashboardService.LABELS.get(language, DashboardService.LABELS["es"])
        
        # Create subplots
        fig = make_subplots(
            rows=3, cols=2,
            subplot_titles=(
                labels['water_level'],
                labels['flow_rate'],
                f"{labels['ph']} & {labels['temperature']}",
                labels['conductivity'],
                f"{labels['arsenic']} (ppb)",
                f"{labels['lithium']} (ppm)"
            ),
            specs=[
                [{'type': 'scatter'}, {'type': 'scatter'}],
                [{'type': 'scatter'}, {'type': 'scatter'}],
                [{'type': 'bar'}, {'type': 'bar'}]
            ],
            vertical_spacing=0.12,
            horizontal_spacing=0.15
        )
        
        # Water level
        fig.add_trace(
            go.Scatter(
                x=data['timestamp'],
                y=data['water_level_m'],
                name=labels['water_level'],
                line=dict(color='blue', width=2)
            ),
            row=1, col=1
        )
        
        # Flow rate
        fig.add_trace(
            go.Scatter(
                x=data['timestamp'],
                y=data['flow_rate_ls'],
                name=labels['flow_rate'],
                fill='tozeroy',
                line=dict(color='lightblue')
            ),
            row=1, col=2
        )
        
        # pH and Temperature (dual axis)
        fig.add_trace(
            go.Scatter(
                x=data['timestamp'],
                y=data['ph_level'],
                name=labels['ph'],
                line=dict(color='green')
            ),
            row=2, col=1
        )
        
        # Conductivity
        fig.add_trace(
            go.Scatter(
                x=data['timestamp'],
                y=data['conductivity_us'],
                name=labels['conductivity'],
                line=dict(color='purple')
            ),
            row=2, col=2
        )
        
        # Arsenic levels (bar chart for latest values)
        latest_arsenic = data.groupby(data['timestamp'].dt.date)['arsenic_ppb'].mean().tail(7)
        fig.add_trace(
            go.Bar(
                x=latest_arsenic.index,
                y=latest_arsenic.values,
                name=labels['arsenic'],
                marker_color='orange'
            ),
            row=3, col=1
        )
        
        # Add WHO limit line for arsenic
        fig.add_hline(
            y=10,  # WHO limit
            line_dash="dash",
            line_color="red",
            row=3, col=1
        )
        
        # Lithium concentration
        latest_lithium = data.groupby(data['timestamp'].dt.date)['lithium_ppm'].mean().tail(7)
        fig.add_trace(
            go.Bar(
                x=latest_lithium.index,
                y=latest_lithium.values,
                name=labels['lithium'],
                marker_color='cyan'
            ),
            row=3, col=2
        )
        
        # Update layout
        fig.update_layout(
            title_text=f"{station_name} - Dashboard",
            showlegend=False,
            height=800,
            template='plotly_white',
            hovermode='x unified'
        )
        
        # Update axes
        fig.update_xaxes(title_text=labels['time'], row=3, col=1)
        fig.update_xaxes(title_text=labels['time'], row=3, col=2)
        fig.update_yaxes(title_text="m", row=1, col=1)
        fig.update_yaxes(title_text="L/s", row=1, col=2)
        fig.update_yaxes(title_text="pH", row=2, col=1)
        fig.update_yaxes(title_text="µS/cm", row=2, col=2)
        fig.update_yaxes(title_text="ppb", row=3, col=1)
        fig.update_yaxes(title_text="ppm", row=3, col=2)
        
        return fig.to_json()
    
    @staticmethod
    def create_monitoring_map(
        stations: List[Dict],
        language: str = "es",
        include_satellite: bool = True
    ) -> str:
        """Create interactive monitoring map with Folium"""
        
        labels = DashboardService.LABELS.get(language, DashboardService.LABELS["es"])
        
        # Create map centered on Salar de Atacama
        m = folium.Map(
            location=[DashboardService.SALAR_CENTER['lat'], DashboardService.SALAR_CENTER['lon']],
            zoom_start=10,
            tiles='OpenStreetMap',
            control_scale=True
        )
        
        # Add satellite layer if requested
        if include_satellite:
            folium.TileLayer(
                tiles='https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
                attr='Esri',
                name='Satellite',
                overlay=False,
                control=True
            ).add_to(m)
        
        # Add terrain layer
        folium.TileLayer(
            tiles='https://stamen-tiles-{s}.a.ssl.fastly.net/terrain/{z}/{x}/{y}.png',
            attr='Map tiles by Stamen Design',
            name='Terrain',
            overlay=False,
            control=True
        ).add_to(m)
        
        # Create marker clusters for better performance
        marker_cluster = MarkerCluster(name=labels['monitoring_station']).add_to(m)
        
        # Add monitoring stations
        for station in stations:
            # Determine marker color based on status
            if station.get('water_level_m', 0) < station.get('threshold_critical', 0):
                color = 'red'
                icon = 'exclamation-triangle'
            elif station.get('water_level_m', 0) < station.get('threshold_min', 0):
                color = 'orange'
                icon = 'exclamation'
            else:
                color = 'green'
                icon = 'tint'
            
            # Create popup content
            popup_html = f"""
            <div style='width: 250px'>
                <h4>{station.get('name', 'Unknown')}</h4>
                <table style='width: 100%'>
                    <tr>
                        <td><b>{labels['water_level']}:</b></td>
                        <td>{station.get('water_level_m', 'N/A'):.2f} m</td>
                    </tr>
                    <tr>
                        <td><b>{labels['flow_rate']}:</b></td>
                        <td>{station.get('flow_rate_ls', 'N/A'):.1f} L/s</td>
                    </tr>
                    <tr>
                        <td><b>{labels['ph']}:</b></td>
                        <td>{station.get('ph', 'N/A'):.1f}</td>
                    </tr>
                    <tr>
                        <td><b>{labels['arsenic']}:</b></td>
                        <td>{station.get('arsenic_ppb', 'N/A'):.1f} ppb</td>
                    </tr>
                    <tr>
                        <td><b>{labels['compliance']}:</b></td>
                        <td>{station.get('compliance_status', 'Unknown')}</td>
                    </tr>
                </table>
                <small>{labels['last_update']}: {station.get('timestamp', 'Unknown')}</small>
            </div>
            """
            
            # Add marker
            folium.Marker(
                location=[station['lat'], station['lon']],
                popup=folium.Popup(popup_html, max_width=300),
                icon=folium.Icon(color=color, icon=icon, prefix='fa'),
                tooltip=f"{station.get('name', 'Station')}: {station.get('water_level_m', 0):.1f}m"
            ).add_to(marker_cluster)
        
        # Add evaporation ponds (mining operations)
        evaporation_ponds_coords = [
            [[-23.45, -68.35], [-23.45, -68.30], [-23.50, -68.30], [-23.50, -68.35]],
            [[-23.52, -68.28], [-23.52, -68.25], [-23.55, -68.25], [-23.55, -68.28]]
        ]
        
        for pond_coords in evaporation_ponds_coords:
            folium.Polygon(
                locations=pond_coords,
                color='purple',
                fill=True,
                fillColor='purple',
                fillOpacity=0.3,
                popup=labels['evaporation_ponds'],
                tooltip=labels['evaporation_ponds']
            ).add_to(m)
        
        # Add protected wetlands (Vegas)
        wetland_locations = [
            {"name": "Vegas de Tilopozo", "lat": -23.55, "lon": -68.25, "radius": 2000},
            {"name": "Laguna Tebinquinche", "lat": -23.13, "lon": -68.25, "radius": 1500},
            {"name": "Laguna Chaxa", "lat": -23.35, "lon": -68.20, "radius": 1800}
        ]
        
        for wetland in wetland_locations:
            folium.Circle(
                location=[wetland['lat'], wetland['lon']],
                radius=wetland['radius'],
                popup=f"{wetland['name']} ({labels['wetlands']})",
                color='green',
                fill=True,
                fillOpacity=0.2,
                tooltip=wetland['name']
            ).add_to(m)
        
        # Add measurement control
        MeasureControl().add_to(m)
        
        # Add layer control
        folium.LayerControl().add_to(m)
        
        # Add fullscreen button
        from folium.plugins import Fullscreen
        Fullscreen().add_to(m)
        
        return m._repr_html_()


@router.get("/chart/water-level")
async def get_water_level_chart(
    station_id: str,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    language: str = Query("es", pattern="^(es|en|kun)$"),
    db: AsyncSession = Depends(get_async_session)
):
    """Generate water level chart for a station"""
    
    # Default to last 7 days
    if not end_date:
        end_date = datetime.utcnow()
    if not start_date:
        start_date = end_date - timedelta(days=7)
    
    # TODO: Query actual data from database
    # Mock data for demonstration
    dates = pd.date_range(start_date, end_date, freq='H')
    mock_data = pd.DataFrame({
        'timestamp': dates,
        'water_level_m': 45 + np.sin(np.arange(len(dates)) * 0.1) * 2 + np.random.normal(0, 0.5, len(dates)),
        'flow_rate_ls': 12 + np.cos(np.arange(len(dates)) * 0.08) * 3 + np.random.normal(0, 0.3, len(dates)),
        'threshold_min': 43,
        'threshold_critical': 41
    })
    
    chart_json = DashboardService.create_water_level_chart(
        mock_data,
        f"Station {station_id}",
        language,
        include_thresholds=True
    )
    
    return {"chart": json.loads(chart_json)}


@router.get("/dashboard/multi-parameter")
async def get_multi_parameter_dashboard(
    station_id: str,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    language: str = Query("es"),
    db: AsyncSession = Depends(get_async_session)
):
    """Generate comprehensive multi-parameter dashboard"""
    
    # Default to last 30 days
    if not end_date:
        end_date = datetime.utcnow()
    if not start_date:
        start_date = end_date - timedelta(days=30)
    
    # TODO: Query actual data from database
    # Mock data for demonstration
    dates = pd.date_range(start_date, end_date, freq='H')
    mock_data = pd.DataFrame({
        'timestamp': dates,
        'water_level_m': 45 + np.sin(np.arange(len(dates)) * 0.1) * 2 + np.random.normal(0, 0.5, len(dates)),
        'flow_rate_ls': 12 + np.cos(np.arange(len(dates)) * 0.08) * 3 + np.random.normal(0, 0.3, len(dates)),
        'ph_level': 7.2 + np.random.normal(0, 0.2, len(dates)),
        'temperature_c': 18 + np.sin(np.arange(len(dates)) * 0.05) * 5 + np.random.normal(0, 1, len(dates)),
        'conductivity_us': 2500 + np.random.normal(0, 200, len(dates)),
        'arsenic_ppb': 8.5 + np.random.normal(0, 1.5, len(dates)),
        'lithium_ppm': 0.25 + np.random.normal(0, 0.05, len(dates))
    })
    
    dashboard_json = DashboardService.create_multi_parameter_dashboard(
        mock_data,
        f"Station {station_id}",
        language
    )
    
    return {"dashboard": json.loads(dashboard_json)}


@router.get("/map")
async def get_monitoring_map(
    include_private: bool = False,
    include_satellite: bool = True,
    language: str = Query("es"),
    token: Optional[str] = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_async_session)
):
    """Generate interactive monitoring map"""
    
    # Check permissions for private stations
    if include_private and token:
        try:
            payload = decode_token(token)
            role = payload.get("role", "anonymous")
            # Check if user has permission to see private stations
            # ... permission check logic ...
        except:
            include_private = False
    
    # TODO: Query actual station data from database
    # Mock station data
    mock_stations = [
        {
            'name': 'Pozo DGA-01',
            'lat': -23.45,
            'lon': -68.32,
            'water_level_m': 44.5,
            'threshold_min': 43,
            'threshold_critical': 41,
            'flow_rate_ls': 12.3,
            'ph': 7.2,
            'arsenic_ppb': 8.5,
            'compliance_status': 'Compliant',
            'timestamp': datetime.utcnow().isoformat()
        },
        {
            'name': 'Vegas Tilopozo Monitor',
            'lat': -23.55,
            'lon': -68.25,
            'water_level_m': 42.1,
            'threshold_min': 43,
            'threshold_critical': 41,
            'flow_rate_ls': 8.7,
            'ph': 7.5,
            'arsenic_ppb': 9.2,
            'compliance_status': 'Warning',
            'timestamp': datetime.utcnow().isoformat()
        },
        {
            'name': 'SQM Extraction Well #3',
            'lat': -23.48,
            'lon': -68.28,
            'water_level_m': 40.5,
            'threshold_min': 43,
            'threshold_critical': 41,
            'flow_rate_ls': 85.4,
            'ph': 6.8,
            'arsenic_ppb': 7.8,
            'compliance_status': 'Critical',
            'timestamp': datetime.utcnow().isoformat()
        }
    ]
    
    map_html = DashboardService.create_monitoring_map(
        mock_stations,
        language,
        include_satellite
    )
    
    return {"map_html": map_html}