"""
Image Generation Performance Optimizer

This service handles performance optimization for image generation including:
- Model caching and memory management
- Quality-based generation settings
- GPU acceleration and CPU fallback
- Resource monitoring and optimization
"""

import os
import gc
import psutil
import time
import asyncio
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from pathlib import Path
from enum import Enum
import threading

# GPU and ML libraries
try:
    import torch
    import torch.cuda
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    print("Warning: PyTorch not available")

try:
    from diffusers import DiffusionPipeline
    DIFFUSERS_AVAILABLE = True
except ImportError:
    DIFFUSERS_AVAILABLE = False
    print("Warning: diffusers not available")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DeviceType(Enum):
    GPU = "cuda"
    CPU = "cpu"
    MPS = "mps"  # Apple Silicon

class QualityPreset(Enum):
    DRAFT = "draft"
    STANDARD = "standard"
    HIGH = "high"
    ULTRA = "ultra"

@dataclass
class ModelCacheEntry:
    """Cache entry for a loaded model"""
    model_id: str
    pipeline: Any
    device: str
    memory_usage: int  # MB
    last_used: datetime
    load_time: float
    usage_count: int
    model_type: str
    
    def update_usage(self):
        """Update usage statistics"""
        self.last_used = datetime.now()
        self.usage_count += 1

@dataclass
class SystemResources:
    """Current system resource information"""
    gpu_available: bool
    gpu_memory_total: int  # MB
    gpu_memory_used: int   # MB
    gpu_memory_free: int   # MB
    cpu_memory_total: int  # MB
    cpu_memory_used: int   # MB
    cpu_memory_free: int   # MB
    cpu_usage_percent: float
    gpu_utilization: float

@dataclass
class OptimizationSettings:
    """Optimization settings for image generation"""
    device: DeviceType
    torch_dtype: str
    enable_attention_slicing: bool
    enable_cpu_offload: bool
    enable_xformers: bool
    enable_sequential_cpu_offload: bool
    low_vram_mode: bool
    batch_size: int
    use_fp16: bool

