#!/usr/bin/env python3
"""
Test script for full agent creation and image generation flow
"""

import requests
import json
import sys
from datetime import datetime

def create_test_agent():
    """Create a test agent"""
    
    url = "http://localhost:8000/api/agents/"
    
    agent_data = {
        "id": "test-agent-123",
        "name": "Test Girl",
        "personality": {
            "primaryArchetype": "playful",
            "coreTraits": {
                "openness": 70,
                "conscientiousness": 60,
                "extraversion": 75,
                "agreeableness": 80,
                "neuroticism": 30
            }
        },
        "appearance": {
            "physical": {
                "height": 165,
                "weight": 55,
                "age": 22,
                "ethnicity": "Mixed"
            },
            "face": {
                "shape": "oval",
                "skinTone": "#f4c2a1",
                "eyeColor": "#8B4513",
                "eyeShape": "almond",
                "noseShape": "button",
                "lipColor": "#ff69b4",
                "lipShape": "full"
            },
            "hair": {
                "color": "#8B4513",
                "style": "Long wavy",
                "length": "long",
                "texture": "wavy"
            },
            "body": {
                "bustSize": "C",
                "waistSize": 65,
                "hipSize": 90,
                "bodyType": "curvy"
            }
        },
        "voice": {
            "modelPath": "",
            "voiceId": "default-female",
            "pitch": 0,
            "speed": 1.0,
            "volume": 0.8,
            "accent": "neutral",
            "emotionalRange": 70
        },
        "relationship": {
            "level": 0,
            "intimacyLevel": 0,
            "trustLevel": 0,
            "compatibilityScore": 0,
            "history": [],
            "milestones": [],
            "sharedMemories": [],
            "preferences": {
                "communicationStyle": [],
                "topics": [],
                "activities": [],
                "boundaries": [],
                "triggers": []
            }
        },
        "createdAt": datetime.now().isoformat(),
        "lastActive": datetime.now().isoformat()
    }
    
    try:
        print("Creating test agent...")
        response = requests.post(url, json=agent_data, timeout=30)
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Agent created successfully!")
            return True
        else:
            print(f"❌ Error: {response.status_code}")
            print(response.text)
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_image_generation_with_agent():
    """Test image generation with the created agent"""
    
    url = "http://localhost:8000/api/images/generate"
    
    payload = {
        "agent_id": "test-agent-123",
        "prompt": "beautiful woman, portrait, high quality",
        "width": 512,
        "height": 768,
        "steps": 20,
        "guidance_scale": 7.0,
        "nsfw": False,
        "quality": "standard",
        "use_appearance_settings": True
    }
    
    try:
        print("Testing image generation with agent...")
        response = requests.post(url, json=payload, timeout=30)
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Image generation successful!")
            print(f"Image ID: {data.get('image_id', 'N/A')}")
            return True
        else:
            print(f"❌ Error: {response.status_code}")
            print(response.text)
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    print("🧪 Testing Full Agent Creation and Image Generation Flow\n")
    
    # Create test agent
    agent_created = create_test_agent()
    print()
    
    if agent_created:
        # Test image generation with agent
        image_ok = test_image_generation_with_agent()
        print()
        
        if image_ok:
            print("🎉 All tests passed! Full flow is working correctly.")
            sys.exit(0)
        else:
            print("⚠️  Agent created but image generation failed.")
            sys.exit(1)
    else:
        print("❌ Agent creation failed.")
        sys.exit(1)