#!/usr/bin/env python3
"""
Comprehensive API endpoint testing script
"""

import httpx
import asyncio
import json
from datetime import datetime, timedelta

class APITester:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.token = None
        
    async def test_authentication(self):
        """Test authentication endpoints"""
        print("🔐 Testing Authentication")
        print("-" * 30)
        
        async with httpx.AsyncClient() as client:
            # Test login
            login_data = {
                "username": "admin",
                "password": "admin123"
            }
            
            response = await client.post(
                f"{self.base_url}/api/v1/auth/login",
                data=login_data
            )
            
            if response.status_code == 200:
                data = response.json()
                self.token = data["access_token"]
                print(f"✅ Login successful")
                print(f"   Token type: {data['token_type']}")
                print(f"   User role: {data['user_role']}")
                print(f"   Expires in: {data['expires_in']} seconds")
                return True
            else:
                print(f"❌ Login failed: {response.status_code}")
                print(f"   Error: {response.text}")
                return False
    
    async def test_measurements(self):
        """Test measurement endpoints"""
        print("\n📊 Testing Measurement Endpoints")
        print("-" * 40)
        
        if not self.token:
            print("❌ No authentication token available")
            return
            
        headers = {"Authorization": f"Bearer {self.token}"}
        
        async with httpx.AsyncClient() as client:
            # Test latest measurements
            response = await client.get(
                f"{self.base_url}/api/v1/measurements/latest",
                headers=headers
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Latest measurements retrieved")
                print(f"   Stations: {len(data)} found")
                if data:
                    station_id = list(data.keys())[0]
                    station_data = data[station_id]
                    print(f"   Sample station: {station_id}")
                    print(f"   Water level: {station_data.get('water_level_m', 'N/A')} m")
            else:
                print(f"❌ Failed to get measurements: {response.status_code}")
            
            # Test time series
            end_date = datetime.now()
            start_date = end_date - timedelta(days=7)
            
            params = {
                "station_id": "STATION_001",
                "parameter": "water_level_m",
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat()
            }
            
            response = await client.get(
                f"{self.base_url}/api/v1/measurements/timeseries",
                params=params
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Time series data retrieved")
                print(f"   Data points: {len(data.get('data', []))}")
            else:
                print(f"❌ Failed to get time series: {response.status_code}")
    
    async def test_dashboard(self):
        """Test dashboard endpoints"""
        print("\n📈 Testing Dashboard Endpoints")
        print("-" * 40)
        
        async with httpx.AsyncClient() as client:
            # Test water level chart
            params = {
                "station_id": "STATION_001",
                "language": "es"
            }
            
            response = await client.get(
                f"{self.base_url}/api/v1/dashboard/chart/water-level",
                params=params
            )
            
            if response.status_code == 200:
                data = response.json()
                print("✅ Water level chart generated")
                chart_data = json.loads(data["chart"])
                print(f"   Chart traces: {len(chart_data.get('data', []))}")
            else:
                print(f"❌ Failed to generate chart: {response.status_code}")
            
            # Test monitoring map
            params = {"language": "es", "include_satellite": True}
            
            response = await client.get(
                f"{self.base_url}/api/v1/dashboard/map",
                params=params
            )
            
            if response.status_code == 200:
                data = response.json()
                print("✅ Monitoring map generated")
                print(f"   Map HTML length: {len(data['map_html'])} characters")
            else:
                print(f"❌ Failed to generate map: {response.status_code}")
    
    async def test_health_and_info(self):
        """Test system health and info endpoints"""
        print("\n🏥 Testing System Health")
        print("-" * 30)
        
        async with httpx.AsyncClient() as client:
            # Test root endpoint
            response = await client.get(f"{self.base_url}/")
            
            if response.status_code == 200:
                data = response.json()
                print("✅ Root endpoint accessible")
                print(f"   Service: {data.get('name')}")
                print(f"   Version: {data.get('version')}")
                print(f"   Status: {data.get('status')}")
            else:
                print(f"❌ Root endpoint failed: {response.status_code}")
            
            # Test health check
            response = await client.get(f"{self.base_url}/health")
            
            if response.status_code == 200:
                data = response.json()
                print("✅ Health check passed")
                print(f"   Overall status: {data.get('status')}")
                for service, status in data.get('checks', {}).items():
                    print(f"   {service}: {status}")
            else:
                print(f"❌ Health check failed: {response.status_code}")

async def main():
    """Run all API tests"""
    print("🧪 Salar de Atacama Water Monitor - API Testing")
    print("=" * 60)
    
    tester = APITester()
    
    # Run tests in sequence
    auth_success = await tester.test_authentication()
    
    if auth_success:
        await tester.test_measurements()
        await tester.test_dashboard()
    
    await tester.test_health_and_info()
    
    print("\n" + "=" * 60)
    print("🎉 API testing completed!")
    print("\n💡 Next steps:")
    print("   1. Visit http://localhost:8000/api/v1/docs for interactive API docs")
    print("   2. Check http://localhost:3000 for Grafana monitoring")
    print("   3. Use http://localhost:5050 for database administration")

if __name__ == "__main__":
    asyncio.run(main())