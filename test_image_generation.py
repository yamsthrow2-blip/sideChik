#!/usr/bin/env python3
"""
Test script for image generation API
"""

import requests
import json
import sys

def test_image_generation():
    """Test the image generation endpoint"""
    
    url = "http://localhost:8000/api/images/generate"
    
    payload = {
        "agent_id": "preview-test",
        "prompt": "beautiful woman, portrait, high quality",
        "width": 512,
        "height": 768,
        "steps": 20,
        "guidance_scale": 7.0,
        "nsfw": False,
        "quality": "standard",
        "use_appearance_settings": False
    }
    
    try:
        print("Testing image generation endpoint...")
        response = requests.post(url, json=payload, timeout=30)
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Image generation successful!")
            print(f"Image ID: {data.get('image_id', 'N/A')}")
            print(f"Image data length: {len(data.get('image_data', ''))}")
            return True
        else:
            print(f"❌ Error: {response.status_code}")
            print(response.text)
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection refused - make sure the backend server is running")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_health_endpoint():
    """Test the health endpoint"""
    
    url = "http://localhost:8000/api/health"
    
    try:
        print("Testing health endpoint...")
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Health check successful!")
            print(f"Status: {data.get('status', 'N/A')}")
            return True
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection refused - make sure the backend server is running")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    print("🧪 Testing AI Girlfriend Assistant Backend\n")
    
    # Test health endpoint first
    health_ok = test_health_endpoint()
    print()
    
    if health_ok:
        # Test image generation
        image_ok = test_image_generation()
        print()
        
        if image_ok:
            print("🎉 All tests passed! Backend is working correctly.")
            sys.exit(0)
        else:
            print("⚠️  Health check passed but image generation failed.")
            sys.exit(1)
    else:
        print("❌ Backend server is not responding.")
        sys.exit(1)