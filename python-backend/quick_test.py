import requests
import json

print("Testing image generation API...")

try:
    response = requests.post(
        "http://127.0.0.1:8000/api/images/generate",
        json={
            "prompt": "a beautiful sunset",
            "agent_id": "test",
            "settings": {
                "width": 512,
                "height": 512
            }
        },
        timeout=60
    )
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"Success: {data.get('success')}")
        if data.get('success'):
            print("✅ Image generation successful!")
            print(f"Image ID: {data.get('image_id')}")
        else:
            print("❌ Generation failed")
    else:
        print(f"❌ HTTP Error: {response.text[:200]}")
        
except Exception as e: