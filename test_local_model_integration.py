#!/usr/bin/env python3
"""
Test script for local model integration in image generation service
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the python-backend directory to the path
sys.path.insert(0, str(Path(__file__).parent / "python-backend"))

async def test_local_model_integration():
    """Test the local model integration functionality"""
    
    print("Testing Local Model Integration...")
    print("=" * 50)
    
    try:
        # Import services
        from services.local_model_manager import get_local_model_manager
        from services.image_generation_service import ImageGenerationService
        
        # Test 1: Local Model Manager
        print("\n1. Testing Local Model Manager...")
        model_manager = get_local_model_manager()
        print(f"   Models directory: {model_manager.models_directory}")
        
        # Detect models
        detected_models = await model_manager.detect_models()
        print(f"   Detected {len(detected_models)} models")
        
        for model in detected_models:
            print(f"   - {model.name} ({model.format}, {model.model_type})")
            print(f"     NSFW: {model.nsfw_capable}, Style: {model.style}, Valid: {model.validated}")
            if model.validation_errors:
                print(f"     Errors: {model.validation_errors}")
        
        # Test 2: Image Generation Service Integration
        print("\n2. Testing Image Generation Service Integration...")
        image_service = ImageGenerationService()
        
        # Wait a moment for initialization
        await asyncio.sleep(2)
        
        # Get available local models
        available_models = await image_service.get_available_local_models()
        print(f"   Available models in service: {len(available_models)}")
        
        # Test optimal model selection
        print("\n3. Testing Optimal Model Selection...")
        
        test_cases = [
            ("general", "photorealistic", False),
            ("portrait", "photorealistic", False),
            ("artistic", "artistic", False),
            ("general", "photorealistic", True),  # NSFW
        ]
        
        for content_type, style, nsfw in test_cases:
            print(f"   Testing: content_type={content_type}, style={style}, nsfw={nsfw}")
            optimal_model = await image_service.select_optimal_model(content_type, style, nsfw)
            
            if optimal_model:
                print(f"   -> Selected: {optimal_model}")
                
                # Get model capabilities
                capabilities = image_service.get_model_capabilities(optimal_model)
                if capabilities:
                    print(f"      Capabilities: {capabilities.get('name', 'Unknown')}")
                    print(f"      NSFW Capable: {capabilities.get('nsfw_capable', False)}")
                    print(f"      Style: {capabilities.get('style', 'Unknown')}")
            else:
                print(f"   -> No optimal model found")
        
        # Test 4: Model Switching
        print("\n4. Testing Model Switching...")
        if detected_models:
            first_valid_model = next((m for m in detected_models if m.validated), None)
            
            if first_valid_model:
                print(f"   Attempting to switch to: {first_valid_model.name}")
                success = await image_service.switch_to_local_model(first_valid_model.id)
                print(f"   Switch successful: {success}")
                
                if success:
                    print(f"   Current pipeline: {image_service.current_pipeline}")
            else:
                print("   No valid models found for switching test")
        else:
            print("   No models detected for switching test")
        
        print("\n" + "=" * 50)
        print("Local Model Integration Test Complete!")
        
        # Summary
        print(f"\nSummary:")
        print(f"- Detected models: {len(detected_models)}")
        print(f"- Valid models: {len([m for m in detected_models if m.validated])}")
        print(f"- NSFW capable models: {len([m for m in detected_models if m.nsfw_capable])}")
        print(f"- Current pipeline: {image_service.current_pipeline}")
        
        return True
        
    except Exception as e:
        print(f"Error during testing: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_local_model_integration())
    sys.exit(0 if success else 1)