import requests
import json

def test_image_generation():
    """Test the image generation API endpoint"""
    url = "http://127.0.0.1:8000/api/images/generate"
    
    payload = {
        "prompt": "a beautiful sunset",
        "agent_id": "test",
        "settings": {
            "width": 512,
            "height": 512
        }
    }
    
    try:
        print("Testing image generation API...")
        response = requests.post(url, json=payload, timeout=30)
        
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text[:500]}...")  # First 500 chars
        
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                print("✅ Image generation successful!")
                print(f"Image ID: {data.get('image_id')}")
                print(f"Fallback used: {data.get('fallback_used', False)}")
            else:
                print("❌ Image generation failed")
                print(f"Error: {data.get('error', 'Unknown error')}")
        else:
            print(f"❌ HTTP Error: {response.status_code}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to server. Is it running on port 8000?")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_image_generation()