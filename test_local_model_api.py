#!/usr/bin/env python3
"""
Test script for local model API endpoints
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the python-backend directory to the path
sys.path.insert(0, str(Path(__file__).parent / "python-backend"))

async def test_local_model_api():
    """Test the local model API endpoints"""
    
    print("Testing Local Model API Endpoints...")
    print("=" * 50)
    
    try:
        # Import FastAPI test client
        from fastapi.testclient import TestClient
        from api.main import app
        
        client = TestClient(app)
        
        # Test 1: Get available local models
        print("\n1. Testing GET /api/images/local-models/available")
        response = client.get("/api/images/local-models/available")
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   Total models: {data.get('total', 0)}")
            print(f"   Valid models: {data.get('valid_count', 0)}")
            print(f"   Loaded models: {data.get('loaded_count', 0)}")
            
            models = data.get('local_models', [])
            for model in models[:3]:  # Show first 3
                print(f"   - {model.get('name', 'Unknown')}: {model.get('format', 'Unknown')} ({model.get('model_type', 'Unknown')})")
        
        # Test 2: Get local models status
        print("\n2. Testing GET /api/images/local-models/status")
        response = client.get("/api/images/local-models/status")
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   Models directory: {data.get('models_directory', 'Unknown')}")
            print(f"   Detected models: {data.get('detected_models', 0)}")
            print(f"   Supported formats: {data.get('supported_formats', [])}")
        
        # Test 3: Select optimal model
        print("\n3. Testing POST /api/images/local-models/select-optimal")
        response = client.post("/api/images/local-models/select-optimal", params={
            "content_type": "general",
            "style": "photorealistic",
            "nsfw": False
        })
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   Message: {data.get('message', 'No message')}")
            optimal_model = data.get('optimal_model')
            if optimal_model:
                print(f"   Optimal model: {optimal_model.get('model_id', 'Unknown')}")
            else:
                print("   No optimal model found")
        
        # Test 4: Refresh models
        print("\n4. Testing POST /api/images/local-models/refresh")
        response = client.post("/api/images/local-models/refresh")
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   Message: {data.get('message', 'No message')}")
            print(f"   Total detected: {data.get('total', 0)}")
            print(f"   Valid models: {data.get('valid_models', 0)}")
        
        # Test 5: Get current model
        print("\n5. Testing GET /api/images/local-models/current")
        response = client.get("/api/images/local-models/current")
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            current_model = data.get('current_model')
            if current_model:
                print(f"   Current model: {current_model.get('pipeline_id', 'Unknown')}")
            else:
                print(f"   Message: {data.get('message', 'No current model')}")
        
        print("\n" + "=" * 50)
        print("Local Model API Test Complete!")
        
        return True
        
    except Exception as e:
        print(f"Error during API testing: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_local_model_api())
    sys.exit(0 if success else 1)