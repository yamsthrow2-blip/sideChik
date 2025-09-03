#!/usr/bin/env python3
"""
Test script for image generation performance optimization
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the backend directory to the path
sys.path.append(str(Path(__file__).parent / "python-backend"))

async def test_performance_optimizer():
    """Test the performance optimizer functionality"""
    print("Testing Image Generation Performance Optimizer...")
    
    try:
        from services.image_generation_performance_optimizer import (
            get_performance_optimizer,
            QualityPreset,
            DeviceType
        )
        
        # Get performance optimizer instance
        optimizer = get_performance_optimizer()
        print(f"✓ Performance optimizer initialized")
        print(f"  Optimal device: {optimizer.optimal_device.value}")
        
        # Test system resource detection
        resources = optimizer.get_system_resources()
        print(f"✓ System resources detected:")
        print(f"  GPU available: {resources.gpu_available}")
        if resources.gpu_available:
            print(f"  GPU memory: {resources.gpu_memory_used}MB / {resources.gpu_memory_total}MB")
            print(f"  GPU utilization: {resources.gpu_utilization}%")
        print(f"  CPU memory: {resources.cpu_memory_used}MB / {resources.cpu_memory_total}MB")
        print(f"  CPU usage: {resources.cpu_usage_percent}%")
        
        # Test quality presets
        print(f"✓ Testing quality presets:")
        for quality in QualityPreset:
            settings = optimizer.get_quality_settings(quality)
            print(f"  {quality.value}: {settings['steps']} steps, {settings['width']}x{settings['height']}")
        
        # Test CPU fallback detection
        should_fallback = optimizer.should_use_cpu_fallback()
        print(f"✓ CPU fallback recommended: {should_fallback}")
        
        # Test performance statistics
        stats = optimizer.get_performance_stats()
        print(f"✓ Performance statistics:")
        print(f"  Cache hits: {stats['cache_stats']['cache_hits']}")
        print(f"  Cache misses: {stats['cache_stats']['cache_misses']}")
        print(f"  Cached models: {stats['cache_stats']['cached_models']}")
        print(f"  Cache size: {stats['cache_stats']['cache_size_mb']}MB")
        
        print("✓ Performance optimizer tests completed successfully!")
        return True
        
    except Exception as e:
        print(f"✗ Performance optimizer test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_image_service_integration():
    """Test integration with image generation service"""
    print("\nTesting Image Service Integration...")
    
    try:
        from services.image_generation_service import get_image_generation_service
        
        # Get image service instance
        service = get_image_generation_service()
        print(f"✓ Image generation service initialized")
        
        # Test performance stats
        stats = service.get_performance_stats()
        print(f"✓ Performance stats retrieved:")
        print(f"  Loaded pipelines: {stats.get('loaded_pipelines', 0)}")
        print(f"  Current pipeline: {stats.get('current_pipeline', 'None')}")
        
        # Test quality optimization
        quality_info = service.optimize_for_quality("standard")
        print(f"✓ Quality optimization for 'standard':")
        print(f"  Settings: {quality_info['settings']}")
        print(f"  Would use CPU fallback: {quality_info['would_use_cpu_fallback']}")
        print(f"  Recommendations: {len(quality_info['recommendations'])} items")
        
        # Test cache cleanup
        cleanup_result = service.cleanup_performance_cache(force=False)
        print(f"✓ Cache cleanup completed:")
        print(f"  Memory freed: {cleanup_result['memory_freed_mb']}MB")
        
        print("✓ Image service integration tests completed successfully!")
        return True
        
    except Exception as e:
        print(f"✗ Image service integration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_local_model_manager_integration():
    """Test integration with local model manager"""
    print("\nTesting Local Model Manager Integration...")
    
    try:
        from services.local_model_manager import get_local_model_manager
        
        # Get local model manager instance
        manager = get_local_model_manager()
        print(f"✓ Local model manager initialized")
        
        # Test model detection
        detected_models = await manager.detect_models()
        print(f"✓ Model detection completed:")
        print(f"  Found {len(detected_models)} models")
        
        for model in detected_models[:3]:  # Show first 3 models
            print(f"  - {model.name} ({model.format}, {model.size // 1024**2}MB)")
            print(f"    Type: {model.model_type}, NSFW: {model.nsfw_capable}")
            print(f"    Validated: {model.validated}")
        
        print("✓ Local model manager integration tests completed successfully!")
        return True
        
    except Exception as e:
        print(f"✗ Local model manager integration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_api_endpoints():
    """Test performance API endpoints"""
    print("\nTesting Performance API Endpoints...")
    
    try:
        # Import the router to test endpoint definitions
        from api.routes.performance import router
        
        print(f"✓ Performance API router loaded")
        print(f"  Routes defined: {len(router.routes)}")
        
        # List available endpoints
        endpoints = []
        for route in router.routes:
            if hasattr(route, 'path') and hasattr(route, 'methods'):
                for method in route.methods:
                    endpoints.append(f"{method} {route.path}")
        
        print(f"✓ Available endpoints:")
        for endpoint in endpoints:
            print(f"  - {endpoint}")
        
        print("✓ Performance API endpoint tests completed successfully!")
        return True
        
    except Exception as e:
        print(f"✗ Performance API endpoint test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Run all performance optimization tests"""
    print("=" * 60)
    print("IMAGE GENERATION PERFORMANCE OPTIMIZATION TESTS")
    print("=" * 60)
    
    tests = [
        test_performance_optimizer,
        test_image_service_integration,
        test_local_model_manager_integration,
        test_api_endpoints
    ]
    
    results = []
    for test in tests:
        result = await test()
        results.append(result)
    
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    passed = sum(results)
    total = len(results)
    
    print(f"Tests passed: {passed}/{total}")
    
    if passed == total:
        print("✓ All performance optimization tests passed!")
        return 0
    else:
        print(f"✗ {total - passed} test(s) failed!")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)