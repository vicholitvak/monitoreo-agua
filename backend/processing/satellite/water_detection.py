"""
Advanced water detection algorithms for Salar de Atacama
Specialized for salt flat environments with high mineral content
"""

import numpy as np
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
import xarray as xr
from scipy import ndimage
from skimage import morphology, measure, segmentation
from typing import Dict, List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class SalarWaterDetector:
    """
    Specialized water detection for Salar de Atacama's unique environment
    Handles: evaporation ponds, brine pools, vegas wetlands, salt crusts
    """
    
    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize water detector
        
        Args:
            model_path: Path to trained U-Net model
        """
        self.model = None
        if model_path:
            self.load_model(model_path)
        else:
            self.model = self.create_unet_model()
    
    def create_unet_model(
        self,
        input_shape: Tuple[int, int, int] = (256, 256, 6),
        num_classes: int = 5
    ) -> tf.keras.Model:
        """
        Create U-Net model for multi-class water segmentation
        
        Args:
            input_shape: Input shape (height, width, channels)
            num_classes: Number of output classes
        
        Returns:
            Compiled Keras model
        """
        inputs = keras.Input(shape=input_shape)
        
        # Encoder path with attention to salt flat spectral patterns
        # Block 1
        conv1 = layers.Conv2D(64, 3, activation='relu', padding='same')(inputs)
        conv1 = layers.BatchNormalization()(conv1)
        conv1 = layers.Conv2D(64, 3, activation='relu', padding='same')(conv1)
        conv1 = layers.BatchNormalization()(conv1)
        pool1 = layers.MaxPooling2D(pool_size=(2, 2))(conv1)
        
        # Block 2
        conv2 = layers.Conv2D(128, 3, activation='relu', padding='same')(pool1)
        conv2 = layers.BatchNormalization()(conv2)
        conv2 = layers.Conv2D(128, 3, activation='relu', padding='same')(conv2)
        conv2 = layers.BatchNormalization()(conv2)
        pool2 = layers.MaxPooling2D(pool_size=(2, 2))(conv2)
        
        # Block 3
        conv3 = layers.Conv2D(256, 3, activation='relu', padding='same')(pool2)
        conv3 = layers.BatchNormalization()(conv3)
        conv3 = layers.Conv2D(256, 3, activation='relu', padding='same')(conv3)
        conv3 = layers.BatchNormalization()(conv3)
        pool3 = layers.MaxPooling2D(pool_size=(2, 2))(conv3)
        
        # Block 4
        conv4 = layers.Conv2D(512, 3, activation='relu', padding='same')(pool3)
        conv4 = layers.BatchNormalization()(conv4)
        conv4 = layers.Conv2D(512, 3, activation='relu', padding='same')(conv4)
        conv4 = layers.BatchNormalization()(conv4)
        drop4 = layers.Dropout(0.5)(conv4)
        pool4 = layers.MaxPooling2D(pool_size=(2, 2))(drop4)
        
        # Bridge (bottom)
        conv5 = layers.Conv2D(1024, 3, activation='relu', padding='same')(pool4)
        conv5 = layers.BatchNormalization()(conv5)
        conv5 = layers.Conv2D(1024, 3, activation='relu', padding='same')(conv5)
        conv5 = layers.BatchNormalization()(conv5)
        drop5 = layers.Dropout(0.5)(conv5)
        
        # Decoder path with skip connections
        # Block 6
        up6 = layers.Conv2D(512, 2, activation='relu', padding='same')(
            layers.UpSampling2D(size=(2, 2))(drop5)
        )
        merge6 = layers.concatenate([drop4, up6], axis=3)
        conv6 = layers.Conv2D(512, 3, activation='relu', padding='same')(merge6)
        conv6 = layers.BatchNormalization()(conv6)
        conv6 = layers.Conv2D(512, 3, activation='relu', padding='same')(conv6)
        conv6 = layers.BatchNormalization()(conv6)
        
        # Block 7
        up7 = layers.Conv2D(256, 2, activation='relu', padding='same')(
            layers.UpSampling2D(size=(2, 2))(conv6)
        )
        merge7 = layers.concatenate([conv3, up7], axis=3)
        conv7 = layers.Conv2D(256, 3, activation='relu', padding='same')(merge7)
        conv7 = layers.BatchNormalization()(conv7)
        conv7 = layers.Conv2D(256, 3, activation='relu', padding='same')(conv7)
        conv7 = layers.BatchNormalization()(conv7)
        
        # Block 8
        up8 = layers.Conv2D(128, 2, activation='relu', padding='same')(
            layers.UpSampling2D(size=(2, 2))(conv7)
        )
        merge8 = layers.concatenate([conv2, up8], axis=3)
        conv8 = layers.Conv2D(128, 3, activation='relu', padding='same')(merge8)
        conv8 = layers.BatchNormalization()(conv8)
        conv8 = layers.Conv2D(128, 3, activation='relu', padding='same')(conv8)
        conv8 = layers.BatchNormalization()(conv8)
        
        # Block 9
        up9 = layers.Conv2D(64, 2, activation='relu', padding='same')(
            layers.UpSampling2D(size=(2, 2))(conv8)
        )
        merge9 = layers.concatenate([conv1, up9], axis=3)
        conv9 = layers.Conv2D(64, 3, activation='relu', padding='same')(merge9)
        conv9 = layers.BatchNormalization()(conv9)
        conv9 = layers.Conv2D(64, 3, activation='relu', padding='same')(conv9)
        conv9 = layers.BatchNormalization()(conv9)
        
        # Output layer
        # Classes: 0=background, 1=evaporation_pond, 2=brine_pool, 3=wetland, 4=salt_crust
        outputs = layers.Conv2D(num_classes, 1, activation='softmax')(conv9)
        
        model = keras.Model(inputs=inputs, outputs=outputs)
        
        # Compile with custom loss for class imbalance
        model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=1e-4),
            loss=self.weighted_categorical_crossentropy(),
            metrics=['accuracy', keras.metrics.MeanIoU(num_classes=num_classes)]
        )
        
        return model
    
    def weighted_categorical_crossentropy(self, weights: Optional[List[float]] = None):
        """
        Custom loss function with class weights for imbalanced data
        
        Args:
            weights: Class weights [background, evap_pond, brine, wetland, salt]
        """
        if weights is None:
            # Default weights favoring rare classes (wetlands are critical)
            weights = [0.5, 2.0, 1.5, 3.0, 1.0]
        
        weights = tf.constant(weights, dtype=tf.float32)
        
        def loss(y_true, y_pred):
            # Scale predictions to prevent numerical instability
            y_pred = tf.clip_by_value(y_pred, 1e-7, 1 - 1e-7)
            
            # Calculate weighted loss
            loss_val = y_true * tf.math.log(y_pred) * weights
            return -tf.reduce_sum(loss_val, axis=-1)
        
        return loss
    
    def adaptive_threshold_detection(
        self,
        indices: Dict[str, np.ndarray],
        elevation_data: Optional[np.ndarray] = None
    ) -> np.ndarray:
        """
        Adaptive threshold-based water detection using multiple indices
        
        Args:
            indices: Dictionary of water indices (ndwi, mndwi, etc.)
            elevation_data: Optional elevation model for topographic correction
        
        Returns:
            Water mask array
        """
        # Get array dimensions
        shape = indices['ndwi'].shape
        
        # Initialize water probability map
        water_prob = np.zeros(shape, dtype=np.float32)
        
        # MNDWI contribution (best for water/land separation)
        mndwi_water = indices['mndwi'] > 0.2
        water_prob += mndwi_water * 0.3
        
        # NDWI contribution
        ndwi_water = indices['ndwi'] > 0.1
        water_prob += ndwi_water * 0.2
        
        # AWEI contribution (good for salt flat environments)
        if 'awei_nsh' in indices:
            awei_water = indices['awei_nsh'] > 0.0
            water_prob += awei_water * 0.25
        
        # Salinity index for brine detection
        if 'salinity_index' in indices:
            high_salinity = indices['salinity_index'] > np.percentile(indices['salinity_index'], 75)
            water_prob += (mndwi_water & high_salinity) * 0.25
        
        # Apply topographic constraints if elevation data available
        if elevation_data is not None:
            # Water accumulates in low areas
            low_areas = elevation_data < np.percentile(elevation_data, 30)
            water_prob *= (1.0 + 0.2 * low_areas)
        
        # Adaptive thresholding using Otsu's method
        from skimage.filters import threshold_otsu
        
        # Calculate local threshold
        threshold = threshold_otsu(water_prob[water_prob > 0])
        
        # Create binary water mask
        water_mask = water_prob > threshold
        
        # Post-processing
        water_mask = self.morphological_cleanup(water_mask)
        
        return water_mask
    
    def morphological_cleanup(
        self,
        mask: np.ndarray,
        min_area: int = 9,  # Minimum 9 pixels (900m² at 10m resolution)
        closing_size: int = 3
    ) -> np.ndarray:
        """
        Clean up water mask using morphological operations
        
        Args:
            mask: Binary water mask
            min_area: Minimum area in pixels
            closing_size: Size of closing operation kernel
        
        Returns:
            Cleaned mask
        """
        # Morphological closing to fill gaps
        kernel = morphology.disk(closing_size)
        mask = morphology.binary_closing(mask, kernel)
        
        # Remove small objects
        mask = morphology.remove_small_objects(mask, min_size=min_area)
        
        # Fill holes
        mask = morphology.remove_small_holes(mask, area_threshold=min_area * 2)
        
        return mask
    
    def classify_water_bodies(
        self,
        water_mask: np.ndarray,
        indices: Dict[str, np.ndarray],
        spectral_data: Dict[str, np.ndarray]
    ) -> np.ndarray:
        """
        Classify different types of water bodies
        
        Args:
            water_mask: Binary water mask
            indices: Water indices
            spectral_data: Original spectral bands
        
        Returns:
            Classified water array
        """
        classification = np.zeros(water_mask.shape, dtype=np.uint8)
        
        # Only classify water pixels
        water_pixels = water_mask > 0
        
        if not np.any(water_pixels):
            return classification
        
        # Extract features for water pixels
        mndwi_water = indices['mndwi'][water_pixels]
        ndvi_water = indices['ndvi'][water_pixels]
        blue_water = spectral_data['blue'][water_pixels]
        
        # Initialize class array for water pixels
        water_classes = np.zeros(np.sum(water_pixels), dtype=np.uint8)
        
        # Class 1: Evaporation ponds (geometric, high reflectance, no vegetation)
        evap_pond_mask = (
            (mndwi_water > 0.3) & 
            (blue_water > np.percentile(blue_water, 70)) &
            (ndvi_water < 0.1)
        )
        water_classes[evap_pond_mask] = 1
        
        # Class 2: Brine pools (moderate reflectance)
        brine_mask = (
            (mndwi_water > 0.2) & 
            (mndwi_water <= 0.5) &
            (water_classes == 0)  # Not already classified
        )
        water_classes[brine_mask] = 2
        
        # Class 3: Wetlands/Vegas (water with vegetation)
        wetland_mask = (
            (ndvi_water > 0.2) &
            (water_classes == 0)
        )
        water_classes[wetland_mask] = 3
        
        # Class 4: Deep water (rare in Salar)
        deep_water_mask = (
            (mndwi_water > 0.5) &
            (water_classes == 0)
        )
        water_classes[deep_water_mask] = 4
        
        # Assign classifications back to full image
        classification[water_pixels] = water_classes
        
        # Detect salt crusts (not water but important)
        if 'salinity_index' in indices:
            salt_crust_mask = (
                (~water_mask) &
                (spectral_data['blue'] > np.percentile(spectral_data['blue'], 80)) &
                (indices['ndvi'] < 0.1) &
                (indices['salinity_index'] > np.percentile(indices['salinity_index'], 70))
            )
            classification[salt_crust_mask] = 5
        
        return classification
    
    def detect_evaporation_ponds_geometry(
        self,
        classification: np.ndarray,
        min_area: float = 10000,  # m²
        pixel_size: float = 10.0   # meters
    ) -> List[Dict]:
        """
        Detect geometric evaporation ponds used for lithium extraction
        
        Args:
            classification: Classified water array
            min_area: Minimum area in m²
            pixel_size: Pixel size in meters
        
        Returns:
            List of detected evaporation pond properties
        """
        # Extract evaporation pond class
        evap_ponds = (classification == 1).astype(np.uint8)
        
        # Label connected components
        labeled = measure.label(evap_ponds, connectivity=2)
        regions = measure.regionprops(labeled)
        
        ponds = []
        min_pixels = min_area / (pixel_size ** 2)
        
        for region in regions:
            if region.area < min_pixels:
                continue
            
            # Calculate geometric properties
            props = {
                'area_m2': region.area * (pixel_size ** 2),
                'perimeter_m': region.perimeter * pixel_size,
                'centroid': region.centroid,
                'bbox': region.bbox,
                'eccentricity': region.eccentricity,
                'solidity': region.solidity,  # Measure of rectangularity
                'major_axis_m': region.major_axis_length * pixel_size,
                'minor_axis_m': region.minor_axis_length * pixel_size,
                'orientation_deg': np.degrees(region.orientation)
            }
            
            # Evaporation ponds are typically rectangular
            # High solidity (>0.9) indicates geometric shape
            if props['solidity'] > 0.85:
                props['likely_artificial'] = True
            else:
                props['likely_artificial'] = False
            
            ponds.append(props)
        
        return ponds
    
    def calculate_water_balance(
        self,
        time_series: List[np.ndarray],
        dates: List[np.datetime64],
        pixel_size: float = 10.0
    ) -> Dict:
        """
        Calculate water balance changes over time
        
        Args:
            time_series: List of water masks
            dates: Corresponding dates
            pixel_size: Pixel size in meters
        
        Returns:
            Water balance statistics
        """
        if len(time_series) < 2:
            raise ValueError("Need at least 2 time points for water balance")
        
        pixel_area_m2 = pixel_size ** 2
        
        # Calculate water area for each time point
        water_areas = []
        for mask in time_series:
            area_m2 = np.sum(mask > 0) * pixel_area_m2
            water_areas.append(area_m2)
        
        # Calculate changes
        changes = np.diff(water_areas)
        
        # Calculate rates (m²/day)
        time_diffs = np.diff(dates).astype('timedelta64[D]').astype(float)
        change_rates = changes / time_diffs
        
        # Statistics
        balance = {
            'total_change_m2': water_areas[-1] - water_areas[0],
            'mean_change_rate_m2_per_day': np.mean(change_rates),
            'max_increase_m2_per_day': np.max(change_rates),
            'max_decrease_m2_per_day': np.min(change_rates),
            'volatility': np.std(change_rates),
            'trend': 'increasing' if water_areas[-1] > water_areas[0] else 'decreasing',
            'time_series': {
                'dates': [d.isoformat() for d in dates],
                'areas_m2': water_areas.tolist(),
                'changes_m2': changes.tolist(),
                'rates_m2_per_day': change_rates.tolist()
            }
        }
        
        return balance
    
    def validate_detection(
        self,
        classification: np.ndarray,
        ground_truth: Optional[np.ndarray] = None
    ) -> Dict:
        """
        Validate water detection results
        
        Args:
            classification: Predicted classification
            ground_truth: Optional ground truth data
        
        Returns:
            Validation metrics
        """
        metrics = {}
        
        # Basic statistics
        unique, counts = np.unique(classification, return_counts=True)
        class_distribution = dict(zip(unique, counts))
        
        metrics['class_distribution'] = class_distribution
        metrics['total_water_pixels'] = np.sum(classification > 0)
        
        if ground_truth is not None:
            # Calculate accuracy metrics
            from sklearn.metrics import accuracy_score, f1_score, confusion_matrix
            
            # Flatten arrays
            y_true = ground_truth.flatten()
            y_pred = classification.flatten()
            
            # Overall accuracy
            metrics['accuracy'] = accuracy_score(y_true, y_pred)
            
            # F1 score (macro average across classes)
            metrics['f1_macro'] = f1_score(y_true, y_pred, average='macro')
            
            # Per-class F1 scores
            metrics['f1_per_class'] = f1_score(y_true, y_pred, average=None)
            
            # Confusion matrix
            metrics['confusion_matrix'] = confusion_matrix(y_true, y_pred).tolist()
            
            # IoU (Intersection over Union) for water detection
            water_true = (y_true > 0)
            water_pred = (y_pred > 0)
            intersection = np.sum(water_true & water_pred)
            union = np.sum(water_true | water_pred)
            metrics['water_iou'] = intersection / union if union > 0 else 0
        
        return metrics
    
    def save_model(self, path: str):
        """Save trained model"""
        if self.model:
            self.model.save(path)
            logger.info(f"Model saved to {path}")
    
    def load_model(self, path: str):
        """Load trained model"""
        self.model = keras.models.load_model(
            path,
            custom_objects={'loss': self.weighted_categorical_crossentropy()}
        )
        logger.info(f"Model loaded from {path}")