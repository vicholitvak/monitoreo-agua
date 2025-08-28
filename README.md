# Salar de Atacama Water Monitoring Platform

An interactive water monitoring platform to monitor water in the Salar de Atacama basin, bridging the information gap between mining companies and satellites such as Sentinel-2.

## Overview

This platform leverages **free Sentinel-2 satellite imagery**, integrates Chilean government databases, and creates sustainable access to critical water data for all stakeholders in the Salar de Atacama region.

### Key Features

- **Real-time water monitoring** from 300+ measurement points
- **Sentinel-2 satellite analysis** updated every 5 days
- **Multi-language support** (Spanish, English, Kunza)
- **Role-based access control** for different stakeholder groups
- **Interactive dashboards** with Plotly and Folium
- **Compliance tracking** for mining operations
- **Community reporting** system
- **Predictive analytics** and alert systems

## Technology Stack

- **Backend**: FastAPI (Python 3.11)
- **Database**: PostgreSQL with PostGIS and TimescaleDB
- **Cache**: Redis
- **Task Queue**: Celery
- **ML/AI**: TensorFlow for satellite image processing
- **Visualization**: Plotly, Folium
- **Infrastructure**: Docker, Nginx
- **Monitoring**: Prometheus, Grafana

## Quick Start

### Prerequisites

- Docker and Docker Compose
- At least 8GB RAM and 50GB disk space
- (Optional) Copernicus/Planetary Computer API keys for satellite data

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/your-org/salar-water-monitor.git
   cd salar-water-monitor
   ```

2. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Start the services**
   ```bash
   docker-compose up -d
   ```

4. **Initialize the database**
   ```bash
   docker-compose exec backend python -m alembic upgrade head
   ```

5. **Access the platform**
   - API Documentation: http://localhost:8000/api/v1/docs
   - Dashboard: http://localhost:80
   - Monitoring: http://localhost:3000 (Grafana)
   - Database Admin: http://localhost:5050 (pgAdmin)

### Default Credentials

- **Admin User**: admin / admin123
- **Community User**: community_user / community123
- **Mining Company**: mining_company / mining123

## API Endpoints

### Authentication
- `POST /api/v1/auth/login` - User authentication
- `POST /api/v1/auth/register` - User registration
- `GET /api/v1/auth/me` - Current user info

### Water Measurements
- `GET /api/v1/measurements/latest` - Latest measurements
- `POST /api/v1/measurements/` - Add new measurement
- `GET /api/v1/measurements/statistics` - Statistical summaries
- `GET /api/v1/measurements/timeseries` - Time series data
- `GET /api/v1/measurements/export` - Data export

### Monitoring Stations
- `GET /api/v1/stations/` - List stations
- `GET /api/v1/stations/{station_id}` - Station details
- `POST /api/v1/stations/` - Create station

### Dashboard & Visualization
- `GET /api/v1/dashboard/chart/water-level` - Water level charts
- `GET /api/v1/dashboard/multi-parameter` - Multi-parameter dashboard
- `GET /api/v1/dashboard/map` - Interactive monitoring map

### Satellite Data
- `GET /api/v1/satellite/scenes` - Available satellite scenes
- `POST /api/v1/satellite/process` - Process satellite imagery
- `GET /api/v1/satellite/water-detection` - Water feature detection

## Data Sources

### Chilean Government APIs
- **DGA** (Dirección General de Aguas): Water rights and quality measurements
- **SEIA** (Sistema de Evaluación de Impacto Ambiental): Environmental compliance
- **DMC** (Dirección Meteorológica): Weather data

### Mining Company Data
- **SQM Public Platform**: Real-time extraction and monitoring data
- **Albemarle**: Environmental monitoring (through SEIA)

### Satellite Data
- **Sentinel-2**: Free multispectral imagery (10m resolution, 5-day revisit)
- **Landsat**: Supplementary imagery and long-term analysis

## User Roles & Permissions

### Community Member (Free Tier)
- Access to public water level data
- Basic visualizations and alerts
- Monthly reports
- Community reporting system

### Municipal/NGO ($99/month)
- Advanced analytics and forecasting
- Custom report generation
- API access (1,000 calls/month)
- Water demand planning tools

### Enterprise Mining ($15,000/month)
- Comprehensive compliance monitoring
- Real-time data streaming
- Unlimited API access
- Predictive analytics
- Custom integrations

## Development

### Project Structure
```
salar-water-monitor/
├── backend/                 # FastAPI application
│   ├── api/v1/             # API endpoints
│   ├── core/               # Configuration and security
│   ├── models/             # Database models
│   ├── processing/         # Satellite and data processing
│   └── integrations/       # External API integrations
├── frontend/               # Vue.js frontend (coming soon)
├── migrations/             # Database migrations
├── tests/                  # Test suite
├── docker-compose.yml      # Development environment
└── README.md
```

### Running Tests
```bash
docker-compose exec backend pytest
```

### Adding New Data Sources
1. Create integration module in `backend/integrations/`
2. Add configuration variables to `backend/core/config.py`
3. Create API endpoints in `backend/api/v1/endpoints/`
4. Add tests in `tests/`

## Deployment

### Production Environment
```bash
# Use production docker-compose file
docker-compose -f docker-compose.prod.yml up -d

# Set up SSL certificates
certbot --nginx -d aguaatacama.cl
```

### Monitoring
- **Prometheus**: Metrics collection at :9090
- **Grafana**: Visualization at :3000
- **Flower**: Celery monitoring at :5555

### Scaling
- **Horizontal scaling**: Add multiple backend workers
- **Database**: Use PostgreSQL replica for read queries
- **Cache**: Redis cluster for high availability
- **Storage**: S3 or MinIO for satellite imagery

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes with tests
4. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Funding & Sustainability

This platform is funded through a tiered model:
- **Free access** for indigenous communities and local residents
- **Subscription fees** from municipalities, NGOs, and mining companies
- **Government grants** from CORFO, World Bank, and GEF
- **Carbon credit revenue** from quantified water conservation

## Contact

- **Email**: info@aguaatacama.cl
- **Website**: https://aguaatacama.cl
- **Issues**: https://github.com/your-org/salar-water-monitor/issues

## Acknowledgments

- Indigenous Atacameño communities for their traditional water knowledge
- Chilean government agencies (DGA, SEIA, DMC) for data access
- European Space Agency for Sentinel-2 imagery
- Open source community for foundational technologies