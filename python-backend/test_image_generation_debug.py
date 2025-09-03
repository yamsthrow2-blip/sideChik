#!/usr/bin/env python3
"""
Debug script to test image generation directly
"""

import asyncio
import sys
import traceback
from pathlib import Path

# Add current directory to path
sys.path.append(str(Path(__file__).parent))

from services.image_generation_service import ImageGenerationService

async def test_image_generation():
    """Test image generation directly"""
    print("Testing image generation service...")
    
    try:
        # Initialize service
        service = ImageGenerationService()
        
        # Test parameters
        agent_id = "test-agent-123"
        prompt = "beautiful woman portrait"
        
        print(f"Generating image for agent {agent_id} with prompt: {prompt}")
        
        # Generate image
        result = await service.generate_image(
            agent_id=agent_id,
            prompt=prompt,
            width=512,  # Smaller size for testing
            height=512,
            steps=20,   # Fewer steps for faster generation
            guidance_scale=7.5,
            nsfw=False,
            quality="draft",  # Draft quality for testing
            use_character_consistency=True
        )
        
        print(f"Generation result: {result.get('success', False)}")
        
        if result.get('success'):
            print(f"Image ID: {result.get('image_id')}")
            print(f"Image data length: {len(result.get('image_data', ''))}")
            metadata = result.get('metadata', {})
            print(f"Metadata keys: {list(metadata.keys())}")
            if 'settings' in metadata:
                print(f"Settings: {metadata['settings']}")
            else:
                print("WARNING: No 'settings' key in metadata!")
        else:
            print(f"Generation failed!")
            error_info = result.get('error_info', {})
            print(f"Error: {error_info.get('message', 'Unknown error')}")
            
    except Exception as e:
        print(f"Exception occurred: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_image_generation())