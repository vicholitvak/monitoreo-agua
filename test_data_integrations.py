#!/usr/bin/env python3
"""
Test Chilean government data integrations
"""

import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from backend.integrations.chilean_gov_apis import (
    DGAIntegration,
    SQMPublicPlatform, 
    SEIAIntegration,
    ChileanMeteoData,
    IntegratedDataService
)
from datetime import datetime, timedelta

async def test_dga_integration():
    """Test DGA (water authority) integration"""
    print("🏛️  Testing DGA Integration")
    print("-" * 30)
    
    async with DGAIntegration() as dga:
        # Test water rights search
        try:
            rights = await dga.get_water_rights(
                region="Antofagasta",
                comuna="San Pedro de Atacama"
            )
            print(f"✅ Water rights query: {len(rights)} records found")
            if rights:
                sample = rights[0]
                print(f"   Sample holder: {sample.get('holder_name', 'Unknown')}")
                print(f"   Flow rate: {sample.get('flow_rate_ls', 'N/A')} L/s")
        except Exception as e:
            print(f"❌ Water rights error: {e}")
        
        # Test water quality measurements
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=90)
            
            quality_data = await dga.get_water_quality_measurements(
                start_date=start_date,
                end_date=end_date
            )
            print(f"✅ Water quality data: {len(quality_data)} records")
            if not quality_data.empty:
                print(f"   Date range: {quality_data['timestamp'].min()} to {quality_data['timestamp'].max()}")
        except Exception as e:
            print(f"❌ Water quality error: {e}")

async def test_sqm_integration():
    """Test SQM public platform integration"""
    print("\n🏭 Testing SQM Public Platform")
    print("-" * 35)
    
    async with SQMPublicPlatform() as sqm:
        # Test monitoring stations
        try:
            stations = await sqm.get_monitoring_stations()
            print(f"✅ Monitoring stations: {len(stations)} found")
            if stations:
                active_stations = [s for s in stations if s.get('is_active')]
                print(f"   Active stations: {len(active_stations)}")
        except Exception as e:
            print(f"❌ Stations error: {e}")
        
        # Test extraction data
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=30)
            
            extraction = await sqm.get_extraction_data(
                start_date=start_date,
                end_date=end_date
            )
            print(f"✅ Extraction data: {len(extraction)} records")
            if not extraction.empty:
                total_extraction = extraction['extraction_rate_ls'].sum()
                print(f"   Total extraction: {total_extraction:.1f} L/s cumulative")
        except Exception as e:
            print(f"❌ Extraction data error: {e}")

async def test_weather_integration():
    """Test meteorological data integration"""
    print("\n🌤️  Testing Weather Data Integration") 
    print("-" * 40)
    
    async with ChileanMeteoData() as weather:
        # Test weather data from Atacama stations
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=7)
            
            weather_data = await weather.get_weather_data(
                station_code="SCSP",  # San Pedro de Atacama
                start_date=start_date,
                end_date=end_date
            )
            print(f"✅ Weather data: {len(weather_data)} records")
            if not weather_data.empty:
                avg_temp = weather_data['temperature_c'].mean()
                total_precip = weather_data['precipitation_mm'].sum()
                print(f"   Average temperature: {avg_temp:.1f}°C")
                print(f"   Total precipitation: {total_precip:.1f}mm")
        except Exception as e:
            print(f"❌ Weather data error: {e}")
        
        # Test evaporation rate calculation
        try:
            evap_rate = await weather.get_evaporation_rate(
                lat=-23.5, lon=-68.3  # Salar de Atacama center
            )
            print(f"✅ Evaporation rate: {evap_rate:.1f} mm/day")
        except Exception as e:
            print(f"❌ Evaporation error: {e}")

async def test_integrated_service():
    """Test the integrated data service"""
    print("\n🔄 Testing Integrated Data Service")
    print("-" * 40)
    
    service = IntegratedDataService()
    
    try:
        location = {"lat": -23.5, "lon": -68.3}
        date_range = {
            "start": datetime.now() - timedelta(days=30),
            "end": datetime.now()
        }
        
        integrated_data = await service.get_comprehensive_data(
            location=location,
            date_range=date_range
        )
        
        print("✅ Integrated data collection completed")
        print(f"   Data sources: {len(integrated_data.get('data_sources', {}))}")
        print(f"   Water rights: {len(integrated_data.get('water_rights', []))} records")
        print(f"   Monitoring stations: {len(integrated_data.get('monitoring_stations', []))}")
        print(f"   Environmental projects: {len(integrated_data.get('environmental_projects', []))}")
        print(f"   Evaporation rate: {integrated_data.get('evaporation_rate_mm_day', 'N/A')} mm/day")
        
    except Exception as e:
        print(f"❌ Integrated service error: {e}")

async def main():
    """Run all integration tests"""
    print("🔗 Testing Chilean Government Data Integrations")
    print("=" * 60)
    
    await test_dga_integration()
    await test_sqm_integration()
    await test_weather_integration()
    await test_integrated_service()
    
    print("\n" + "=" * 60)
    print("🎉 Data integration testing completed!")
    print("\n📝 Notes:")
    print("   - Some endpoints may return mock data without API credentials")
    print("   - Real government APIs may have rate limits or require authentication")
    print("   - Weather data includes fallback synthetic data for testing")

if __name__ == "__main__":
    asyncio.run(main())