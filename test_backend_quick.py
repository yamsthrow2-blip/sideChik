#!/usr/bin/env python3
"""
Quick backend test
"""

import requests
import time

def test_backend():
    backend_url = "http://127.0.0.1:8000"
    
    print("Testing backend server...")
    
    try:
        # Test health endpoint
        response = requests.get(f"{backend_url}/api/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Backend Health: {data}")
            
            # Test model detection
            try:
                response = requests.get(f"{backend_url}/api/models/detect", timeout=10)
                if response.status_code == 200:
                    models = response.json()
                    print(f"✅ Model Detection: Found {len(models.get('models', []))} models")
                else:
                    print(f"❌ Model Detection Failed: {response.status_code} - {response.text}")
            except Exception as e:
                print(f"❌ Model Detection Error: {e}")
            
            # Test simple image generation
            try:
                test_payload = {
                    "agent_id": "test_001",
                    "prompt": "beautiful woman portrait",
                    "width": 512,
                    "height": 512,
                    "steps": 10,
                    "nsfw": False
                }
                
                print("Testing image generation...")
                response = requests.post(
                    f"{backend_url}/api/images/generate",
                    json=test_payload,
                    timeout=60
                )
                
                if response.status_code == 200:
                    result = response.json()
                    print(f"✅ Image Generation: {result.get('message', 'Success')}")
                else:
                    print(f"❌ Image Generation Failed: {response.status_code} - {response.text}")
            except Exception as e:
                print(f"❌ Image Generation Error: {e}")
                
        else:
            print(f"❌ Backend Health Failed: {response.status_code} - {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Backend server not accessible - connection refused")
    except Exception as e:
        print(f"❌ Backend test error: {e}")

if __name__ == "__main__":
    test_backend()