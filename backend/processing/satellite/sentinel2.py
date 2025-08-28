"""
Sentinel-2 satellite data processing pipeline for Salar de Atacama water monitoring
"""

import numpy as np
import xarray as xr
import rioxarray as rxr
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional
import pystac_client
import planetary_computer as pc
import stackstac
from shapely.geometry import box, Polygon
import geopandas as gpd
from rasterio.enums import Resampling
import logging

logger = logging.getLogger(__name__)


class Sentinel2Processor:
    """Process Sentinel-2 imagery for water detection in Salar de Atacama"""
    
    SALAR_BBOX = [-68.6, -23.8, -67.9, -23.1]  # [min_lon, min_lat, max_lon, max_lat]
    
    # Sentinel-2 band configurations
    BANDS = {
        'B02': {'name': 'blue', 'resolution': 10, 'wavelength': 490},
        'B03': {'name': 'green', 'resolution': 10, 'wavelength': 560},
        'B04': {'name': 'red', 'resolution': 10, 'wavelength': 665},
        'B05': {'name': 'rededge1', 'resolution': 20, 'wavelength': 705},
        'B06': {'name': 'rededge2', 'resolution': 20, 'wavelength': 740},
        'B07': {'name': 'rededge3', 'resolution': 20, 'wavelength': 783},
        'B08': {'name': 'nir', 'resolution': 10, 'wavelength': 842},
        'B8A': {'name': 'nir_narrow', 'resolution': 20, 'wavelength': 865},
        'B11': {'name': 'swir1', 'resolution': 20, 'wavelength': 1610},
        'B12': {'name': 'swir2', 'resolution': 20, 'wavelength': 2190},
        'SCL': {'name': 'scene_class', 'resolution': 20, 'wavelength': None}
    }
    
    # Scene classification values
    SCL_VALUES = {
        0: 'no_data',
        1: 'saturated_defective',
        2: 'dark_shadows',
        3: 'cloud_shadows',
        4: 'vegetation',
        5: 'bare_soil',
        6: 'water',
        7: 'unclassified',
        8: 'cloud_medium_prob',
        9: 'cloud_high_prob',
        10: 'thin_cirrus',
        11: 'snow_ice'
    }
    
    def __init__(self, use_planetary_computer: bool = True):
        """
        Initialize Sentinel-2 processor
        
        Args:
            use_planetary_computer: Use Microsoft Planetary Computer for data access
        """
        self.use_planetary_computer = use_planetary_computer
        self.catalog = None
        self._init_catalog()
    
    def _init_catalog(self):
        """Initialize STAC catalog connection"""
        if self.use_planetary_computer:
            # Use Microsoft Planetary Computer
            self.catalog = pystac_client.Client.open(
                "https://planetarycomputer.microsoft.com/api/stac/v1",
                modifier=pc.sign_inplace,
            )
        else:
            # Use ESA's Copernicus Data Space
            self.catalog = pystac_client.Client.open(
                "https://earth-search.aws.element84.com/v1"
            )
    
    def search_imagery(
        self,
        start_date: datetime,
        end_date: datetime,
        bbox: Optional[List[float]] = None,
        max_cloud_cover: float = 20.0
    ) -> List[Dict]:
        """
        Search for Sentinel-2 imagery
        
        Args:
            start_date: Start date for search
            end_date: End date for search
            bbox: Bounding box [min_lon, min_lat, max_lon, max_lat]
            max_cloud_cover: Maximum cloud coverage percentage
        
        Returns:
            List of STAC items matching criteria
        """
        if bbox is None:
            bbox = self.SALAR_BBOX
        
        search = self.catalog.search(
            collections=["sentinel-2-l2a"],
            bbox=bbox,
            datetime=f"{start_date.isoformat()}/{end_date.isoformat()}",
            query={"eo:cloud_cover": {"lt": max_cloud_cover}}
        )
        
        items = list(search.items())
        logger.info(f"Found {len(items)} Sentinel-2 scenes")
        
        return items
    
    def load_scene(
        self,
        item,
        bands: List[str] = None,
        resolution: int = 10
    ) -> xr.Dataset:
        """
        Load Sentinel-2 scene data
        
        Args:
            item: STAC item
            bands: List of bands to load
            resolution: Target resolution in meters
        
        Returns:
            xarray Dataset with requested bands
        """
        if bands is None:
            bands = ['B02', 'B03', 'B04', 'B08', 'B11', 'B12', 'SCL']
        
        # Load data using stackstac
        data = stackstac.stack(
            [item],
            assets=bands,
            resolution=resolution,
            bounds_latlon=self.SALAR_BBOX,
            resampling=Resampling.bilinear
        )
        
        # Remove single-item dimension
        data = data.squeeze()
        
        return data
    
    def calculate_water_indices(self, data: xr.Dataset) -> xr.Dataset:
        """
        Calculate water detection indices
        
        Args:
            data: xarray Dataset with Sentinel-2 bands
        
        Returns:
            xarray Dataset with calculated indices
        """
        indices = xr.Dataset()
        
        # Normalized Difference Water Index (NDWI)
        # (Green - NIR) / (Green + NIR)
        indices['ndwi'] = (data['B03'] - data['B08']) / (data['B03'] + data['B08'])
        
        # Modified Normalized Difference Water Index (MNDWI)
        # (Green - SWIR1) / (Green + SWIR1)
        indices['mndwi'] = (data['B03'] - data['B11']) / (data['B03'] + data['B11'])
        
        # Automated Water Extraction Index (AWEI_nsh)
        # For non-shadow areas
        indices['awei_nsh'] = (
            4 * (data['B03'] - data['B11']) - 
            (0.25 * data['B08'] + 2.75 * data['B12'])
        )
        
        # Normalized Difference Vegetation Index (NDVI)
        # (NIR - Red) / (NIR + Red)
        indices['ndvi'] = (data['B08'] - data['B04']) / (data['B08'] + data['B04'])
        
        # Salinity Index (custom for Atacama)
        # High SWIR values indicate salt/mineral content
        indices['salinity_index'] = (data['B11'] + data['B12']) / 2
        
        # Normalized indices to 0-1 range
        indices['salinity_normalized'] = (
            (indices['salinity_index'] - indices['salinity_index'].min()) /
            (indices['salinity_index'].max() - indices['salinity_index'].min())
        )
        
        return indices
    
    def detect_water_features(
        self,
        data: xr.Dataset,
        indices: xr.Dataset
    ) -> xr.Dataset:
        """
        Detect different water features in Salar de Atacama
        
        Args:
            data: Original Sentinel-2 data
            indices: Calculated water indices
        
        Returns:
            xarray Dataset with classified water features
        """
        classification = xr.Dataset()
        
        # Evaporation ponds (lithium extraction)
        # Geometric, high mineral content, shallow water
        evaporation_ponds = (
            (indices['mndwi'] > 0.3) & 
            (data['B02'] > 0.2) &  # High blue reflectance
            (indices['salinity_normalized'] > 0.15) &
            (indices['ndvi'] < 0.1)  # No vegetation
        )
        
        # Natural brine pools
        # Irregular shape, moderate mineral content
        brine_pools = (
            (indices['mndwi'] > 0.2) & 
            (indices['mndwi'] < 0.5) & 
            (indices['awei_nsh'] > 0.1) &
            (~evaporation_ponds)
        )
        
        # Vegas wetlands (critical habitat)
        # Water with vegetation
        wetlands = (
            (indices['ndwi'] > 0.1) & 
            (indices['ndwi'] < 0.4) & 
            (indices['ndvi'] > 0.2) & 
            (indices['ndvi'] < 0.6)
        )
        
        # Salt crusts
        # Very high reflectance, no water
        salt_crusts = (
            (data['B02'] > 0.4) & 
            (indices['mndwi'] < 0.1) &
            (indices['ndvi'] < 0.1)
        )
        
        # Deep water (rare in Salar)
        deep_water = (
            (indices['mndwi'] > 0.5) & 
            (indices['awei_nsh'] > 0.5)
        )
        
        # Combine classifications
        water_class = xr.zeros_like(data['B02'], dtype=np.uint8)
        water_class = water_class.where(~evaporation_ponds, 1)  # Evaporation ponds = 1
        water_class = water_class.where(~brine_pools, 2)        # Brine pools = 2
        water_class = water_class.where(~wetlands, 3)           # Wetlands = 3
        water_class = water_class.where(~salt_crusts, 4)        # Salt crusts = 4
        water_class = water_class.where(~deep_water, 5)         # Deep water = 5
        
        classification['water_class'] = water_class
        classification['evaporation_ponds'] = evaporation_ponds
        classification['brine_pools'] = brine_pools
        classification['wetlands'] = wetlands
        classification['salt_crusts'] = salt_crusts
        classification['deep_water'] = deep_water
        
        return classification
    
    def calculate_water_area(
        self,
        classification: xr.Dataset,
        pixel_size: float = 10.0
    ) -> Dict[str, float]:
        """
        Calculate area of different water features
        
        Args:
            classification: Water classification dataset
            pixel_size: Pixel size in meters
        
        Returns:
            Dictionary with areas in km²
        """
        pixel_area_m2 = pixel_size * pixel_size
        pixel_area_km2 = pixel_area_m2 / 1e6
        
        areas = {
            'evaporation_ponds': float(classification['evaporation_ponds'].sum() * pixel_area_km2),
            'brine_pools': float(classification['brine_pools'].sum() * pixel_area_km2),
            'wetlands': float(classification['wetlands'].sum() * pixel_area_km2),
            'salt_crusts': float(classification['salt_crusts'].sum() * pixel_area_km2),
            'deep_water': float(classification['deep_water'].sum() * pixel_area_km2),
        }
        
        areas['total_water'] = (
            areas['evaporation_ponds'] + 
            areas['brine_pools'] + 
            areas['wetlands'] + 
            areas['deep_water']
        )
        
        return areas
    
    def detect_changes(
        self,
        classification_t1: xr.Dataset,
        classification_t2: xr.Dataset,
        date_t1: datetime,
        date_t2: datetime
    ) -> xr.Dataset:
        """
        Detect changes between two time periods
        
        Args:
            classification_t1: Classification at time 1
            classification_t2: Classification at time 2
            date_t1: Date of first image
            date_t2: Date of second image
        
        Returns:
            xarray Dataset with change detection results
        """
        changes = xr.Dataset()
        
        # Calculate change in water class
        changes['water_class_change'] = (
            classification_t2['water_class'] - classification_t1['water_class']
        )
        
        # Specific changes of interest
        # New evaporation ponds (expansion of mining operations)
        changes['new_evaporation_ponds'] = (
            (~classification_t1['evaporation_ponds']) & 
            classification_t2['evaporation_ponds']
        )
        
        # Wetland loss (critical for conservation)
        changes['wetland_loss'] = (
            classification_t1['wetlands'] & 
            (~classification_t2['wetlands'])
        )
        
        # Water to salt (desiccation)
        changes['water_to_salt'] = (
            (classification_t1['brine_pools'] | classification_t1['deep_water']) &
            classification_t2['salt_crusts']
        )
        
        # Calculate days between observations
        days_diff = (date_t2 - date_t1).days
        changes.attrs['days_between'] = days_diff
        changes.attrs['date_t1'] = date_t1.isoformat()
        changes.attrs['date_t2'] = date_t2.isoformat()
        
        return changes
    
    def process_time_series(
        self,
        start_date: datetime,
        end_date: datetime,
        frequency_days: int = 5
    ) -> List[Dict]:
        """
        Process time series of Sentinel-2 imagery
        
        Args:
            start_date: Start date
            end_date: End date
            frequency_days: Minimum days between scenes
        
        Returns:
            List of processed results
        """
        results = []
        
        # Search for all available imagery
        items = self.search_imagery(start_date, end_date, max_cloud_cover=30)
        
        # Sort by date
        items.sort(key=lambda x: x.datetime)
        
        # Process scenes with minimum frequency
        last_date = None
        
        for item in items:
            item_date = item.datetime
            
            # Skip if too close to last processed date
            if last_date and (item_date - last_date).days < frequency_days:
                continue
            
            try:
                # Load scene
                data = self.load_scene(item)
                
                # Calculate indices
                indices = self.calculate_water_indices(data)
                
                # Classify water features
                classification = self.detect_water_features(data, indices)
                
                # Calculate areas
                areas = self.calculate_water_area(classification)
                
                # Store results
                result = {
                    'date': item_date,
                    'scene_id': item.id,
                    'cloud_cover': item.properties.get('eo:cloud_cover', 0),
                    'areas_km2': areas,
                    'classification': classification,
                    'indices': indices
                }
                
                results.append(result)
                last_date = item_date
                
                logger.info(f"Processed scene from {item_date.date()}")
                
            except Exception as e:
                logger.error(f"Error processing scene {item.id}: {e}")
                continue
        
        return results