class ImageGenerationPerformanceOptimizer:
    """Performance optimizer for image generation"""
    
    def __init__(self, 
                 max_cache_size_mb: int = 8192,  # 8GB default cache
                 cache_cleanup_interval: int = 300,  # 5 minutes
                 memory_threshold: float = 0.85):  # 85% memory threshold
        
        self.max_cache_size_mb = max_cache_size_mb
        self.cache_cleanup_interval = cache_cleanup_interval
        self.memory_threshold = memory_threshold
        
        # Model cache
        self.model_cache: Dict[str, ModelCacheEntry] = {}
        self.cache_lock = threading.RLock()
        
        # Quality presets
        self.quality_presets = {
            QualityPreset.DRAFT: {
                'steps': 15,
                'guidance_scale': 5.0,
                'width': 512,
                'height': 512,
                'enable_attention_slicing': True,
                'use_fp16': True,
                'batch_size': 1
            },
            QualityPreset.STANDARD: {
                'steps': 30,
                'guidance_scale': 7.5,
                'width': 768,
                'height': 1024,
                'enable_attention_slicing': True,
                'use_fp16': True,
                'batch_size': 1
            },
            QualityPreset.HIGH: {
                'steps': 50,
                'guidance_scale': 9.0,
                'width': 1024,
                'height': 1024,
                'enable_attention_slicing': False,
                'use_fp16': True,
                'batch_size': 1
            },
            QualityPreset.ULTRA: {
                'steps': 80,
                'guidance_scale': 12.0,
                'width': 1024,
                'height': 1536,
                'enable_attention_slicing': False,
                'use_fp16': False,
                'batch_size': 1
            }
        }
        
        # Device optimization settings
        self.device_optimizations = {}
        
        # Performance monitoring
        self.performance_stats = {
            'cache_hits': 0,
            'cache_misses': 0,
            'models_loaded': 0,
            'models_unloaded': 0,
            'memory_cleanups': 0,
            'device_switches': 0,
            'optimization_applied': 0
        }
        
        # Initialize
        self._detect_optimal_device()
        self._setup_device_optimizations()
        
        # Start background cleanup task (only if event loop is running)
        self.cleanup_running = True
        self.cleanup_task = None
        try:
            loop = asyncio.get_running_loop()
            self.cleanup_task = asyncio.create_task(self._cache_cleanup_loop())
        except RuntimeError:
            # No event loop running, will start cleanup task later
            pass
        
        logger.info(f"Performance optimizer initialized with {max_cache_size_mb}MB cache")
    
    def _select_best_gpu(self) -> Optional[Tuple[int, Dict[str, Any]]]:
        """Select the best available GPU, prioritizing dedicated GPUs over integrated ones"""
        if not TORCH_AVAILABLE or not torch.cuda.is_available():
            return None
        
        gpu_count = torch.cuda.device_count()
        gpu_candidates = []
        
        # Enumerate all available GPUs
        for gpu_id in range(gpu_count):
            try:
                gpu_props = torch.cuda.get_device_properties(gpu_id)
                gpu_name = torch.cuda.get_device_name(gpu_id)
                gpu_memory_gb = gpu_props.total_memory / 1024**3
                
                # Skip GPUs with insufficient memory
                if gpu_memory_gb < 4.0:
                    logger.debug(f"GPU {gpu_id} ({gpu_name}) has insufficient memory ({gpu_memory_gb:.1f}GB)")
                    continue
                
                # Classify GPU type based on name patterns and memory size
                gpu_type = self._classify_gpu_type(gpu_name, gpu_memory_gb)
                
                # Calculate priority score (higher is better)
                priority_score = self._calculate_gpu_priority(gpu_type, gpu_memory_gb, gpu_props)
                
                gpu_info = {
                    'name': gpu_name,
                    'memory': gpu_memory_gb,
                    'type': gpu_type,
                    'priority_score': priority_score,
                    'compute_capability': f"{gpu_props.major}.{gpu_props.minor}",
                    'multiprocessor_count': gpu_props.multi_processor_count
                }
                
                gpu_candidates.append((gpu_id, gpu_info))
                logger.debug(f"GPU {gpu_id}: {gpu_name} ({gpu_memory_gb:.1f}GB, {gpu_type}, score: {priority_score})")
                
            except Exception as e:
                logger.warning(f"Error evaluating GPU {gpu_id}: {e}")
                continue
        
        if not gpu_candidates:
            return None
        
        # Sort by priority score (descending) and select the best one
        gpu_candidates.sort(key=lambda x: x[1]['priority_score'], reverse=True)
        best_gpu = gpu_candidates[0]
        
        # Log all candidates for transparency
        logger.info("GPU evaluation results:")
        for gpu_id, gpu_info in gpu_candidates:
            logger.info(f"  GPU {gpu_id}: {gpu_info['name']} ({gpu_info['memory']:.1f}GB, {gpu_info['type']}, score: {gpu_info['priority_score']})")
        
        return best_gpu
    
    def _classify_gpu_type(self, gpu_name: str, gpu_memory_gb: float) -> str:
        """Classify GPU as DEDICATED, INTEGRATED, or UNKNOWN based on name patterns and memory"""
        gpu_name_lower = gpu_name.lower()
        
        # Integrated GPU patterns
        integrated_patterns = [
            'intel', 'uhd', 'iris', 'hd graphics',
            'amd radeon graphics', 'vega', 'ryzen',
            'nvidia geforce mx', 'nvidia quadro m'
        ]
        
        # Check for integrated GPU patterns
        for pattern in integrated_patterns:
            if pattern in gpu_name_lower:
                return 'INTEGRATED'
        
        # Dedicated GPU patterns (high confidence)
        dedicated_patterns = [
            'rtx', 'gtx', 'titan', 'quadro rtx', 'tesla',
            'radeon rx', 'radeon pro', 'firepro'
        ]
        
        # Check for dedicated GPU patterns
        for pattern in dedicated_patterns:
            if pattern in gpu_name_lower:
                return 'DEDICATED'
        
        # Memory-based classification (heuristic)
        if gpu_memory_gb >= 8.0:
            return 'DEDICATED'  # High memory usually indicates dedicated GPU
        elif gpu_memory_gb <= 2.0:
            return 'INTEGRATED'  # Low memory usually indicates integrated GPU
        
        return 'UNKNOWN'
    
    def _calculate_gpu_priority(self, gpu_type: str, gpu_memory_gb: float, gpu_props) -> float:
        """Calculate priority score for GPU selection (higher is better)"""
        base_score = 0.0
        
        # Type-based scoring (dedicated GPUs get highest priority)
        if gpu_type == 'DEDICATED':
            base_score += 1000.0
        elif gpu_type == 'UNKNOWN':
            base_score += 500.0  # Unknown but potentially dedicated
        else:  # INTEGRATED
            base_score += 100.0  # Lowest priority
        
        # Memory-based scoring
        base_score += gpu_memory_gb * 10.0  # 10 points per GB
        
        # Compute capability scoring
        compute_score = gpu_props.major * 10 + gpu_props.minor
        base_score += compute_score
        
        # Multiprocessor count scoring
        base_score += gpu_props.multi_processor_count * 0.1
        
        return base_score
    
    def get_optimal_device(self) -> str:
        """Get the optimal device for model loading"""
        if self.optimal_device == DeviceType.GPU:
            gpu_id = getattr(self, 'selected_gpu_id', 0)
            return f"cuda:{gpu_id}"
        elif self.optimal_device == DeviceType.MPS:
            return "mps"
        else:
            return "cpu"
    
    def get_optimal_device_string(self) -> str:
        """Get the optimal device string for model loading"""
        return self.get_optimal_device()
    
    def get_device_info(self) -> Dict[str, Any]:
        """Get detailed information about the selected device"""
        device_info = {
            'device': self.get_optimal_device(),
            'device_type': self.optimal_device.value,
            'torch_available': TORCH_AVAILABLE,
            'cuda_available': torch.cuda.is_available() if TORCH_AVAILABLE else False
        }
        
        if self.optimal_device == DeviceType.GPU and TORCH_AVAILABLE and torch.cuda.is_available():
            gpu_id = getattr(self, 'selected_gpu_id', 0)
            try:
                gpu_props = torch.cuda.get_device_properties(gpu_id)
                gpu_name = torch.cuda.get_device_name(gpu_id)
                gpu_memory_gb = gpu_props.total_memory / 1024**3
                
                device_info.update({
                    'gpu_id': gpu_id,
                    'gpu_name': gpu_name,
                    'gpu_memory_gb': round(gpu_memory_gb, 1),
                    'compute_capability': f"{gpu_props.major}.{gpu_props.minor}",
                    'multiprocessor_count': gpu_props.multi_processor_count,
                    'gpu_type': self._classify_gpu_type(gpu_name, gpu_memory_gb)
                })
                
                # Add memory usage if available
                try:
                    memory_allocated = torch.cuda.memory_allocated(gpu_id) / 1024**2  # MB
                    memory_reserved = torch.cuda.memory_reserved(gpu_id) / 1024**2   # MB
                    device_info.update({
                        'memory_allocated_mb': round(memory_allocated, 1),
                        'memory_reserved_mb': round(memory_reserved, 1)
                    })
                except Exception:
                    pass
                    
            except Exception as e:
                logger.error(f"Error getting GPU info: {e}")
                device_info['gpu_error'] = str(e)
        
        return device_info
    
    def get_selected_gpu_info(self) -> Optional[Dict[str, Any]]:
        """Get information about the currently selected GPU"""
        if self.optimal_device != DeviceType.GPU or not hasattr(self, 'selected_gpu_id'):
            return None
        
        gpu_id = self.selected_gpu_id
        try:
            gpu_props = torch.cuda.get_device_properties(gpu_id)
            gpu_name = torch.cuda.get_device_name(gpu_id)
            gpu_memory_gb = gpu_props.total_memory / 1024**3
            
            return {
                'gpu_id': gpu_id,
                'name': gpu_name,
                'memory_gb': gpu_memory_gb,
                'compute_capability': f"{gpu_props.major}.{gpu_props.minor}",
                'multiprocessor_count': gpu_props.multi_processor_count,
                'device_string': f"cuda:{gpu_id}"
            }
        except Exception as e:
            logger.error(f"Error getting GPU info: {e}")
            return None
    
    def ensure_cleanup_task_running(self):
        """Ensure the cleanup task is running (start it if not already running)"""
        if self.cleanup_task is None or self.cleanup_task.done():
            try:
                loop = asyncio.get_running_loop()
                self.cleanup_task = asyncio.create_task(self._cache_cleanup_loop())
            except RuntimeError:
                # No event loop running
                pass
    
    def _detect_optimal_device(self) -> DeviceType:
        """Detect the optimal device for image generation, prioritizing dedicated GPUs"""
        if not TORCH_AVAILABLE:
            logger.warning("PyTorch not available, using CPU")
            self.optimal_device = DeviceType.CPU
            return self.optimal_device
        
        # Check for CUDA (NVIDIA GPU)
        if torch.cuda.is_available():
            gpu_count = torch.cuda.device_count()
            logger.info(f"CUDA available: {gpu_count} GPU(s) detected")
            
            # Enumerate all available GPUs and classify them
            best_gpu = self._select_best_gpu()
            
            if best_gpu is not None:
                gpu_id, gpu_info = best_gpu
                logger.info(f"Selected GPU {gpu_id}: {gpu_info['name']} ({gpu_info['memory']:.1f}GB, {gpu_info['type']})")
                
                # Set the selected GPU as the current device
                torch.cuda.set_device(gpu_id)
                self.selected_gpu_id = gpu_id
                self.optimal_device = DeviceType.GPU
                return self.optimal_device
            else:
                logger.warning("No suitable GPU found with sufficient memory (4GB+ required)")
        
        # Check for MPS (Apple Silicon)
        if hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
            logger.info("MPS (Apple Silicon) available")
            self.optimal_device = DeviceType.MPS
            return self.optimal_device
        
        # Fallback to CPU
        logger.info("Using CPU for image generation")
        self.optimal_device = DeviceType.CPU
        return self.optimal_device
    
    def _setup_device_optimizations(self):
        """Setup device-specific optimizations"""
        if self.optimal_device == DeviceType.GPU:
            # NVIDIA GPU optimizations
            gpu_id = getattr(self, 'selected_gpu_id', 0)  # Use selected GPU or fallback to 0
            gpu_memory = torch.cuda.get_device_properties(gpu_id).total_memory / 1024**3
            
            if gpu_memory >= 12:  # High-end GPU (12GB+)
                self.device_optimizations[DeviceType.GPU] = OptimizationSettings(
                    device=DeviceType.GPU,
                    torch_dtype="float16",
                    enable_attention_slicing=False,
                    enable_cpu_offload=False,
                    enable_xformers=True,
                    enable_sequential_cpu_offload=False,
                    low_vram_mode=False,
                    batch_size=2,
                    use_fp16=True
                )
            elif gpu_memory >= 8:  # Mid-range GPU (8-12GB)
                self.device_optimizations[DeviceType.GPU] = OptimizationSettings(
                    device=DeviceType.GPU,
                    torch_dtype="float16",
                    enable_attention_slicing=True,
                    enable_cpu_offload=True,
                    enable_xformers=True,
                    enable_sequential_cpu_offload=False,
                    low_vram_mode=False,
                    batch_size=1,
                    use_fp16=True
                )
            else:  # Low VRAM GPU (4-8GB)
                self.device_optimizations[DeviceType.GPU] = OptimizationSettings(
                    device=DeviceType.GPU,
                    torch_dtype="float16",
                    enable_attention_slicing=True,
                    enable_cpu_offload=True,
                    enable_xformers=True,
                    enable_sequential_cpu_offload=True,
                    low_vram_mode=True,
                    batch_size=1,
                    use_fp16=True
                )
        
        elif self.optimal_device == DeviceType.MPS:
            # Apple Silicon optimizations
            self.device_optimizations[DeviceType.MPS] = OptimizationSettings(
                device=DeviceType.MPS,
                torch_dtype="float16",
                enable_attention_slicing=True,
                enable_cpu_offload=False,
                enable_xformers=False,  # Not supported on MPS
                enable_sequential_cpu_offload=False,
                low_vram_mode=False,
                batch_size=1,
                use_fp16=True
            )
        
        else:
            # CPU optimizations
            self.device_optimizations[DeviceType.CPU] = OptimizationSettings(
                device=DeviceType.CPU,
                torch_dtype="float32",
                enable_attention_slicing=True,
                enable_cpu_offload=False,
                enable_xformers=False,
                enable_sequential_cpu_offload=False,
                low_vram_mode=False,
                batch_size=1,
                use_fp16=False
            )
    
    def get_system_resources(self) -> SystemResources:
        """Get current system resource information"""
        # CPU memory
        cpu_memory = psutil.virtual_memory()
        cpu_memory_total = cpu_memory.total // 1024**2  # MB
        cpu_memory_used = cpu_memory.used // 1024**2
        cpu_memory_free = cpu_memory.available // 1024**2
        cpu_usage = psutil.cpu_percent(interval=1)
        
        # GPU memory
        gpu_available = False
        gpu_memory_total = 0
        gpu_memory_used = 0
        gpu_memory_free = 0
        gpu_utilization = 0.0
        
        if TORCH_AVAILABLE and torch.cuda.is_available():
            gpu_available = True
            gpu_id = getattr(self, 'selected_gpu_id', 0)  # Use selected GPU or fallback to 0
            gpu_memory_total = torch.cuda.get_device_properties(gpu_id).total_memory // 1024**2
            gpu_memory_used = torch.cuda.memory_allocated(gpu_id) // 1024**2
            gpu_memory_free = gpu_memory_total - gpu_memory_used
            
            # Try to get GPU utilization (requires nvidia-ml-py)
            try:
                import pynvml
                pynvml.nvmlInit()
                handle = pynvml.nvmlDeviceGetHandleByIndex(gpu_id)
                utilization = pynvml.nvmlDeviceGetUtilizationRates(handle)
                gpu_utilization = utilization.gpu
            except ImportError:
                gpu_utilization = 0.0
        
        return SystemResources(
            gpu_available=gpu_available,
            gpu_memory_total=gpu_memory_total,
            gpu_memory_used=gpu_memory_used,
            gpu_memory_free=gpu_memory_free,
            cpu_memory_total=cpu_memory_total,
            cpu_memory_used=cpu_memory_used,
            cpu_memory_free=cpu_memory_free,
            cpu_usage_percent=cpu_usage,
            gpu_utilization=gpu_utilization
        )
    
    def get_cached_model(self, model_id: str) -> Optional[Any]:
        """Get a model from cache if available"""
        with self.cache_lock:
            if model_id in self.model_cache:
                entry = self.model_cache[model_id]
                entry.update_usage()
                self.performance_stats['cache_hits'] += 1
                logger.debug(f"Cache hit for model {model_id}")
                return entry.pipeline
            else:
                self.performance_stats['cache_misses'] += 1
                logger.debug(f"Cache miss for model {model_id}")
                return None
    
    def cache_model(self, model_id: str, pipeline: Any, model_type: str, load_time: float) -> bool:
        """Cache a loaded model"""
        if not TORCH_AVAILABLE:
            return False
        
        with self.cache_lock:
            # Estimate memory usage
            memory_usage = self._estimate_model_memory(pipeline)
            
            # Check if we have space in cache
            current_cache_size = sum(entry.memory_usage for entry in self.model_cache.values())
            
            if current_cache_size + memory_usage > self.max_cache_size_mb:
                # Try to free up space
                freed_space = self._free_cache_space(memory_usage)
                if freed_space < memory_usage:
                    logger.warning(f"Cannot cache model {model_id}: insufficient cache space")
                    return False
            
            # Create cache entry
            entry = ModelCacheEntry(
                model_id=model_id,
                pipeline=pipeline,
                device=str(pipeline.device) if hasattr(pipeline, 'device') else 'unknown',
                memory_usage=memory_usage,
                last_used=datetime.now(),
                load_time=load_time,
                usage_count=1,
                model_type=model_type
            )
            
            self.model_cache[model_id] = entry
            self.performance_stats['models_loaded'] += 1
            
            logger.info(f"Cached model {model_id} ({memory_usage}MB)")
            return True
    
    def _estimate_model_memory(self, pipeline: Any) -> int:
        """Estimate memory usage of a model in MB"""
        if not hasattr(pipeline, 'unet'):
            return 2048  # Default estimate
        
        try:
            # Count parameters
            total_params = 0
            for component_name in ['unet', 'vae', 'text_encoder', 'text_encoder_2']:
                if hasattr(pipeline, component_name):
                    component = getattr(pipeline, component_name)
                    if hasattr(component, 'parameters'):
                        params = sum(p.numel() for p in component.parameters())
                        total_params += params
            
            # Estimate memory (parameters * 4 bytes for float32, * 2 for float16)
            dtype_multiplier = 2 if hasattr(pipeline, 'dtype') and pipeline.dtype == torch.float16 else 4
            estimated_mb = (total_params * dtype_multiplier) // 1024**2
            
            # Add overhead for activations and buffers
            estimated_mb = int(estimated_mb * 1.5)
            
            return max(estimated_mb, 1024)  # Minimum 1GB
            
        except Exception as e:
            logger.warning(f"Could not estimate model memory: {e}")
            return 2048  # Default fallback
    
    def _free_cache_space(self, required_mb: int) -> int:
        """Free up cache space by removing least recently used models"""
        freed_space = 0
        
        # Sort by last used time (oldest first)
        sorted_entries = sorted(
            self.model_cache.items(),
            key=lambda x: x[1].last_used
        )
        
        for model_id, entry in sorted_entries:
            if freed_space >= required_mb:
                break
            
            # Remove from cache
            del self.model_cache[model_id]
            freed_space += entry.memory_usage
            self.performance_stats['models_unloaded'] += 1
            
            logger.info(f"Evicted model {model_id} from cache ({entry.memory_usage}MB)")
            
            # Clean up GPU memory if applicable
            if TORCH_AVAILABLE and torch.cuda.is_available():
                torch.cuda.empty_cache()
        
        return freed_space
    
    def optimize_pipeline(self, pipeline: Any, quality: QualityPreset, force_device: Optional[DeviceType] = None) -> Any:
        """Apply optimizations to a pipeline based on quality and device"""
        if not DIFFUSERS_AVAILABLE or not TORCH_AVAILABLE:
            return pipeline
        
        device = force_device or self.optimal_device
        optimization_settings = self.device_optimizations.get(device)
        
        if not optimization_settings:
            logger.warning(f"No optimization settings for device {device}")
            return pipeline
        
        try:
            logger.info(f"Applying {quality.value} optimizations for {device.value}")
            
            # Move to device
            if device == DeviceType.GPU:
                pipeline = pipeline.to("cuda")
            elif device == DeviceType.MPS:
                pipeline = pipeline.to("mps")
            else:
                pipeline = pipeline.to("cpu")
            
            # Apply memory optimizations
            if optimization_settings.enable_attention_slicing:
                try:
                    pipeline.enable_attention_slicing()
                    logger.debug("Enabled attention slicing")
                except Exception as e:
                    logger.warning(f"Could not enable attention slicing: {e}")
            
            if optimization_settings.enable_xformers and device == DeviceType.GPU:
                try:
                    pipeline.enable_xformers_memory_efficient_attention()
                    logger.debug("Enabled xformers memory efficient attention")
                except Exception as e:
                    logger.warning(f"Could not enable xformers: {e}")
            
            if optimization_settings.enable_cpu_offload:
                try:
                    pipeline.enable_model_cpu_offload()
                    logger.debug("Enabled model CPU offload")
                except Exception as e:
                    logger.warning(f"Could not enable CPU offload: {e}")
            
            if optimization_settings.enable_sequential_cpu_offload:
                try:
                    pipeline.enable_sequential_cpu_offload()
                    logger.debug("Enabled sequential CPU offload")
                except Exception as e:
                    logger.warning(f"Could not enable sequential CPU offload: {e}")
            
            # Set dtype
            if optimization_settings.use_fp16 and device != DeviceType.CPU:
                try:
                    pipeline = pipeline.to(torch.float16)
                    logger.debug("Set pipeline to float16")
                except Exception as e:
                    logger.warning(f"Could not set float16: {e}")
            
            self.performance_stats['optimization_applied'] += 1
            logger.info(f"Successfully optimized pipeline for {device.value}")
            
            return pipeline
            
        except Exception as e:
            logger.error(f"Error optimizing pipeline: {e}")
            return pipeline
    
    def get_quality_settings(self, quality: QualityPreset, custom_overrides: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Get generation settings for a quality preset"""
        settings = self.quality_presets[quality].copy()
        
        # Apply device-specific adjustments
        device_settings = self.device_optimizations.get(self.optimal_device)
        if device_settings:
            if device_settings.low_vram_mode:
                # Reduce settings for low VRAM
                settings['width'] = min(settings['width'], 768)
                settings['height'] = min(settings['height'], 768)
                settings['steps'] = min(settings['steps'], 30)
            
            settings['batch_size'] = device_settings.batch_size
        
        # Apply custom overrides
        if custom_overrides:
            settings.update(custom_overrides)
        
        return settings
    
    def should_use_cpu_fallback(self) -> bool:
        """Determine if we should fallback to CPU generation"""
        if self.optimal_device == DeviceType.CPU:
            return True
        
        resources = self.get_system_resources()
        
        # Check GPU memory usage
        if resources.gpu_available:
            memory_usage_ratio = resources.gpu_memory_used / resources.gpu_memory_total
            if memory_usage_ratio > self.memory_threshold:
                logger.warning(f"GPU memory usage high ({memory_usage_ratio:.1%}), considering CPU fallback")
                return True
            
            # Check GPU utilization
            if resources.gpu_utilization > 90:
                logger.warning(f"GPU utilization high ({resources.gpu_utilization}%), considering CPU fallback")
                return True
        
        return False
    
    def cleanup_memory(self, force: bool = False):
        """Clean up memory and cache"""
        logger.info("Performing memory cleanup")
        
        # Python garbage collection
        gc.collect()
        
        # PyTorch GPU memory cleanup
        if TORCH_AVAILABLE and torch.cuda.is_available():
            torch.cuda.empty_cache()
            torch.cuda.synchronize()
        
        # Cache cleanup if forced or over threshold
        with self.cache_lock:
            current_cache_size = sum(entry.memory_usage for entry in self.model_cache.values())
            cache_usage_ratio = current_cache_size / self.max_cache_size_mb
            
            if force or cache_usage_ratio > 0.8:
                # Remove models not used in the last hour
                cutoff_time = datetime.now() - timedelta(hours=1)
                models_to_remove = []
                
                for model_id, entry in self.model_cache.items():
                    if entry.last_used < cutoff_time:
                        models_to_remove.append(model_id)
                
                for model_id in models_to_remove:
                    del self.model_cache[model_id]
                    self.performance_stats['models_unloaded'] += 1
                
                if models_to_remove:
                    logger.info(f"Removed {len(models_to_remove)} unused models from cache")
        
        self.performance_stats['memory_cleanups'] += 1
    
    async def _cache_cleanup_loop(self):
        """Background task for periodic cache cleanup"""
        logger.info("Cache cleanup loop started")
        
        while self.cleanup_running:
            try:
                await asyncio.sleep(self.cache_cleanup_interval)
                
                # Check if cleanup is needed
                resources = self.get_system_resources()
                
                # Cleanup if memory usage is high
                if resources.gpu_available:
                    gpu_usage_ratio = resources.gpu_memory_used / resources.gpu_memory_total
                    if gpu_usage_ratio > self.memory_threshold:
                        self.cleanup_memory(force=True)
                
                cpu_usage_ratio = resources.cpu_memory_used / resources.cpu_memory_total
                if cpu_usage_ratio > self.memory_threshold:
                    self.cleanup_memory(force=True)
                
                # Regular cleanup
                self.cleanup_memory(force=False)
                
            except asyncio.CancelledError:
                logger.info("Cache cleanup loop cancelled")
                break
            except Exception as e:
                logger.error(f"Error in cache cleanup loop: {e}")
        
        logger.info("Cache cleanup loop stopped")
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get performance statistics"""
        with self.cache_lock:
            cache_size = sum(entry.memory_usage for entry in self.model_cache.values())
            cache_count = len(self.model_cache)
        
        resources = self.get_system_resources()
        
        return {
            'cache_stats': {
                'cached_models': cache_count,
                'cache_size_mb': cache_size,
                'max_cache_size_mb': self.max_cache_size_mb,
                'cache_usage_ratio': cache_size / self.max_cache_size_mb,
                'cache_hits': self.performance_stats['cache_hits'],
                'cache_misses': self.performance_stats['cache_misses'],
                'hit_ratio': self.performance_stats['cache_hits'] / max(1, self.performance_stats['cache_hits'] + self.performance_stats['cache_misses'])
            },
            'device_info': {
                'optimal_device': self.optimal_device.value,
                'gpu_available': resources.gpu_available,
                'gpu_memory_total_mb': resources.gpu_memory_total,
                'gpu_memory_used_mb': resources.gpu_memory_used,
                'gpu_memory_free_mb': resources.gpu_memory_free,
                'gpu_utilization_percent': resources.gpu_utilization
            },
            'system_resources': {
                'cpu_memory_total_mb': resources.cpu_memory_total,
                'cpu_memory_used_mb': resources.cpu_memory_used,
                'cpu_memory_free_mb': resources.cpu_memory_free,
                'cpu_usage_percent': resources.cpu_usage_percent
            },
            'performance_counters': self.performance_stats.copy()
        }
    
    def shutdown(self):
        """Shutdown the performance optimizer"""
        logger.info("Shutting down performance optimizer")
        
        self.cleanup_running = False
        
        if hasattr(self, 'cleanup_task'):
            self.cleanup_task.cancel()
        
        # Clear cache
        with self.cache_lock:
            self.model_cache.clear()
        
        # Final memory cleanup
        self.cleanup_memory(force=True)

# Global instance
_performance_optimizer: Optional[ImageGenerationPerformanceOptimizer] = None

def get_performance_optimizer() -> ImageGenerationPerformanceOptimizer:
    """Get the global performance optimizer instance"""
    global _performance_optimizer
    
    if _performance_optimizer is None:
        _performance_optimizer = ImageGenerationPerformanceOptimizer()
    
    return _performance_optimizer

def shutdown_performance_optimizer():
    """Shutdown the global performance optimizer"""
    global _performance_optimizer
    
    if _performance_optimizer is not None:
        _performance_optimizer.shutdown()
        _performance_optimizer = None