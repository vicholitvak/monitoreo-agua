-- Salar de Atacama Water Monitoring Database Schema
-- Requires PostgreSQL with PostGIS and TimescaleDB extensions

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS timescaledb;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Main time-series table for water measurements
CREATE TABLE water_measurements (
    id SERIAL,
    measurement_uuid UUID DEFAULT uuid_generate_v4(),
    station_id TEXT NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL,
    location GEOMETRY(POINT, 4326) NOT NULL,
    water_level_m DOUBLE PRECISION,
    flow_rate_ls DOUBLE PRECISION,
    temperature_c DOUBLE PRECISION,
    conductivity_us DOUBLE PRECISION,
    ph_level DOUBLE PRECISION,
    dissolved_oxygen_mgl DOUBLE PRECISION,
    turbidity_ntu DOUBLE PRECISION,
    arsenic_ppb DOUBLE PRECISION,  -- Critical for Atacama
    lithium_ppm DOUBLE PRECISION,  -- Mining indicator
    boron_ppm DOUBLE PRECISION,     -- Important for agriculture
    chloride_mgl DOUBLE PRECISION,
    sulfate_mgl DOUBLE PRECISION,
    source_type TEXT CHECK (source_type IN ('sensor', 'satellite', 'manual', 'api', 'model')),
    quality_flag INTEGER CHECK (quality_flag BETWEEN 0 AND 5),
    validation_status TEXT DEFAULT 'unvalidated' CHECK (validation_status IN ('unvalidated', 'validated', 'flagged', 'rejected')),
    metadata JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (timestamp, station_id)
);

-- Convert to TimescaleDB hypertable for performance
SELECT create_hypertable('water_measurements', 'timestamp', 'station_id', 4);

-- Create spatial and temporal indexes
CREATE INDEX idx_water_location ON water_measurements USING GIST (location);
CREATE INDEX idx_water_station_time ON water_measurements (station_id, timestamp DESC);
CREATE INDEX idx_water_quality_flag ON water_measurements (quality_flag) WHERE quality_flag > 2;

