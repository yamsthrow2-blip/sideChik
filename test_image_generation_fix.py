#!/usr/bin/env python3
"""
Test script to verify image generation is working for live preview
"""

import asyncio
import sys
import os
sys.path.append('python-backend')

from services.image_generation_service import ImageGenerationService
from services.local_model_manager import get_local_model_manager

async def test_image_generation():
    """Test basic image generation functionality"""
    print("🔍 Testing Image Generation Service...")
    
    # Initialize service
    service = ImageGenerationService()
    
    # Wait a moment for initialization
    await asyncio.sleep(2)
    
    # Check if any pipelines are loaded
    print(f"📊 Available pipelines: {list(service.pipelines.keys())}")
    print(f"🎯 Current pipeline: {service.current_pipeline}")
    
    # Test local model detection
    print("\n🔍 Testing Local Model Manager...")
    model_manager = get_local_model_manager()
    
    try:
        detected_models = await model_manager.detect_models()
        print(f"📁 Detected models: {len(detected_models)}")
        
        for model in detected_models[:3]:  # Show first 3
            print(f"  - {model.name} ({model.model_type}) - Valid: {model.validated}")
    except Exception as e:
        print(f"❌ Model detection failed: {e}")
    
    # Test simple image generation
    print("\n🎨 Testing Image Generation...")
    
    try:
        result = await service.generate_image(
            agent_id="test-preview",
            prompt="beautiful woman, portrait, high quality",
            width=512,
            height=512,
            steps=20,
            guidance_scale=7.5,
            nsfw=False,
            quality="draft"
        )
        
        if result['success']:
            print("✅ Image generation successful!")
            print(f"📄 Image ID: {result['image_id']}")
            print(f"📁 File path: {result['metadata']['file_path']}")
        else:
            print("❌ Image generation failed:")
            print(f"   Error: {result.get('error_info', {}).get('message', 'Unknown error')}")
            
            # Check for fallback
            if result.get('fallback_used'):
                print("🔄 Fallback was used")
                if result.get('image_data'):
                    print("📄 Fallback image data available")
                    
    except Exception as e:
        print(f"❌ Image generation error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_image_generation())