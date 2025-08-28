#!/usr/bin/env python3
"""
Test script for satellite processing pipeline
"""

import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from backend.processing.satellite.sentinel2 import Sentinel2Processor
from backend.processing.satellite.water_detection import SalarWaterDetector
from datetime import datetime, timedelta
import numpy as np

async def test_satellite_processing():
    """Test the satellite processing pipeline"""
    
    print("🛰️  Testing Satellite Processing Pipeline")
    print("=" * 50)
    
    # Initialize processors
    sentinel_processor = Sentinel2Processor(use_planetary_computer=True)
    water_detector = SalarWaterDetector()
    
    # Test 1: Search for imagery
    print("\n1. Searching for Sentinel-2 imagery...")
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)
    
    try:
        items = sentinel_processor.search_imagery(
            start_date=start_date,
            end_date=end_date,
            max_cloud_cover=20.0
        )
        print(f"✅ Found {len(items)} Sentinel-2 scenes")
        
        if items:
            latest_item = items[0]
            print(f"   Latest scene: {latest_item.id}")
            print(f"   Date: {latest_item.datetime}")
            print(f"   Cloud cover: {latest_item.properties.get('eo:cloud_cover', 'Unknown')}%")
    
    except Exception as e:
        print(f"❌ Error searching imagery: {e}")
        print("   Note: This may be due to missing API credentials")
    
    # Test 2: Mock water detection
    print("\n2. Testing water detection algorithms...")
    
    # Create synthetic data for testing
    height, width = 256, 256
    mock_bands = {
        'B02': np.random.rand(height, width) * 0.3,  # Blue
        'B03': np.random.rand(height, width) * 0.4,  # Green  
        'B04': np.random.rand(height, width) * 0.3,  # Red
        'B08': np.random.rand(height, width) * 0.5,  # NIR
        'B11': np.random.rand(height, width) * 0.2,  # SWIR1
        'B12': np.random.rand(height, width) * 0.1   # SWIR2
    }
    
    # Add some water features
    water_mask = np.zeros((height, width), dtype=bool)
    water_mask[100:150, 100:150] = True  # Simulate water body
    
    # Adjust spectral values for water
    for band in ['B02', 'B03']:
        mock_bands[band][water_mask] *= 1.5  # Higher blue/green for water
    mock_bands['B08'][water_mask] *= 0.3    # Lower NIR for water
    
    try:
        # Calculate water indices
        import xarray as xr
        data = xr.Dataset({
            name: (['y', 'x'], values) for name, values in mock_bands.items()
        })
        
        indices = sentinel_processor.calculate_water_indices(data)
        print("✅ Water indices calculated successfully")
        print(f"   NDWI range: {float(indices['ndwi'].min()):.3f} to {float(indices['ndwi'].max()):.3f}")
        print(f"   MNDWI range: {float(indices['mndwi'].min()):.3f} to {float(indices['mndwi'].max()):.3f}")
        
        # Detect water features
        classification = sentinel_processor.detect_water_features(data, indices)
        areas = sentinel_processor.calculate_water_area(classification)
        
        print("✅ Water features detected")
        print(f"   Total water area: {areas['total_water']:.2f} km²")
        print(f"   Evaporation ponds: {areas['evaporation_ponds']:.2f} km²")
        print(f"   Wetlands: {areas['wetlands']:.2f} km²")
        
    except Exception as e:
        print(f"❌ Error in water detection: {e}")
    
    # Test 3: ML model architecture
    print("\n3. Testing ML model architecture...")
    
    try:
        model = water_detector.create_unet_model()
        print("✅ U-Net model created successfully")
        print(f"   Parameters: {model.count_params():,}")
        print(f"   Input shape: {model.input_shape}")
        print(f"   Output shape: {model.output_shape}")
        
        # Test prediction with random data
        test_input = np.random.rand(1, 256, 256, 6)
        prediction = model.predict(test_input, verbose=0)
        print(f"   Prediction shape: {prediction.shape}")
        
    except Exception as e:
        print(f"❌ Error creating ML model: {e}")
    
    print("\n" + "=" * 50)
    print("🎉 Satellite processing test completed!")

if __name__ == "__main__":
    asyncio.run(test_satellite_processing())