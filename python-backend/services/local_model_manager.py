"""
Local Model Detection and Loading Service for Image Generation

This service handles detection, validation, and loading of local Stable Diffusion models
from the models/imgModel directory, supporting both .safetensors and .gguf formats.
"""

import os
import json
import hashlib
import logging
import time
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from dataclasses import dataclass, asdict
import struct

# Image generation libraries
try:
    from diffusers import (
        StableDiffusionXLPipeline,
        StableDiffusionPipeline,
        DiffusionPipeline,
        AutoencoderKL,
        UNet2DConditionModel
    )
    import torch
    DIFFUSERS_AVAILABLE = True
except ImportError:
    DIFFUSERS_AVAILABLE = False
    print("Warning: diffusers not available. Install with: pip install diffusers torch")

try:
    import safetensors
    from safetensors.torch import load_file
    SAFETENSORS_AVAILABLE = True
except ImportError:
    SAFETENSORS_AVAILABLE = False
    print("Warning: safetensors not available. Install with: pip install safetensors")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class ModelInfo:
    """Information about a detected model"""
    id: str
    name: str
    path: str
    format: str  # 'safetensors' or 'gguf'
    size: int
    model_type: str  # 'sdxl', 'sd15', 'flux', etc.
    nsfw_capable: bool
    style: str  # 'photorealistic', 'artistic', 'anime', etc.
    detected_at: datetime
    validated: bool
    validation_errors: List[str]
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        data['detected_at'] = self.detected_at.isoformat()
        return data

@dataclass
class ModelConfig:
    """Configuration for a loaded model"""
    model_id: str
    pipeline_type: str  # 'sdxl', 'sd15', etc.
    torch_dtype: str
    device: str
    memory_requirements: int  # MB
    optimal_settings: Dict[str, Any]
    nsfw_settings: Dict[str, Any]

