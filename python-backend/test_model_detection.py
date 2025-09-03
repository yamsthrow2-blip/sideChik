#!/usr/bin/env python3
"""
Test script to check AI model detection
"""

import asyncio
import sys
from pathlib import Path

# Add current directory to path
sys.path.append(str(Path(__file__).parent))

from services.local_model_manager import LocalModelManager

async def test_model_detection():
    """Test model detection functionality"""
    print("Testing AI model detection...")
    
    # Initialize model manager
    manager = LocalModelManager('../models/imgModel')
    
    # Detect models
    models = await manager.detect_models()
    
    print(f"\nDetected {len(models)} models:")
    for model in models:
        size_mb = model.size // 1024 // 1024
        print(f"- {model.name}")
        print(f"  Format: {model.format}")
        print(f"  Size: {size_mb}MB")
        print(f"  Type: {model.model_type}")
        print(f"  NSFW Capable: {model.nsfw_capable}")
        print(f"  Style: {model.style}")
        print(f"  Validated: {model.validated}")
        if model.validation_errors:
            print(f"  Errors: {model.validation_errors}")
        print()
    
    return models

if __name__ == "__main__":
    models = asyncio.run(test_model_detection())
    print(f"Model detection test completed. Found {len(models)} valid models.")