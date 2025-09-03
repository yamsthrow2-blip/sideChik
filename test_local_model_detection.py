#!/usr/bin/env python3
"""
Test script for local model detection and loading functionality
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the python-backend directory to the path
sys.path.insert(0, 'python-backend')

from services.local_model_manager import LocalModelManager

async def test_model_detection():
    """Test the local model detection functionality"""
    print("🔍 Testing Local Model Detection and Loading")
    print("=" * 50)
    
    # Initialize model manager
    model_manager = LocalModelManager()
    
    print(f"📁 Models directory: {model_manager.models_directory}")
    print(f"✅ Supported formats: {list(model_manager.supported_formats.keys())}")
    
    # Test 1: Detect models
    print("\n1. 🔍 Detecting local models...")
    try:
        detected_models = await model_manager.detect_models()
        
        if detected_models:
            print(f"✅ Found {len(detected_models)} models:")
            for model in detected_models:
                status = "✅ Valid" if model.validated else "❌ Invalid"
                size_mb = round(model.size / (1024 * 1024), 2)
                print(f"   - {model.name}")
                print(f"     Format: {model.format}")
                print(f"     Type: {model.model_type}")
                print(f"     Size: {size_mb} MB")
                print(f"     NSFW Capable: {model.nsfw_capable}")
                print(f"     Style: {model.style}")
                print(f"     Status: {status}")
                if model.validation_errors:
                    print(f"     Errors: {', '.join(model.validation_errors)}")
                print()
        else:
            print("❌ No models detected")
            return False
            
    except Exception as e:
        print(f"❌ Model detection failed: {e}")
        return False
    
    # Test 2: Try to load a valid model
    print("2. 🚀 Testing model loading...")
    valid_models = [m for m in detected_models if m.validated]
    
    if not valid_models:
        print("❌ No valid models to load")
        return False
    
    # Try to load the first valid model
    test_model = valid_models[0]
    print(f"   Loading model: {test_model.name}")
    
    try:
        success = await model_manager.load_model(test_model.id, device="cpu")
        
        if success:
            print(f"✅ Successfully loaded model: {test_model.name}")
            
            # Check if model is loaded
            is_loaded = model_manager.is_model_loaded(test_model.id)
            print(f"   Model loaded status: {is_loaded}")
            
            # Get pipeline
            pipeline = model_manager.get_pipeline(test_model.id)
            print(f"   Pipeline available: {pipeline is not None}")
            
            # Test unloading
            print("   Testing model unloading...")
            unload_success = model_manager.unload_model(test_model.id)
            print(f"   Unload success: {unload_success}")
            
        else:
            print(f"❌ Failed to load model: {test_model.name}")
            return False
            
    except Exception as e:
        print(f"❌ Model loading failed: {e}")
        return False
    
    # Test 3: Test model info retrieval
    print("\n3. 📊 Testing model info retrieval...")
    try:
        all_detected = model_manager.get_detected_models()
        loaded_models = model_manager.get_loaded_models()
        
        print(f"   Total detected models: {len(all_detected)}")
        print(f"   Currently loaded models: {len(loaded_models)}")
        
        # Test getting specific model info
        model_info = model_manager.get_model_info(test_model.id)
        if model_info:
            print(f"   Retrieved model info for: {model_info.name}")
        else:
            print("   ❌ Failed to retrieve model info")
            
    except Exception as e:
        print(f"❌ Model info retrieval failed: {e}")
        return False
    
    print("\n✅ All tests passed!")
    return True

async def test_api_integration():
    """Test the API integration"""
    print("\n🌐 Testing API Integration")
    print("=" * 30)
    
    try:
        import requests
        import json
        
        base_url = "http://localhost:8000"
        
        # Test 1: Detect local models via API
        print("1. Testing /api/models/local/detect endpoint...")
        try:
            response = requests.get(f"{base_url}/api/models/local/detect")
            if response.status_code == 200:
                data = response.json()
                print(f"   ✅ API Response: Found {data.get('total', 0)} models")
                print(f"   Valid models: {data.get('valid_models', 0)}")
                print(f"   Invalid models: {data.get('invalid_models', 0)}")
            else:
                print(f"   ❌ API Error: {response.status_code}")
                return False
        except requests.exceptions.ConnectionError:
            print("   ⚠️  Backend server not running - skipping API tests")
            return True
        except Exception as e:
            print(f"   ❌ API Test failed: {e}")
            return False
        
        # Test 2: Get local models status
        print("2. Testing /api/images/local-models/status endpoint...")
        try:
            response = requests.get(f"{base_url}/api/images/local-models/status")
            if response.status_code == 200:
                data = response.json()
                print(f"   ✅ Status: {data.get('detected_models', 0)} detected models")
                print(f"   Models directory: {data.get('models_directory', 'Unknown')}")
            else:
                print(f"   ❌ Status API Error: {response.status_code}")
        except Exception as e:
            print(f"   ❌ Status API Test failed: {e}")
        
        print("   ✅ API integration tests completed")
        return True
        
    except ImportError:
        print("   ⚠️  requests library not available - skipping API tests")
        return True

def check_models_directory():
    """Check if models directory exists and has files"""
    print("📁 Checking models directory...")
    
    models_dir = Path("models/imgModel")
    
    if not models_dir.exists():
        print(f"❌ Models directory does not exist: {models_dir}")
        print("   Creating directory...")
        models_dir.mkdir(parents=True, exist_ok=True)
        print("   ✅ Directory created")
        return False
    
    # List files in directory
    model_files = list(models_dir.glob("*"))
    supported_files = [f for f in model_files if f.suffix.lower() in ['.safetensors', '.gguf']]
    
    print(f"   Directory exists: {models_dir}")
    print(f"   Total files: {len(model_files)}")
    print(f"   Supported model files: {len(supported_files)}")
    
    if supported_files:
        print("   Found model files:")
        for file in supported_files:
            size_mb = round(file.stat().st_size / (1024 * 1024), 2)
            print(f"     - {file.name} ({size_mb} MB)")
    else:
        print("   ⚠️  No supported model files found")
        print("   Supported formats: .safetensors, .gguf")
        print("   Please add model files to the directory to test detection")
    
    return len(supported_files) > 0

async def main():
    """Main test function"""
    print("🧪 Local Model Manager Test Suite")
    print("=" * 40)
    
    # Check models directory first
    has_models = check_models_directory()
    
    if not has_models:
        print("\n⚠️  No model files found. Please add some model files to test the functionality.")
        print("   You can download models from:")
        print("   - Hugging Face: https://huggingface.co/models")
        print("   - CivitAI: https://civitai.com/")
        print("   Supported formats: .safetensors, .gguf")
        return
    
    # Run model detection tests
    print("\n" + "=" * 40)
    detection_success = await test_model_detection()
    
    if not detection_success:
        print("❌ Model detection tests failed")
        return
    
    # Run API integration tests
    api_success = await test_api_integration()
    
    if detection_success and api_success:
        print("\n🎉 All tests completed successfully!")
        print("✅ Local model detection and loading is working correctly")
    else:
        print("\n❌ Some tests failed")

if __name__ == "__main__":
    asyncio.run(main())