class LocalModelManager:
    """Manages detection, validation, and loading of local image generation models"""
    
    def __init__(self, models_directory: str = "models/imgModel"):
        self.models_directory = Path(models_directory)
        self.detected_models: Dict[str, ModelInfo] = {}
        self.loaded_models: Dict[str, Any] = {}
        self.model_configs: Dict[str, ModelConfig] = {}
        
        # Supported formats and their validators
        self.supported_formats = {
            '.safetensors': self._validate_safetensors,
            '.gguf': self._validate_gguf
        }
        
        # Model type detection patterns
        self.model_patterns = {
            'sdxl': ['xl', 'sdxl', 'stable-diffusion-xl'],
            'sd15': ['v1-5', 'sd15', 'stable-diffusion-v1'],
            'flux': ['flux', 'artful', 'getphat'],
            'realistic': ['realistic', 'vision', 'photo'],
            'anime': ['anime', 'waifu', 'nai'],
            'nsfw': ['nsfw', 'adult', 'xxx', 'erotic', 'nude']
        }
        
        # Initialize
        self.models_directory.mkdir(parents=True, exist_ok=True)
        
        # Performance optimizer integration (lazy loading to avoid circular imports)
        self._performance_optimizer = None
        
        logger.info(f"LocalModelManager initialized with directory: {self.models_directory}")
    
    def _get_performance_optimizer(self):
        """Get performance optimizer instance (lazy loading)"""
        if self._performance_optimizer is None:
            try:
                from services.image_generation_performance_optimizer import get_performance_optimizer
                self._performance_optimizer = get_performance_optimizer()
            except ImportError:
                logger.warning("Performance optimizer not available")
                self._performance_optimizer = None
        return self._performance_optimizer
    
    async def detect_models(self) -> List[ModelInfo]:
        """
        Scan the models directory for .safetensors and .gguf files
        Returns list of detected and validated models
        """
        logger.info(f"Scanning for models in: {self.models_directory}")
        
        detected_models = []
        
        try:
            # Scan directory for model files
            for file_path in self.models_directory.iterdir():
                if file_path.is_file() and file_path.suffix.lower() in self.supported_formats:
                    logger.info(f"Found model file: {file_path.name}")
                    
                    # Create model info
                    model_info = await self._create_model_info(file_path)
                    
                    if model_info:
                        detected_models.append(model_info)
                        self.detected_models[model_info.id] = model_info
                        logger.info(f"Detected model: {model_info.name} ({model_info.format})")
            
            logger.info(f"Detection complete. Found {len(detected_models)} models")
            return detected_models
            
        except Exception as e:
            logger.error(f"Error during model detection: {e}")
            return []
    
    async def _create_model_info(self, file_path: Path) -> Optional[ModelInfo]:
        """Create ModelInfo object for a detected file"""
        try:
            # Generate unique ID
            model_id = hashlib.md5(str(file_path).encode()).hexdigest()
            
            # Get file stats
            stat = file_path.stat()
            file_size = stat.st_size
            
            # Determine format
            file_format = file_path.suffix.lower()[1:]  # Remove the dot
            
            # Light validation - just check if file exists and has correct extension
            # Full validation will be done when model is actually loaded
            is_valid = file_path.exists() and file_path.suffix.lower() in self.supported_formats
            validation_errors = [] if is_valid else ["File not found or unsupported format"]
            
            # Detect model type and characteristics
            model_type = self._detect_model_type(file_path.name)
            nsfw_capable = self._detect_nsfw_capability(file_path.name)
            style = self._detect_style(file_path.name)
            
            # Extract metadata if possible
            metadata = await self._extract_metadata(file_path, file_format)
            
            model_info = ModelInfo(
                id=model_id,
                name=file_path.name,
                path=str(file_path),
                format=file_format,
                size=file_size,
                model_type=model_type,
                nsfw_capable=nsfw_capable,
                style=style,
                detected_at=datetime.now(),
                validated=is_valid,
                validation_errors=validation_errors,
                metadata=metadata
            )
            
            return model_info
            
        except Exception as e:
            logger.error(f"Error creating model info for {file_path}: {e}")
            return None
    
    async def _validate_safetensors(self, file_path: Path) -> Tuple[bool, List[str]]:
        """Validate a .safetensors model file"""
        errors = []
        
        try:
            # Check if safetensors library is available
            if not SAFETENSORS_AVAILABLE:
                errors.append("safetensors library not available")
                return False, errors
            
            # Basic file size check
            if file_path.stat().st_size < 1024:  # Less than 1KB
                errors.append("File too small to be a valid model")
                return False, errors
            
            # Try to read the safetensors header
            with open(file_path, 'rb') as f:
                # Read header length (first 8 bytes)
                header_size_bytes = f.read(8)
                if len(header_size_bytes) < 8:
                    errors.append("Invalid safetensors header: file too short")
                    return False, errors
                
                # Unpack header size
                header_size = struct.unpack('<Q', header_size_bytes)[0]
                
                # Validate header size is reasonable
                if header_size > 100 * 1024 * 1024:  # 100MB header seems excessive
                    errors.append("Safetensors header size too large")
                    return False, errors
                
                # Try to read and parse header
                header_bytes = f.read(header_size)
                if len(header_bytes) < header_size:
                    errors.append("Could not read complete safetensors header")
                    return False, errors
                
                try:
                    header = json.loads(header_bytes.decode('utf-8'))
                    
                    # Validate header structure
                    if not isinstance(header, dict):
                        errors.append("Invalid safetensors header format")
                        return False, errors
                    
                    # Check for required metadata
                    if '__metadata__' not in header:
                        # Not necessarily an error, but worth noting
                        pass
                    
                    # Count tensors
                    tensor_count = len([k for k in header.keys() if k != '__metadata__'])
                    if tensor_count == 0:
                        errors.append("No tensors found in safetensors file")
                        return False, errors
                    
                    logger.info(f"Safetensors validation passed: {tensor_count} tensors found")
                    
                except json.JSONDecodeError:
                    errors.append("Could not parse safetensors header JSON")
                    return False, errors
            
            # Additional validation: try to load a small portion
            try:
                # This is a more thorough check but might be slow for large files
                # We'll just check if the file can be opened by safetensors
                tensors = load_file(str(file_path), device='cpu')
                if not tensors:
                    errors.append("No tensors could be loaded from file")
                    return False, errors
                
                logger.info(f"Successfully loaded {len(tensors)} tensors from safetensors file")
                
            except Exception as e:
                errors.append(f"Could not load tensors: {str(e)}")
                return False, errors
            
            return True, []
            
        except Exception as e:
            errors.append(f"Validation error: {str(e)}")
            return False, errors
    
    async def _validate_gguf(self, file_path: Path) -> Tuple[bool, List[str]]:
        """Validate a .gguf model file"""
        errors = []
        
        try:
            # Basic file size check
            if file_path.stat().st_size < 1024:  # Less than 1KB
                errors.append("File too small to be a valid GGUF model")
                return False, errors
            
            # Check GGUF magic number
            with open(file_path, 'rb') as f:
                magic = f.read(4)
                if magic != b'GGUF':
                    errors.append("Invalid GGUF magic number")
                    return False, errors
                
                # Read version
                version_bytes = f.read(4)
                if len(version_bytes) < 4:
                    errors.append("Could not read GGUF version")
                    return False, errors
                
                version = struct.unpack('<I', version_bytes)[0]
                if version < 1 or version > 10:  # Reasonable version range
                    errors.append(f"Unsupported GGUF version: {version}")
                    return False, errors
                
                logger.info(f"GGUF validation passed: version {version}")
            
            return True, []
            
        except Exception as e:
            errors.append(f"GGUF validation error: {str(e)}")
            return False, errors
    
    def _detect_model_type(self, filename: str) -> str:
        """Detect model type from filename"""
        filename_lower = filename.lower()
        
        for model_type, patterns in self.model_patterns.items():
            for pattern in patterns:
                if pattern in filename_lower:
                    return model_type
        
        # Default detection based on common patterns
        if 'xl' in filename_lower or 'sdxl' in filename_lower:
            return 'sdxl'
        elif 'flux' in filename_lower:
            return 'flux'
        else:
            return 'sd15'  # Default to SD 1.5
    
    def _detect_nsfw_capability(self, filename: str) -> bool:
        """Detect if model is NSFW capable from filename"""
        filename_lower = filename.lower()
        
        nsfw_indicators = ['nsfw', 'adult', 'xxx', 'erotic', 'nude', 'artful', 'realistic']
        
        return any(indicator in filename_lower for indicator in nsfw_indicators)
    
    def _detect_style(self, filename: str) -> str:
        """Detect model style from filename"""
        filename_lower = filename.lower()
        
        if any(pattern in filename_lower for pattern in ['realistic', 'photo', 'vision']):
            return 'photorealistic'
        elif any(pattern in filename_lower for pattern in ['anime', 'waifu', 'nai']):
            return 'anime'
        elif any(pattern in filename_lower for pattern in ['art', 'paint', 'creative']):
            return 'artistic'
        else:
            return 'versatile'
    
    async def _extract_metadata(self, file_path: Path, file_format: str) -> Dict[str, Any]:
        """Extract metadata from model file"""
        metadata = {
            'filename': file_path.name,
            'file_size_mb': round(file_path.stat().st_size / (1024 * 1024), 2),
            'format': file_format
        }
        
        try:
            if file_format == 'safetensors' and SAFETENSORS_AVAILABLE:
                # Try to extract safetensors metadata
                with open(file_path, 'rb') as f:
                    header_size_bytes = f.read(8)
                    header_size = struct.unpack('<Q', header_size_bytes)[0]
                    header_bytes = f.read(header_size)
                    header = json.loads(header_bytes.decode('utf-8'))
                    
                    if '__metadata__' in header:
                        metadata.update(header['__metadata__'])
                    
                    # Count tensors and estimate parameters
                    tensor_count = len([k for k in header.keys() if k != '__metadata__'])
                    metadata['tensor_count'] = tensor_count
                    
        except Exception as e:
            logger.warning(f"Could not extract metadata from {file_path}: {e}")
        
        return metadata
    
    async def load_model(self, model_id: str, device: str = "auto") -> bool:
        """
        Load a specific model into memory using robust loading
        Returns True if successful, False otherwise
        """
        if model_id not in self.detected_models:
            logger.error(f"Model {model_id} not found in detected models")
            return False

        if model_id in self.loaded_models:
            logger.info(f"Model {model_id} already loaded")
            return True

        model_info = self.detected_models[model_id]

        try:
            # Use robust model loader for safe loading
            from services.robust_model_loader import get_robust_model_loader
            robust_loader = get_robust_model_loader()

            logger.info(f"Loading model with robust loader: {model_info.name}")

            # Load model with comprehensive error handling
            result = await robust_loader.load_model_with_timeout(
                model_path=model_info.path,
                model_id=model_id,
                model_type=model_info.model_type,
                device=device
            )

            if not result.success:
                logger.error(f"Robust loading failed: {result.error_message}")
                return False

            # Log any warnings
            for warning in result.warnings:
                logger.warning(f"Model loading warning: {warning}")

            # Store loaded model info
            self.loaded_models[model_id] = {
                'pipeline': result.pipeline,
                'model_info': model_info,
                'device': device,
                'loaded_at': datetime.now(),
                'load_time': result.load_time,
                'memory_used': result.memory_used,
                'robust_loaded': True
            }

            # Create model configuration
            config = ModelConfig(
                model_id=model_id,
                pipeline_type=model_info.model_type,
                torch_dtype="float16" if device == "cuda" else "float32",
                device=device,
                memory_requirements=self._estimate_memory_requirements(model_info),
                optimal_settings=self._get_optimal_settings(model_info),
                nsfw_settings=self._get_nsfw_settings(model_info)
            )

            self.model_configs[model_id] = config

            # Apply performance optimizations if available
            performance_optimizer = self._get_performance_optimizer()
            if performance_optimizer:
                try:
                    from services.image_generation_performance_optimizer import QualityPreset
                    optimized_pipeline = performance_optimizer.optimize_pipeline(
                        result.pipeline, QualityPreset.STANDARD
                    )

                    # Cache the model
                    performance_optimizer.cache_model(
                        model_id, optimized_pipeline, model_info.model_type, result.load_time
                    )

                    # Update stored pipeline
                    self.loaded_models[model_id]['pipeline'] = optimized_pipeline

                except Exception as opt_error:
                    logger.warning(f"Performance optimization failed: {opt_error}")

            logger.info(f"Successfully loaded model: {model_info.name} in {result.load_time:.2f}s")
            return True

        except Exception as e:
            logger.error(f"Failed to load model {model_info.name}: {e}")

            # Emergency cleanup
            try:
                from services.robust_model_loader import get_robust_model_loader
                robust_loader = get_robust_model_loader()
                robust_loader.unload_model(model_id)
            except Exception as cleanup_error:
                logger.error(f"Cleanup failed: {cleanup_error}")

            return False
    
    def _estimate_memory_requirements(self, model_info: ModelInfo) -> int:
        """Estimate memory requirements in MB"""
        # Rough estimation based on file size and model type
        base_memory = model_info.size // (1024 * 1024)  # Convert to MB
        
        if model_info.model_type == 'sdxl':
            return int(base_memory * 1.5)  # SDXL needs more memory
        else:
            return int(base_memory * 1.2)
    
    def _get_optimal_settings(self, model_info: ModelInfo) -> Dict[str, Any]:
        """Get optimal generation settings for model"""
        if model_info.model_type == 'sdxl':
            return {
                'width': 1024,
                'height': 1024,
                'steps': 30,
                'guidance_scale': 7.5,
                'scheduler': 'euler_ancestral'
            }
        elif model_info.model_type == 'flux':
            return {
                'width': 768,
                'height': 1024,
                'steps': 25,
                'guidance_scale': 6.0,
                'scheduler': 'euler_ancestral'
            }
        else:  # SD 1.5
            return {
                'width': 512,
                'height': 768,
                'steps': 50,
                'guidance_scale': 7.5,
                'scheduler': 'euler_ancestral'
            }
    
    def _get_nsfw_settings(self, model_info: ModelInfo) -> Dict[str, Any]:
        """Get NSFW-specific settings"""
        return {
            'enabled': model_info.nsfw_capable,
            'negative_prompt_additions': [] if model_info.nsfw_capable else [
                'nsfw', 'nude', 'naked', 'explicit', 'sexual'
            ]
        }
    
    def unload_model(self, model_id: str) -> bool:
        """Unload a model from memory using robust cleanup"""
        if model_id not in self.loaded_models:
            logger.warning(f"Model {model_id} not loaded")
            return False
        
        try:
            # Check if model was loaded with robust loader
            model_data = self.loaded_models[model_id]
            if model_data.get('robust_loaded', False):
                # Use robust loader for cleanup
                from services.robust_model_loader import get_robust_model_loader
                robust_loader = get_robust_model_loader()
                success = robust_loader.unload_model(model_id)
                
                if success:
                    # Clean up local tracking
                    del self.loaded_models[model_id]
                    if model_id in self.model_configs:
                        del self.model_configs[model_id]
                    
                    logger.info(f"Unloaded model with robust cleanup: {model_id}")
                    return True
                else:
                    logger.warning(f"Robust cleanup failed for {model_id}, trying manual cleanup")
            
            # Fallback to manual cleanup
            pipeline_data = self.loaded_models[model_id]
            if hasattr(pipeline_data['pipeline'], 'to'):
                pipeline_data['pipeline'].to('cpu')
            
            del self.loaded_models[model_id]
            
            if model_id in self.model_configs:
                del self.model_configs[model_id]
            
            # Force garbage collection
            import gc
            gc.collect()
            
            if DIFFUSERS_AVAILABLE and torch.cuda.is_available():
                torch.cuda.empty_cache()
            
            logger.info(f"Unloaded model: {model_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error unloading model {model_id}: {e}")
            return False
    
    def get_loaded_models(self) -> List[Dict[str, Any]]:
        """Get list of currently loaded models"""
        return [
            {
                'model_id': model_id,
                'model_info': data['model_info'].to_dict(),
                'device': data['device'],
                'loaded_at': data['loaded_at'].isoformat()
            }
            for model_id, data in self.loaded_models.items()
        ]
    
    def get_detected_models(self) -> List[Dict[str, Any]]:
        """Get list of all detected models"""
        return [model_info.to_dict() for model_info in self.detected_models.values()]
    
    def get_model_info(self, model_id: str) -> Optional[ModelInfo]:
        """Get information about a specific model"""
        return self.detected_models.get(model_id)
    
    def is_model_loaded(self, model_id: str) -> bool:
        """Check if a model is currently loaded"""
        return model_id in self.loaded_models
    
    def get_pipeline(self, model_id: str) -> Optional[Any]:
        """Get the loaded pipeline for a model"""
        # First check performance optimizer cache
        performance_optimizer = self._get_performance_optimizer()
        if performance_optimizer:
            cached_pipeline = performance_optimizer.get_cached_model(model_id)
            if cached_pipeline:
                logger.debug(f"Retrieved model {model_id} from performance cache")
                return cached_pipeline
        
        # Fallback to local cache
        if model_id in self.loaded_models:
            return self.loaded_models[model_id]['pipeline']
        return None
    
    async def refresh_models(self) -> List[ModelInfo]:
        """Refresh the list of detected models"""
        logger.info("Refreshing model detection...")
        self.detected_models.clear()
        return await self.detect_models()

# Global instance
_local_model_manager = None

def get_local_model_manager() -> LocalModelManager:
    """Get the global LocalModelManager instance"""
    global _local_model_manager
    if _local_model_manager is None:
        # Use correct path relative to python-backend directory
        _local_model_manager = LocalModelManager('../models/imgModel')
    return _local_model_manager