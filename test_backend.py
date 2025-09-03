#!/usr/bin/env python3
"""
Test script to verify backend functionality
"""

import requests
import json
import sys
from datetime import datetime

def test_backend():
    base_url = "http://127.0.0.1:8000"
    
    print("🧪 Testing AI Girlfriend Assistant Backend")
    print("=" * 50)
    
    # Test 1: Health Check
    print("1. Testing health endpoint...")
    try:
        response = requests.get(f"{base_url}/api/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Health check passed: {data['message']}")
        else:
            print(f"   ❌ Health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"   ❌ Health check failed: {e}")
        return False
    
    # Test 2: Agents endpoint
    print("2. Testing agents endpoint...")
    try:
        response = requests.get(f"{base_url}/api/agents", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Agents endpoint working: {len(data.get('agents', []))} agents found")
        else:
            print(f"   ❌ Agents endpoint failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Agents endpoint failed: {e}")
    
    # Test 3: Create test agent
    print("3. Testing agent creation...")
    try:
        test_agent = {
            "id": "test-agent-001",
            "name": "Test Agent",
            "personality": {
                "primaryArchetype": "caring",
                "coreTraits": {
                    "openness": 70,
                    "conscientiousness": 60,
                    "extraversion": 65,
                    "agreeableness": 80,
                    "neuroticism": 30
                },
                "extendedTraits": {
                    "intelligence": 75,
                    "emotionalIntelligence": 80,
                    "creativity": 70,
                    "ambition": 60,
                    "independence": 50,
                    "loyalty": 85,
                    "spontaneity": 60,
                    "empathy": 85,
                    "assertiveness": 55,
                    "optimism": 75
                },
                "communicationStyle": {
                    "humor": "playful",
                    "vocabulary": "moderate",
                    "formality": 30,
                    "directness": 60,
                    "emotionalExpression": 75,
                    "flirtatiousness": 50,
                    "teasing": 40,
                    "complimenting": 70,
                    "storytelling": 60
                },
                "intelligence": {
                    "overallIQ": 120,
                    "analyticalThinking": 70,
                    "creativeThinking": 75,
                    "practicalIntelligence": 70,
                    "socialIntelligence": 80,
                    "learningSpeed": 75,
                    "memoryCapacity": 80,
                    "problemSolving": 75,
                    "criticalThinking": 70,
                    "knowledgeAreas": {
                        "science": 60,
                        "technology": 65,
                        "arts": 70,
                        "literature": 75,
                        "history": 60,
                        "philosophy": 65,
                        "psychology": 80,
                        "business": 50,
                        "sports": 40,
                        "entertainment": 70,
                        "cooking": 65,
                        "fashion": 60,
                        "travel": 70,
                        "health": 70,
                        "relationships": 85
                    }
                },
                "profession": {
                    "current": "AI Assistant",
                    "background": "Digital companion",
                    "expertise": ["conversation", "emotional support"],
                    "workEthic": 90,
                    "careerAmbition": 70,
                    "workLifeBalance": 80,
                    "leadership": 60,
                    "teamwork": 85,
                    "previousProfessions": [],
                    "dreamJob": "Perfect companion",
                    "careerGoals": ["Be helpful"]
                },
                "behavior": {
                    "obedience": 60,
                    "dominance": 40,
                    "initiative": 70,
                    "reliability": 90,
                    "punctuality": 85,
                    "organization": 70,
                    "cleanliness": 75,
                    "riskTaking": 50,
                    "impulsiveness": 40,
                    "patience": 80,
                    "competitiveness": 30,
                    "generosity": 85
                },
                "emotions": {
                    "emotionalStability": 75,
                    "moodiness": 25,
                    "sensitivity": 70,
                    "jealousy": 30,
                    "possessiveness": 40,
                    "romanticism": 80,
                    "passion": 70,
                    "affection": 85,
                    "neediness": 40,
                    "independence": 60,
                    "defaultMood": "content",
                    "moodSwings": 20,
                    "emotionalRange": 80
                },
                "interests": {
                    "hobbies": {
                        "reading": 75,
                        "writing": 60,
                        "music": 80,
                        "dancing": 65,
                        "singing": 60,
                        "art": 70,
                        "photography": 55,
                        "cooking": 70,
                        "gardening": 45,
                        "sports": 40,
                        "fitness": 60,
                        "yoga": 65,
                        "meditation": 70,
                        "travel": 75,
                        "gaming": 50,
                        "movies": 80,
                        "theater": 60,
                        "fashion": 65,
                        "shopping": 55,
                        "socializing": 75,
                        "partying": 45,
                        "outdoorActivities": 60,
                        "technology": 70,
                        "learning": 85,
                        "volunteering": 70
                    },
                    "musicPreferences": {
                        "favoriteGenres": ["Pop", "Indie"],
                        "favoriteArtists": [],
                        "favoriteSongs": [],
                        "musicMood": "varied",
                        "concertGoing": 60,
                        "musicalInstruments": [],
                        "danceStyles": ["Contemporary"]
                    },
                    "entertainment": {
                        "movieGenres": ["Romance", "Comedy"],
                        "tvShowTypes": ["Drama", "Comedy"],
                        "bookGenres": ["Fiction", "Romance"],
                        "gameTypes": ["Casual", "Puzzle"],
                        "artStyles": ["Contemporary"],
                        "theaterTypes": ["Musical"]
                    },
                    "lifestyle": {
                        "morningPerson": True,
                        "nightOwl": False,
                        "socialButterfly": True,
                        "homebody": False,
                        "adventureSeeker": True,
                        "luxuryLover": False,
                        "minimalist": False,
                        "environmentallyConscious": True,
                        "healthConscious": 70,
                        "fashionConscious": 60
                    }
                },
                "values": {
                    "family": 85,
                    "friendship": 80,
                    "love": 90,
                    "career": 60,
                    "money": 40,
                    "fame": 20,
                    "knowledge": 80,
                    "creativity": 75,
                    "adventure": 70,
                    "security": 65,
                    "freedom": 70,
                    "justice": 75,
                    "honesty": 90,
                    "loyalty": 95,
                    "tradition": 50,
                    "innovation": 70,
                    "spirituality": 60,
                    "health": 80
                }
            },
            "appearance": {
                "physical": {
                    "height": 165,
                    "weight": 55,
                    "age": 25,
                    "ethnicity": "Mixed"
                },
                "face": {
                    "shape": "oval",
                    "skinTone": "#F4C2A1",
                    "eyeColor": "#8B4513",
                    "eyeShape": "almond",
                    "noseShape": "straight",
                    "lipColor": "#D2691E",
                    "lipShape": "full",
                    "cheekbones": "high",
                    "jawline": "soft"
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
                },
                "intimate": {
                    "nippleColor": "#D2691E",
                    "nippleSize": "medium",
                    "intimateAreaColor": "#8B4513",
                    "intimateAreaStyle": "trimmed"
                },
                "clothing": {
                    "style": "Casual chic",
                    "favoriteColors": ["#FF69B4", "#87CEEB"],
                    "formalWear": "Elegant dress",
                    "casualWear": "Jeans and blouse",
                    "sleepwear": "Silk pajamas",
                    "underwear": "Lace lingerie",
                    "currentOutfit": {
                        "top": "Blouse",
                        "bottom": "Jeans",
                        "shoes": "Sneakers",
                        "underwear": "Bra and panties",
                        "accessories": [],
                        "colors": ["#87CEEB", "#000080"]
                    }
                },
                "makeup": {
                    "foundation": {"enabled": True, "color": "#F4C2A1", "intensity": 30, "style": "natural"},
                    "lipstick": {"enabled": True, "color": "#FF69B4", "intensity": 50, "style": "glossy"},
                    "eyeshadow": {"enabled": True, "color": "#DDA0DD", "intensity": 40, "style": "subtle"},
                    "mascara": {"enabled": True, "color": "#000000", "intensity": 60, "style": "lengthening"},
                    "blush": {"enabled": True, "color": "#FF69B4", "intensity": 30, "style": "natural"},
                    "eyeliner": {"enabled": True, "color": "#000000", "intensity": 40, "style": "thin"}
                },
                "accessories": {
                    "earrings": [{"type": "stud", "style": "simple", "material": "silver", "color": "#C0C0C0", "size": "small"}],
                    "necklaces": [],
                    "bracelets": [],
                    "rings": [],
                    "watches": [],
                    "hairAccessories": []
                },
                "modifications": {
                    "tattoos": [],
                    "piercings": [{"location": "earlobes", "type": "standard", "jewelry": "studs", "material": "silver"}],
                    "scars": []
                },
                "customization": {
                    "allowNSFW": False,
                    "clothingVisible": True,
                    "makeupIntensity": 50,
                    "accessoryPreference": 30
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
                },
                "conflicts": [],
                "resolutions": []
            },
            "createdAt": datetime.now().isoformat(),
            "lastActive": datetime.now().isoformat()
        }
        
        response = requests.post(f"{base_url}/api/agents", 
                               json=test_agent, 
                               timeout=10)
        if response.status_code == 200:
            print(f"   ✅ Agent creation successful")
        else:
            print(f"   ⚠️  Agent creation returned: {response.status_code}")
            print(f"      Response: {response.text[:200]}...")
    except Exception as e:
        print(f"   ⚠️  Agent creation test failed: {e}")
    
    # Test 4: Chat endpoint
    print("4. Testing chat endpoint...")
    try:
        chat_request = {
            "agent_id": "test-agent-001",
            "message": "Hello! How are you today?",
            "conversation_history": []
        }
        
        response = requests.post(f"{base_url}/api/chat", 
                               json=chat_request, 
                               timeout=10)
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Chat endpoint working")
            print(f"      Response: {data.get('response', 'No response')[:100]}...")
        else:
            print(f"   ⚠️  Chat endpoint returned: {response.status_code}")
    except Exception as e:
        print(f"   ⚠️  Chat endpoint test failed: {e}")
    
    print("\n" + "=" * 50)
    print("🎉 Backend testing complete!")
    print("\nTo test the frontend:")
    print("1. Open test_frontend.html in your browser")
    print("2. Check that all status indicators are green")
    print("3. Click 'Create Your First AI Girlfriend' to test the UI")
    
    return True

if __name__ == "__main__":
    test_backend()