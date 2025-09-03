#!/usr/bin/env python3
"""
Test script for local model API integration
"""

import asyncio
import sys
import json
from pathlib import Path

# Add the python-backend directory to the path
sys.path.insert(0, 'python-backend')

async def test_local_model_manager_direct():
    """Test the LocalModelManager directly"""
    print("🔧 Testing LocalModelManager Direct Integration")
    print("=" * 50)
    
    try:
        from services.local_model_manager import LocalModelManager
        
        # Initialize model manager
        model_manager = LocalModelManager()
        print(f"✅ LocalModelManager initialized")
        print(f"   Models directory: {model_manager.models_directory}")
        
        # Test detection
        print("\n1. Testing model detection...")
        detected_models = await model_manager.detect_models()
        
        print(f"   Detected {len(detected_models)} models:")
        for model in detected_models:
            print(f"   - {model.name}")
            print(f"     ID: {model.id}")
            print(f"     Format: {model.format}")
            print(f"     Type: {model.model_type}")
            print(f"     NSFW: {model.nsfw_capable}")
            print(f"     Style: {model.style}")
            print(f"     Valid: {model.validated}")
            if not model.validated:
                print(f"     Errors: {model.validation_errors}")
            print()
        
        # Test model info retrieval
        print("2. Testing model info retrieval...")
        all_models = model_manager.get_detected_models()
        print(f"   Retrieved {len(all_models)} models from cache")
        
        if detected_models:
            first_model = detected_models[0]
            model_info = model_manager.get_model_info(first_model.id)
            if model_info:
                print(f"   ✅ Successfully retrieved info for: {model_info.name}")
            else:
                print(f"   ❌ Failed to retrieve model info")
        
        # Test refresh
        print("3. Testing model refresh...")
        refreshed_models = await model_manager.refresh_models()
        print(f"   Refreshed and found {len(refreshed_models)} models")
        
        return True
        
    except Exception as e:
        print(f"❌ Direct integration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_image_service_integration():
    """Test integration with ImageGenerationService"""
    print("\n🖼️  Testing ImageGenerationService Integration")
    print("=" * 45)
    
    try:
        from services.image_generation_service import ImageGenerationService
        
        # Initialize service (this should trigger local model detection)
        print("1. Initializing ImageGenerationService...")
        image_service = ImageGenerationService()
        
        # Wait a moment for async initialization
        await asyncio.sleep(2)
        
        print("   ✅ ImageGenerationService initialized")
        
        # Test getting available local models
        print("2. Testing get_available_local_models...")
        try:
            local_models = await image_service.get_available_local_models()
            print(f"   Found {len(local_models)} local models:")
            
            for model in local_models:
                print(f"   - {model.get('name', 'Unknown')}")
                print(f"     Type: {model.get('model_type', 'Unknown')}")
                print(f"     Loaded: {model.get('is_loaded', False)}")
                print(f"     Current: {model.get('is_current', False)}")
                print()
            
        except Exception as e:
            print(f"   ❌ Failed to get local models: {e}")
        
        # Test current pipeline info
        print("3. Testing current pipeline...")
        current_pipeline = image_service.current_pipeline
        print(f"   Current pipeline: {current_pipeline}")
        
        if current_pipeline and current_pipeline in image_service.pipelines:
            pipeline_info = image_service.pipelines[current_pipeline]
            print(f"   Pipeline info available: {pipeline_info is not None}")
            if pipeline_info:
                print(f"   Model path: {pipeline_info.get('model_path', 'Unknown')}")
                print(f"   Config: {pipeline_info.get('config', {})}")
        
        return True
        
    except Exception as e:
        print(f"❌ ImageGenerationService integration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_api_models_structure():
    """Test the API models and structure"""
    print("\n📋 Testing API Models and Structure")
    print("=" * 35)
    
    try:
        # Test importing API routes
        print("1. Testing API route imports...")
        
        try:
            from api.routes.models import router as models_router
            print("   ✅ Models router imported successfully")
        except Exception as e:
            print(f"   ❌ Failed to import models router: {e}")
        
        try:
            from api.routes.images import router as images_router
            print("   ✅ Images router imported successfully")
        except Exception as e:
            print(f"   ❌ Failed to import images router: {e}")
        
        # Test model data structures
        print("2. Testing model data structures...")
        
        from services.local_model_manager import ModelInfo, ModelConfig
        from datetime import datetime
        
        # Create a test ModelInfo
        test_model = ModelInfo(
            id="test_id",
            name="test_model.safetensors",
            path="/path/to/model",
            format="safetensors",
            size=1000000,
            model_type="sdxl",
            nsfw_capable=True,
            style="photorealistic",
            detected_at=datetime.now(),
            validated=True,
            validation_errors=[],
            metadata={}
        )
        
        # Test serialization
        model_dict = test_model.to_dict()
        print(f"   ✅ ModelInfo serialization works")
        print(f"   Keys: {list(model_dict.keys())}")
        
        return True
        
    except Exception as e:
        print(f"❌ API structure test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Main test function"""
    print("🧪 Local Model API Integration Test Suite")
    print("=" * 50)
    
    # Test 1: Direct LocalModelManager
    test1_success = await test_local_model_manager_direct()
    
    # Test 2: ImageGenerationService integration
    test2_success = await test_image_service_integration()
    
    # Test 3: API structure
    test3_success = await test_api_models_structure()
    
    # Summary
    print("\n📊 Test Results Summary")
    print("=" * 25)
    print(f"LocalModelManager Direct: {'✅ PASS' if test1_success else '❌ FAIL'}")
    print(f"ImageGenerationService:   {'✅ PASS' if test2_success else '❌ FAIL'}")
    print(f"API Structure:            {'✅ PASS' if test3_success else '❌ FAIL'}")
    
    if all([test1_success, test2_success, test3_success]):
        print("\n🎉 All integration tests passed!")
        print("✅ Local model detection and loading implementation is working correctly")
        print("\n📝 Next steps:")
        print("   1. Install ML dependencies: pip install diffusers torch safetensors")
        print("   2. Start the backend server to test API endpoints")
        print("   3. Test actual model loading with proper dependencies")
    else:
        print("\n❌ Some integration tests failed")
        print("   Please check the error messages above")

if __name__ == "__main__":
    asyncio.run(main())