-- Monitoring station registry
CREATE TABLE monitoring_stations (
    station_id TEXT PRIMARY KEY,
    name_es TEXT NOT NULL,  -- Spanish name
    name_en TEXT,           -- English name
    name_kun TEXT,          -- Kunza (indigenous language)
    location GEOMETRY(POINT, 4326) NOT NULL,
    elevation_m INTEGER,
    depth_m DOUBLE PRECISION,  -- For wells
    station_type TEXT CHECK (station_type IN ('well', 'surface', 'wetland', 'pond', 'spring', 'river')),
    water_body TEXT,  -- Name of water body
    owner TEXT,       -- SQM, Albemarle, DGA, Community, Municipality
    operator TEXT,
    installation_date DATE,
    last_maintenance DATE,
    is_active BOOLEAN DEFAULT TRUE,
    is_public BOOLEAN DEFAULT FALSE,
    telemetry_enabled BOOLEAN DEFAULT FALSE,
    measurement_frequency_minutes INTEGER,
    alert_thresholds JSONB,
    cultural_significance TEXT,  -- For indigenous sites
    protected_area BOOLEAN DEFAULT FALSE,
    metadata JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create spatial index for station locations
CREATE INDEX idx_station_location ON monitoring_stations USING GIST (location);
CREATE INDEX idx_station_owner ON monitoring_stations (owner);
CREATE INDEX idx_station_active ON monitoring_stations (is_active) WHERE is_active = TRUE;

-- Water extraction permits and rights
CREATE TABLE water_rights (
    right_id TEXT PRIMARY KEY,
    holder_name TEXT NOT NULL,
    holder_rut TEXT,  -- Chilean tax ID
    right_type TEXT CHECK (right_type IN ('consuntivo', 'no_consuntivo', 'provisional', 'definitivo')),
    water_source TEXT CHECK (water_source IN ('superficial', 'subterranea', 'brine')),
    authorized_flow_ls DOUBLE PRECISION,
    annual_volume_m3 DOUBLE PRECISION,
    location GEOMETRY(POINT, 4326),
    basin TEXT,
    sub_basin TEXT,
    grant_date DATE,
    expiry_date DATE,
    dga_resolution TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    last_inspection DATE,
    compliance_status TEXT DEFAULT 'compliant' CHECK (compliance_status IN ('compliant', 'warning', 'violation', 'suspended')),
    metadata JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Compliance tracking table
CREATE TABLE compliance_events (
    id SERIAL PRIMARY KEY,
    event_uuid UUID DEFAULT uuid_generate_v4(),
    company TEXT NOT NULL,
    station_id TEXT REFERENCES monitoring_stations(station_id),
    event_timestamp TIMESTAMPTZ NOT NULL,
    event_type TEXT CHECK (event_type IN ('threshold_exceeded', 'missing_data', 'equipment_failure', 'unauthorized_extraction', 'reporting_violation')),
    parameter TEXT NOT NULL,
    measured_value DOUBLE PRECISION,
    threshold_value DOUBLE PRECISION,
    exceeded_percentage DOUBLE PRECISION,
    duration_minutes INTEGER,
    rca_requirement TEXT,  -- Reference to specific RCA requirement
    sma_notification_id TEXT,  -- Environmental authority notification
    reported_to_sma BOOLEAN DEFAULT FALSE,
    sma_report_date TIMESTAMPTZ,
    community_notified BOOLEAN DEFAULT FALSE,
    community_notification_date TIMESTAMPTZ,
    resolution_status TEXT DEFAULT 'pending' CHECK (resolution_status IN ('pending', 'investigating', 'resolved', 'sanctioned')),
    resolution_date TIMESTAMPTZ,
    corrective_actions TEXT,
    metadata JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Alert configuration
CREATE TABLE alert_rules (
    rule_id SERIAL PRIMARY KEY,
    rule_name TEXT NOT NULL,
    station_id TEXT REFERENCES monitoring_stations(station_id),
    parameter TEXT NOT NULL,
    condition TEXT CHECK (condition IN ('less_than', 'greater_than', 'equals', 'not_equals', 'rate_of_change')),
    threshold_value DOUBLE PRECISION,
    rate_threshold DOUBLE PRECISION,  -- For rate of change alerts
    time_window_minutes INTEGER DEFAULT 60,
    consecutive_violations INTEGER DEFAULT 1,
    severity TEXT CHECK (severity IN ('info', 'warning', 'critical', 'emergency')),
    is_active BOOLEAN DEFAULT TRUE,
    notification_channels JSONB,  -- email, sms, webhook, etc.
    notification_recipients JSONB,
    cooldown_minutes INTEGER DEFAULT 60,
    metadata JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Alert history
CREATE TABLE alert_history (
    id SERIAL PRIMARY KEY,
    alert_uuid UUID DEFAULT uuid_generate_v4(),
    rule_id INTEGER REFERENCES alert_rules(rule_id),
    station_id TEXT REFERENCES monitoring_stations(station_id),
    triggered_at TIMESTAMPTZ NOT NULL,
    parameter TEXT NOT NULL,
    measured_value DOUBLE PRECISION,
    threshold_value DOUBLE PRECISION,
    severity TEXT,
    notification_sent BOOLEAN DEFAULT FALSE,
    notification_channels JSONB,
    acknowledged BOOLEAN DEFAULT FALSE,
    acknowledged_by TEXT,
    acknowledged_at TIMESTAMPTZ,
    resolution_notes TEXT,
    metadata JSONB
);

-- Satellite imagery analysis results
CREATE TABLE satellite_observations (
    id SERIAL PRIMARY KEY,
    observation_uuid UUID DEFAULT uuid_generate_v4(),
    satellite TEXT NOT NULL,  -- Sentinel-2A, Sentinel-2B, Landsat-8, etc.
    acquisition_date TIMESTAMPTZ NOT NULL,
    processing_date TIMESTAMPTZ DEFAULT NOW(),
    tile_id TEXT,  -- Sentinel tile ID (e.g., 19KFB)
    cloud_coverage_percent DOUBLE PRECISION,
    scene_geometry GEOMETRY(POLYGON, 4326),
    water_bodies_detected INTEGER,
    total_water_area_km2 DOUBLE PRECISION,
    evaporation_pond_area_km2 DOUBLE PRECISION,
    wetland_area_km2 DOUBLE PRECISION,
    brine_pool_area_km2 DOUBLE PRECISION,
    ndvi_mean DOUBLE PRECISION,
    ndwi_mean DOUBLE PRECISION,
    processing_algorithm TEXT,
    quality_score DOUBLE PRECISION CHECK (quality_score BETWEEN 0 AND 1),
    image_url TEXT,
    thumbnail_url TEXT,
    analysis_results JSONB,
    metadata JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create spatial index for satellite observations
CREATE INDEX idx_satellite_geometry ON satellite_observations USING GIST (scene_geometry);
CREATE INDEX idx_satellite_date ON satellite_observations (acquisition_date DESC);

-- Environmental impact assessments
CREATE TABLE environmental_assessments (
    assessment_id SERIAL PRIMARY KEY,
    project_name TEXT NOT NULL,
    company TEXT NOT NULL,
    seia_code TEXT UNIQUE,  -- SEIA project code
    assessment_type TEXT CHECK (assessment_type IN ('DIA', 'EIA')),  -- Declaration or Study
    submission_date DATE,
    approval_date DATE,
    rca_number TEXT,  -- Environmental qualification resolution
    status TEXT CHECK (status IN ('submitted', 'under_review', 'approved', 'rejected', 'withdrawn')),
    project_geometry GEOMETRY(POLYGON, 4326),
    water_extraction_authorized_ls DOUBLE PRECISION,
    monitoring_requirements JSONB,
    mitigation_measures JSONB,
    document_urls JSONB,
    metadata JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Community observations and reports
CREATE TABLE community_reports (
    report_id SERIAL PRIMARY KEY,
    report_uuid UUID DEFAULT uuid_generate_v4(),
    reporter_id TEXT,  -- Anonymous or user ID
    community_name TEXT,
    report_date TIMESTAMPTZ DEFAULT NOW(),
    location GEOMETRY(POINT, 4326),
    observation_type TEXT CHECK (observation_type IN ('water_level_change', 'water_quality', 'wildlife', 'vegetation', 'infrastructure', 'other')),
    description TEXT NOT NULL,
    severity TEXT CHECK (severity IN ('low', 'medium', 'high', 'critical')),
    photos JSONB,  -- Array of photo URLs
    verified BOOLEAN DEFAULT FALSE,
    verified_by TEXT,
    verification_date TIMESTAMPTZ,
    verification_notes TEXT,
    follow_up_required BOOLEAN DEFAULT FALSE,
    resolution_status TEXT DEFAULT 'pending' CHECK (resolution_status IN ('pending', 'investigating', 'resolved', 'dismissed')),
    metadata JSONB
);

-- Create continuous aggregates for performance
CREATE MATERIALIZED VIEW hourly_water_stats
WITH (timescaledb.continuous) AS
SELECT 
    time_bucket('1 hour', timestamp) AS hour,
    station_id,
    AVG(water_level_m) as avg_level,
    MIN(water_level_m) as min_level,
    MAX(water_level_m) as max_level,
    AVG(flow_rate_ls) as avg_flow,
    AVG(ph_level) as avg_ph,
    AVG(conductivity_us) as avg_conductivity,
    AVG(arsenic_ppb) as avg_arsenic,
    COUNT(*) as reading_count
FROM water_measurements
WHERE timestamp > NOW() - INTERVAL '6 months'
GROUP BY hour, station_id
WITH NO DATA;

-- Create policy to refresh the continuous aggregate
SELECT add_continuous_aggregate_policy('hourly_water_stats',
    start_offset => INTERVAL '3 hours',
    end_offset => INTERVAL '1 hour',
    schedule_interval => INTERVAL '1 hour');

-- Daily aggregates
CREATE MATERIALIZED VIEW daily_water_stats
WITH (timescaledb.continuous) AS
SELECT 
    time_bucket('1 day', timestamp) AS day,
    station_id,
    AVG(water_level_m) as avg_level,
    MIN(water_level_m) as min_level,
    MAX(water_level_m) as max_level,
    AVG(flow_rate_ls) as avg_flow,
    SUM(flow_rate_ls * 86.4) as daily_volume_m3,  -- Convert L/s to m³/day
    AVG(arsenic_ppb) as avg_arsenic,
    MAX(arsenic_ppb) as max_arsenic,
    COUNT(*) as reading_count
FROM water_measurements
WHERE timestamp > NOW() - INTERVAL '2 years'
GROUP BY day, station_id
WITH NO DATA;

-- Create policy for daily aggregate
SELECT add_continuous_aggregate_policy('daily_water_stats',
    start_offset => INTERVAL '3 days',
    end_offset => INTERVAL '1 day',
    schedule_interval => INTERVAL '1 day');

-- Create retention policy (keep raw data for 5 years, then compress)
SELECT add_retention_policy('water_measurements', INTERVAL '5 years');

-- Create compression policy (compress data older than 3 months)
ALTER TABLE water_measurements SET (
    timescaledb.compress,
    timescaledb.compress_segmentby = 'station_id'
);

SELECT add_compression_policy('water_measurements', INTERVAL '3 months');

-- Create function for automatic timestamp updates
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply trigger to tables with updated_at
CREATE TRIGGER update_monitoring_stations_updated_at 
    BEFORE UPDATE ON monitoring_stations 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_alert_rules_updated_at 
    BEFORE UPDATE ON alert_rules 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- Create indexes for common queries
CREATE INDEX idx_compliance_company_date ON compliance_events (company, event_timestamp DESC);
CREATE INDEX idx_compliance_unresolved ON compliance_events (resolution_status) WHERE resolution_status != 'resolved';
CREATE INDEX idx_alerts_active ON alert_rules (is_active) WHERE is_active = TRUE;
CREATE INDEX idx_community_reports_pending ON community_reports (resolution_status) WHERE resolution_status = 'pending';

-- Grant appropriate permissions (adjust based on your user setup)
-- GRANT SELECT ON ALL TABLES IN SCHEMA public TO readonly_user;
-- GRANT ALL ON ALL TABLES IN SCHEMA public TO app_user;
-- GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO app_user;