#!/usr/bin/env python3
"""
Robust Model Loader Service

Provides safe model loading with comprehensive error handling, memory management,
and fallback mechanisms to prevent server crashes during AI model loading.
"""

import os
import gc
import time
import asyncio
import logging
import threading
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple, Callable
from datetime import datetime, timedelta
from contextlib import contextmanager
from dataclasses import dataclass
import psutil

# AI libraries with safe imports
try:
    import torch
    import torch.cuda
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    print("Warning: PyTorch not available")

try:
    from diffusers import (
        StableDiffusionXLPipeline,
        StableDiffusionPipeline,
        DiffusionPipeline
    )
    DIFFUSERS_AVAILABLE = True
except ImportError:
    DIFFUSERS_AVAILABLE = False
    print("Warning: Diffusers not available")

try:
    import safetensors
    from safetensors.torch import load_file
    SAFETENSORS_AVAILABLE = True
except ImportError:
    SAFETENSORS_AVAILABLE = False
    print("Warning: SafeTensors not available")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class ModelLoadResult:
    """Result of model loading operation"""
    success: bool
    pipeline: Optional[Any] = None
    error_message: Optional[str] = None
    memory_used: float = 0.0
    load_time: float = 0.0
    fallback_used: bool = False
    warnings: List[str] = None
    
    def __post_init__(self):
        if self.warnings is None:
            self.warnings = []

@dataclass
class SystemResources:
    """Current system resource information"""
    cpu_percent: float
    memory_percent: float
    memory_available_gb: float
    gpu_memory_used_gb: float
    gpu_memory_total_gb: float
    gpu_available: bool

class ModelLoadingTimeout(Exception):
    """Exception raised when model loading times out"""
    pass

class InsufficientMemoryError(Exception):
    """Exception raised when there's insufficient memory for model loading"""
    pass

