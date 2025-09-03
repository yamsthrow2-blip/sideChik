"""
Performance optimization API routes for image generation
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Dict, Any, Optional
import logging

from services.image_generation_service import get_image_generation_service
from services.image_generation_performance_optimizer import get_performance_optimizer

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/performance", tags=["performance"])

@router.get("/stats")
async def get_performance_stats() -> Dict[str, Any]:
    """Get comprehensive performance statistics"""
    try:
        image_service = get_image_generation_service()
        return image_service.get_performance_stats()
    except Exception as e:
        logger.error(f"Error getting performance stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/system-resources")
async def get_system_resources() -> Dict[str, Any]:
    """Get current system resource information"""
    try:
        performance_optimizer = get_performance_optimizer()
        resources = performance_optimizer.get_system_resources()
        
        return {
            'gpu': {
                'available': resources.gpu_available,
                'memory_total_mb': resources.gpu_memory_total,
                'memory_used_mb': resources.gpu_memory_used,
                'memory_free_mb': resources.gpu_memory_free,
                'utilization_percent': resources.gpu_utilization
            },
            'cpu': {
                'memory_total_mb': resources.cpu_memory_total,
                'memory_used_mb': resources.cpu_memory_used,
                'memory_free_mb': resources.cpu_memory_free,
                'usage_percent': resources.cpu_usage_percent
            }
        }
    except Exception as e:
        logger.error(f"Error getting system resources: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/quality-optimization/{quality}")
async def get_quality_optimization(quality: str) -> Dict[str, Any]:
    """Get optimization recommendations for a specific quality level"""
    try:
        image_service = get_image_generation_service()
        return image_service.optimize_for_quality(quality)
    except Exception as e:
        logger.error(f"Error getting quality optimization for {quality}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/cleanup-cache")
async def cleanup_performance_cache(force: bool = Query(False, description="Force cleanup even if not needed")) -> Dict[str, Any]:
    """Clean up performance cache to free memory"""
    try:
        image_service = get_image_generation_service()
        return image_service.cleanup_performance_cache(force=force)
    except Exception as e:
        logger.error(f"Error cleaning up performance cache: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/cache-info")
async def get_cache_info() -> Dict[str, Any]:
    """Get information about the model cache"""
    try:
        performance_optimizer = get_performance_optimizer()
        stats = performance_optimizer.get_performance_stats()
        
        return {
            'cache_stats': stats['cache_stats'],
            'device_info': stats['device_info']
        }
    except Exception as e:
        logger.error(f"Error getting cache info: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/quality-presets")
async def get_quality_presets() -> Dict[str, Any]:
    """Get available quality presets and their settings"""
    try:
        performance_optimizer = get_performance_optimizer()
        
        presets = {}
        from services.image_generation_performance_optimizer import QualityPreset
        
        for preset in QualityPreset:
            settings = performance_optimizer.get_quality_settings(preset)
            presets[preset.value] = settings
        
        return {
            'presets': presets,
            'optimal_device': performance_optimizer.optimal_device.value
        }
    except Exception as e:
        logger.error(f"Error getting quality presets: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/memory-usage")
async def get_memory_usage() -> Dict[str, Any]:
    """Get detailed memory usage information"""
    try:
        performance_optimizer = get_performance_optimizer()
        resources = performance_optimizer.get_system_resources()
        stats = performance_optimizer.get_performance_stats()
        
        # Calculate memory usage ratios
        gpu_usage_ratio = resources.gpu_memory_used / resources.gpu_memory_total if resources.gpu_memory_total > 0 else 0
        cpu_usage_ratio = resources.cpu_memory_used / resources.cpu_memory_total if resources.cpu_memory_total > 0 else 0
        cache_usage_ratio = stats['cache_stats']['cache_usage_ratio']
        
        return {
            'gpu_memory': {
                'total_mb': resources.gpu_memory_total,
                'used_mb': resources.gpu_memory_used,
                'free_mb': resources.gpu_memory_free,
                'usage_ratio': gpu_usage_ratio,
                'available': resources.gpu_available
            },
            'cpu_memory': {
                'total_mb': resources.cpu_memory_total,
                'used_mb': resources.cpu_memory_used,
                'free_mb': resources.cpu_memory_free,
                'usage_ratio': cpu_usage_ratio
            },
            'model_cache': {
                'cached_models': stats['cache_stats']['cached_models'],
                'cache_size_mb': stats['cache_stats']['cache_size_mb'],
                'max_cache_size_mb': performance_optimizer.max_cache_size_mb,
                'usage_ratio': cache_usage_ratio
            },
            'recommendations': self._get_memory_recommendations(gpu_usage_ratio, cpu_usage_ratio, cache_usage_ratio)
        }
    except Exception as e:
        logger.error(f"Error getting memory usage: {e}")
        raise HTTPException(status_code=500, detail=str(e))

def _get_memory_recommendations(gpu_ratio: float, cpu_ratio: float, cache_ratio: float) -> list:
    """Get memory usage recommendations"""
    recommendations = []
    
    if gpu_ratio > 0.9:
        recommendations.append("GPU memory usage is very high. Consider reducing image resolution or quality.")
    elif gpu_ratio > 0.8:
        recommendations.append("GPU memory usage is high. Monitor for potential out-of-memory errors.")
    
    if cpu_ratio > 0.9:
        recommendations.append("System memory usage is very high. Consider closing other applications.")
    elif cpu_ratio > 0.8:
        recommendations.append("System memory usage is high. Performance may be impacted.")
    
    if cache_ratio > 0.9:
        recommendations.append("Model cache is nearly full. Consider cleaning up unused models.")
    elif cache_ratio > 0.8:
        recommendations.append("Model cache usage is high. Automatic cleanup may occur soon.")
    
    if not recommendations:
        recommendations.append("Memory usage is within normal ranges.")
    
    return recommendations

@router.post("/optimize-pipeline")
async def optimize_pipeline(quality: str = Query("standard", description="Quality preset to optimize for")) -> Dict[str, Any]:
    """Optimize the current pipeline for a specific quality level"""
    try:
        performance_optimizer = get_performance_optimizer()
        
        # Validate quality preset
        from services.image_generation_performance_optimizer import QualityPreset
        try:
            quality_preset = QualityPreset(quality.lower())
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid quality preset: {quality}")
        
        # Get current system resources
        resources = performance_optimizer.get_system_resources()
        
        # Get optimization settings
        settings = performance_optimizer.get_quality_settings(quality_preset)
        
        # Check if optimization is recommended
        should_use_cpu = performance_optimizer.should_use_cpu_fallback()
        
        return {
            'quality': quality,
            'optimization_applied': True,
            'settings': settings,
            'device_recommendation': 'cpu' if should_use_cpu else performance_optimizer.optimal_device.value,
            'system_resources': {
                'gpu_memory_free_mb': resources.gpu_memory_free,
                'cpu_memory_free_mb': resources.cpu_memory_free,
                'gpu_utilization': resources.gpu_utilization
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error optimizing pipeline: {e}")
        raise HTTPException(status_code=500, detail=str(e))