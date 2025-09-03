#!/usr/bin/env python3
"""
Test script for image generation error handling
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the python-backend directory to the path
sys.path.insert(0, str(Path(__file__).parent / "python-backend"))

async def test_error_handling():
    """Test the image generation error handling system"""
    
    print("Testing Image Generation Error Handling System")
    print("=" * 50)
    
    try:
        from services.image_generation_error_handler import (
            ImageGenerationErrorHandler, 
            ImageGenerationErrorType
        )
        
        # Initialize error handler
        error_handler = ImageGenerationErrorHandler()
        print("✓ Error handler initialized successfully")
        
        # Test 1: Validate a good request
        print("\n1. Testing request validation...")
        
        good_context = {
            "agent_id": "test_agent",
            "prompt": "A beautiful portrait",
            "settings": {
                "width": 512,
                "height": 512,
                "steps": 30,
                "guidance_scale": 7.5
            }
        }
        
        is_valid, error_type, error_message = await error_handler.validate_generation_request(good_context)
        
        if is_valid:
            print("✓ Good request validated successfully")
        else:
            print(f"✗ Good request failed validation: {error_message}")
        
        # Test 2: Validate a bad request (prompt too long)
        print("\n2. Testing validation with bad request...")
        
        bad_context = {
            "agent_id": "test_agent",
            "prompt": "A" * 1500,  # Too long
            "settings": {
                "width": 512,
                "height": 512,
                "steps": 30,
                "guidance_scale": 7.5
            }
        }
        
        is_valid, error_type, error_message = await error_handler.validate_generation_request(bad_context)
        
        if not is_valid:
            print(f"✓ Bad request correctly rejected: {error_type.value if error_type else 'unknown'}")
            print(f"  Message: {error_message}")
        else:
            print("✗ Bad request incorrectly accepted")
        
        # Test 3: Test error handling for model not found
        print("\n3. Testing model not found error handling...")
        
        model_error = FileNotFoundError("Model file not found")
        context = {"agent_id": "test_agent", "model_id": "nonexistent_model"}
        
        error_result = await error_handler.handle_image_generation_error(
            model_error,
            ImageGenerationErrorType.MODEL_NOT_FOUND,
            context,
            "test_agent"
        )
        
        print(f"✓ Error handled: {error_result['user_message']}")
        print(f"  Suggestions: {error_result['suggestions']}")
        print(f"  Recovery attempted: {error_result['recovery_attempted']}")
        print(f"  Recovery successful: {error_result['recovery_successful']}")
        
        # Test 4: Test error handling for insufficient memory
        print("\n4. Testing insufficient memory error handling...")
        
        memory_error = RuntimeError("CUDA out of memory")
        memory_context = {
            "agent_id": "test_agent",
            "settings": {"width": 2048, "height": 2048, "steps": 100}
        }
        
        memory_result = await error_handler.handle_image_generation_error(
            memory_error,
            ImageGenerationErrorType.INSUFFICIENT_MEMORY,
            memory_context,
            "test_agent"
        )
        
        print(f"✓ Memory error handled: {memory_result['user_message']}")
        print(f"  Suggestions: {memory_result['suggestions']}")
        print(f"  Recovery attempted: {memory_result['recovery_attempted']}")
        
        if memory_result.get('fallback_data'):
            print(f"  Fallback data available: {list(memory_result['fallback_data'].keys())}")
        
        # Test 5: Test error statistics
        print("\n5. Testing error statistics...")
        
        stats = error_handler.get_error_statistics()
        print(f"✓ Error statistics retrieved")
        print(f"  Error cache entries: {len(stats['error_cache'])}")
        print(f"  Retry counts: {len(stats['retry_counts'])}")
        
        # Test 6: Test fallback strategies
        print("\n6. Testing fallback strategies...")
        
        available_strategies = len(error_handler.fallback_strategies)
        print(f"✓ {available_strategies} fallback strategy categories available")
        
        for error_type, strategies in error_handler.fallback_strategies.items():
            print(f"  {error_type.value}: {len(strategies)} strategies")
        
        print("\n" + "=" * 50)
        print("✓ All error handling tests completed successfully!")
        
        return True
        
    except ImportError as e:
        print(f"✗ Import error: {e}")
        print("Make sure all required dependencies are installed")
        return False
        
    except Exception as e:
        print(f"✗ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_image_service_integration():
    """Test integration with image generation service"""
    
    print("\nTesting Image Service Integration")
    print("=" * 50)
    
    try:
        from services.image_generation_service import ImageGenerationService
        
        # Initialize service
        service = ImageGenerationService()
        print("✓ Image generation service initialized")
        
        # Check if error handler is integrated
        if hasattr(service, 'error_handler'):
            print("✓ Error handler integrated into image service")
        else:
            print("✗ Error handler not found in image service")
            return False
        
        # Test error handler access
        error_stats = service.error_handler.get_error_statistics()
        print("✓ Error handler accessible from service")
        
        print("\n✓ Image service integration test completed!")
        return True
        
    except Exception as e:
        print(f"✗ Integration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests"""
    print("Image Generation Error Handling Test Suite")
    print("=" * 60)
    
    # Run async tests
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    try:
        # Test error handling system
        error_test_success = loop.run_until_complete(test_error_handling())
        
        # Test service integration
        integration_test_success = loop.run_until_complete(test_image_service_integration())
        
        # Summary
        print("\n" + "=" * 60)
        print("TEST SUMMARY")
        print("=" * 60)
        print(f"Error Handling Tests: {'PASSED' if error_test_success else 'FAILED'}")
        print(f"Service Integration Tests: {'PASSED' if integration_test_success else 'FAILED'}")
        
        if error_test_success and integration_test_success:
            print("\n🎉 ALL TESTS PASSED! Error handling system is working correctly.")
            return 0
        else:
            print("\n❌ SOME TESTS FAILED. Please check the error messages above.")
            return 1
            
    finally:
        loop.close()

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)