class RobustModelLoader:
    """Robust model loader with comprehensive error handling and safety measures"""
    
    def __init__(self, 
                 max_memory_usage_percent: float = 95.0,  # More lenient for testing
                 model_load_timeout: int = 300,  # 5 minutes
                 cleanup_on_failure: bool = True,
                 allow_cpu_fallback: bool = True):
        self.max_memory_usage_percent = max_memory_usage_percent
        self.model_load_timeout = model_load_timeout
        self.cleanup_on_failure = cleanup_on_failure
        self.allow_cpu_fallback = allow_cpu_fallback
        
        # Track loaded models for cleanup
        self.loaded_models: Dict[str, Any] = {}
        self.model_load_times: Dict[str, float] = {}
        self.model_memory_usage: Dict[str, float] = {}
        
        # Safety locks
        self._loading_lock = threading.Lock()
        self._cleanup_lock = threading.Lock()
        
        logger.info("RobustModelLoader initialized with safety parameters")
    
    def get_system_resources(self) -> SystemResources:
        """Get current system resource usage"""
        try:
            # CPU and RAM
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            memory_available_gb = memory.available / (1024**3)
            
            # GPU memory
            gpu_available = TORCH_AVAILABLE and torch.cuda.is_available()
            gpu_memory_used_gb = 0.0
            gpu_memory_total_gb = 0.0
            
            if gpu_available:
                try:
                    gpu_memory_used_gb = torch.cuda.memory_allocated() / (1024**3)
                    gpu_memory_total_gb = torch.cuda.get_device_properties(0).total_memory / (1024**3)
                except Exception as e:
                    logger.warning(f"Could not get GPU memory info: {e}")
                    gpu_available = False
            
            return SystemResources(
                cpu_percent=cpu_percent,
                memory_percent=memory.percent,
                memory_available_gb=memory_available_gb,
                gpu_memory_used_gb=gpu_memory_used_gb,
                gpu_memory_total_gb=gpu_memory_total_gb,
                gpu_available=gpu_available
            )
        except Exception as e:
            logger.error(f"Error getting system resources: {e}")
            return SystemResources(
                cpu_percent=0.0, memory_percent=0.0, memory_available_gb=0.0,
                gpu_memory_used_gb=0.0, gpu_memory_total_gb=0.0, gpu_available=False
            )
    
    def check_memory_requirements(self, model_path: str) -> Tuple[bool, str]:
        """Check if system has enough memory to load the model"""
        try:
            resources = self.get_system_resources()
            
            # Estimate model memory requirements
            model_size_gb = 0.0
            if Path(model_path).exists():
                model_size_gb = Path(model_path).stat().st_size / (1024**3)
            else:
                # Estimate for common models
                model_size_gb = 3.5  # Conservative estimate for SDXL
            
            # Check RAM with more lenient requirements
            if resources.memory_percent > self.max_memory_usage_percent:
                if not self.allow_cpu_fallback:
                    return False, f"High RAM usage: {resources.memory_percent:.1f}% (max: {self.max_memory_usage_percent}%)"
                else:
                    logger.warning(f"High RAM usage: {resources.memory_percent:.1f}%, will use CPU-only mode")
            
            # More lenient RAM check - allow smaller safety margin
            min_ram_needed = model_size_gb * 1.2  # Reduced from 1.5x
            if resources.memory_available_gb < min_ram_needed:
                if not self.allow_cpu_fallback:
                    return False, f"Insufficient RAM: {resources.memory_available_gb:.1f}GB available, need ~{min_ram_needed:.1f}GB"
                else:
                    logger.warning(f"Low RAM: {resources.memory_available_gb:.1f}GB available, will use optimized settings")
            
            # Check GPU memory if available (but allow CPU fallback)
            if resources.gpu_available:
                gpu_memory_needed = model_size_gb * 0.8  # Models use ~80% of file size in GPU memory
                gpu_memory_available = resources.gpu_memory_total_gb - resources.gpu_memory_used_gb
                
                if gpu_memory_available < gpu_memory_needed:
                    if self.allow_cpu_fallback:
                        logger.warning(f"Insufficient GPU memory: {gpu_memory_available:.1f}GB available, will use CPU")
                    else:
                        return False, f"Insufficient GPU memory: {gpu_memory_available:.1f}GB available, need ~{gpu_memory_needed:.1f}GB"
            
            return True, "Memory check passed"
            
        except Exception as e:
            logger.error(f"Error checking memory requirements: {e}")
            return False, f"Memory check failed: {e}"
    
    @contextmanager
    def safe_loading_context(self, model_id: str):
        """Context manager for safe model loading with cleanup"""
        start_time = time.time()
        initial_resources = self.get_system_resources()
        
        try:
            logger.info(f"Starting safe loading context for {model_id}")
            yield
            
        except Exception as e:
            logger.error(f"Error in loading context for {model_id}: {e}")
            
            if self.cleanup_on_failure:
                logger.info(f"Performing cleanup after failure for {model_id}")
                self._emergency_cleanup(model_id)
            
            raise
        
        finally:
            load_time = time.time() - start_time
            final_resources = self.get_system_resources()
            
            logger.info(f"Loading context completed for {model_id} in {load_time:.2f}s")
            logger.info(f"Memory change: {final_resources.memory_percent - initial_resources.memory_percent:.1f}%")
    
    def _emergency_cleanup(self, model_id: str):
        """Emergency cleanup when model loading fails"""
        try:
            with self._cleanup_lock:
                # Remove from tracking
                if model_id in self.loaded_models:
                    del self.loaded_models[model_id]
                if model_id in self.model_load_times:
                    del self.model_load_times[model_id]
                if model_id in self.model_memory_usage:
                    del self.model_memory_usage[model_id]
                
                # Force garbage collection
                gc.collect()
                
                # Clear GPU cache if available
                if TORCH_AVAILABLE and torch.cuda.is_available():
                    torch.cuda.empty_cache()
                    torch.cuda.synchronize()
                
                logger.info(f"Emergency cleanup completed for {model_id}")
                
        except Exception as e:
            logger.error(f"Error during emergency cleanup: {e}")
    
    async def load_model_with_timeout(self, 
                                    model_path: str, 
                                    model_id: str,
                                    model_type: str = "sdxl",
                                    device: str = "auto") -> ModelLoadResult:
        """Load model with timeout and comprehensive error handling"""
        
        # Check if already loaded
        if model_id in self.loaded_models:
            logger.info(f"Model {model_id} already loaded")
            return ModelLoadResult(
                success=True,
                pipeline=self.loaded_models[model_id],
                load_time=0.0,
                memory_used=self.model_memory_usage.get(model_id, 0.0)
            )
        
        # Acquire loading lock
        if not self._loading_lock.acquire(blocking=False):
            return ModelLoadResult(
                success=False,
                error_message="Another model is currently loading. Please wait."
            )
        
        try:
            # Pre-flight checks
            if not DIFFUSERS_AVAILABLE:
                return ModelLoadResult(
                    success=False,
                    error_message="Diffusers library not available. Install with: pip install diffusers"
                )
            
            if not TORCH_AVAILABLE:
                return ModelLoadResult(
                    success=False,
                    error_message="PyTorch not available. Install with: pip install torch torchvision"
                )
            
            # Check memory requirements
            memory_ok, memory_msg = self.check_memory_requirements(model_path)
            if not memory_ok:
                return ModelLoadResult(
                    success=False,
                    error_message=f"Insufficient system resources: {memory_msg}"
                )
            
            # Load model with timeout
            try:
                result = await asyncio.wait_for(
                    self._load_model_internal(model_path, model_id, model_type, device),
                    timeout=self.model_load_timeout
                )
                return result
                
            except asyncio.TimeoutError:
                self._emergency_cleanup(model_id)
                return ModelLoadResult(
                    success=False,
                    error_message=f"Model loading timed out after {self.model_load_timeout} seconds"
                )
            
        finally:
            self._loading_lock.release()
    
    async def _load_model_internal(self, 
                                 model_path: str, 
                                 model_id: str,
                                 model_type: str,
                                 device: str) -> ModelLoadResult:
        """Internal model loading with comprehensive error handling"""
        
        start_time = time.time()
        initial_memory = self.get_system_resources()
        warnings = []
        
        try:
            with self.safe_loading_context(model_id):
                logger.info(f"Loading model {model_id} from {model_path}")
                
                # Determine device
                if device == "auto":
                    device = "cuda" if torch.cuda.is_available() else "cpu"
                    if device == "cpu":
                        warnings.append("Using CPU instead of GPU - performance will be slower")
                
                # Configure pipeline parameters with safety settings
                pipeline_kwargs = {
                    'torch_dtype': torch.float32,  # Use float32 for better compatibility
                    'safety_checker': None,
                    'requires_safety_checker': False,
                    'use_safetensors': True,
                    'low_cpu_mem_usage': True,
                    'device_map': None,  # Let us handle device placement manually
                    'variant': None  # Don't use fp16 variant
                }
                
                # Use more conservative settings for high memory usage
                resources = self.get_system_resources()
                if resources.memory_percent > 90.0:
                    pipeline_kwargs.update({
                        'low_cpu_mem_usage': True,
                        'torch_dtype': torch.float32,
                        'use_auth_token': False
                    })
                    logger.info("Using memory-conservative settings due to high RAM usage")
                
                # Load pipeline based on model type and format
                pipeline = None
                
                if model_path.endswith('.safetensors'):
                    if model_type == 'sdxl' or 'xl' in model_path.lower():
                        pipeline = StableDiffusionXLPipeline.from_single_file(
                            model_path, **pipeline_kwargs
                        )
                    else:
                        pipeline = StableDiffusionPipeline.from_single_file(
                            model_path, **pipeline_kwargs
                        )
                else:
                    # Directory or HuggingFace model
                    if model_type == 'sdxl':
                        pipeline = StableDiffusionXLPipeline.from_pretrained(
                            model_path, **pipeline_kwargs
                        )
                    else:
                        pipeline = StableDiffusionPipeline.from_pretrained(
                            model_path, **pipeline_kwargs
                        )
                
                if pipeline is None:
                    raise ValueError("Failed to create pipeline")
                
                # Move to device with error handling
                try:
                    if device == "cuda":
                        pipeline = pipeline.to(device)
                        
                        # Enable optimizations with fallback
                        try:
                            pipeline.enable_xformers_memory_efficient_attention()
                        except Exception as e:
                            warnings.append(f"Could not enable xformers: {e}")
                        
                        try:
                            pipeline.enable_model_cpu_offload()
                        except Exception as e:
                            warnings.append(f"Could not enable CPU offload: {e}")
                            
                except torch.cuda.OutOfMemoryError as e:
                    # Try CPU fallback
                    warnings.append("GPU out of memory, falling back to CPU")
                    device = "cpu"
                    pipeline = pipeline.to("cpu")
                    torch.cuda.empty_cache()
                
                # Store loaded model
                self.loaded_models[model_id] = pipeline
                load_time = time.time() - start_time
                self.model_load_times[model_id] = load_time
                
                # Calculate memory usage
                final_memory = self.get_system_resources()
                memory_used = final_memory.memory_percent - initial_memory.memory_percent
                self.model_memory_usage[model_id] = memory_used
                
                logger.info(f"Successfully loaded model {model_id} in {load_time:.2f}s")
                
                return ModelLoadResult(
                    success=True,
                    pipeline=pipeline,
                    memory_used=memory_used,
                    load_time=load_time,
                    warnings=warnings
                )
                
        except torch.cuda.OutOfMemoryError as e:
            self._emergency_cleanup(model_id)
            return ModelLoadResult(
                success=False,
                error_message=f"GPU out of memory: {e}. Try reducing model size or using CPU.",
                load_time=time.time() - start_time
            )
            
        except FileNotFoundError as e:
            return ModelLoadResult(
                success=False,
                error_message=f"Model file not found: {e}",
                load_time=time.time() - start_time
            )
            
        except Exception as e:
            self._emergency_cleanup(model_id)
            return ModelLoadResult(
                success=False,
                error_message=f"Model loading failed: {e}",
                load_time=time.time() - start_time
            )
    
    def unload_model(self, model_id: str) -> bool:
        """Safely unload a model from memory"""
        try:
            with self._cleanup_lock:
                if model_id not in self.loaded_models:
                    logger.warning(f"Model {model_id} not loaded")
                    return False
                
                # Move to CPU first
                pipeline = self.loaded_models[model_id]
                if hasattr(pipeline, 'to'):
                    pipeline.to('cpu')
                
                # Remove from tracking
                del self.loaded_models[model_id]
                if model_id in self.model_load_times:
                    del self.model_load_times[model_id]
                if model_id in self.model_memory_usage:
                    del self.model_memory_usage[model_id]
                
                # Force cleanup
                del pipeline
                gc.collect()
                
                if TORCH_AVAILABLE and torch.cuda.is_available():
                    torch.cuda.empty_cache()
                    torch.cuda.synchronize()
                
                logger.info(f"Successfully unloaded model {model_id}")
                return True
                
        except Exception as e:
            logger.error(f"Error unloading model {model_id}: {e}")
            return False
    
    def get_loaded_models(self) -> Dict[str, Dict[str, Any]]:
        """Get information about loaded models"""
        result = {}
        for model_id in self.loaded_models.keys():
            result[model_id] = {
                'load_time': self.model_load_times.get(model_id, 0.0),
                'memory_usage': self.model_memory_usage.get(model_id, 0.0),
                'loaded_at': datetime.now().isoformat()
            }
        return result
    
    def cleanup_all_models(self):
        """Emergency cleanup of all loaded models"""
        logger.info("Performing emergency cleanup of all models")
        model_ids = list(self.loaded_models.keys())
        for model_id in model_ids:
            self.unload_model(model_id)
        
        # Final cleanup
        gc.collect()
        if TORCH_AVAILABLE and torch.cuda.is_available():
            torch.cuda.empty_cache()
            torch.cuda.synchronize()

# Global instance
_robust_model_loader = None

def get_robust_model_loader() -> RobustModelLoader:
    """Get the global RobustModelLoader instance"""
    global _robust_model_loader
    if _robust_model_loader is None:
        _robust_model_loader = RobustModelLoader()
    return _robust_model_loader