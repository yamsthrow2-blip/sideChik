#!/usr/bin/env python3
"""
Complete system test for AI Girlfriend Assistant
Tests backend, image generation, and frontend integration
"""

import requests
import json
import time
import base64
from datetime import datetime

def test_backend_health():
    """Test backend health endpoint"""
    print("🏥 Testing backend health...")
    try:
        response = requests.get("http://localhost:8000/api/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Backend healthy: {data['status']}")
            return True
        else:
            print(f"❌ Backend unhealthy: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Backend connection failed: {e}")
        return False

def test_agent_creation():
    """Test agent creation"""
    print("\\n👤 Testing agent creation...")
    
    agent_data = {
        "id": f"test-agent-{int(time.time())}",
        "name": "Test Girlfriend",
        "personality": {
            "primaryArchetype": "caring",
            "coreTraits": {
                "openness": 70,
                "conscientiousness": 60,
                "extraversion": 65,
                "agreeableness": 80,
                "neuroticism": 30
            },
            "communicationStyle": {
                "humor": "playful",
                "vocabulary": "moderate",
                "formality": 30
            }
        },
        "appearance": {
            "physical": {
                "height": 170,
                "weight": 55,
                "age": 22,
                "ethnicity": "Mixed"
            },
            "face": {
                "shape": "oval",
                "skinTone": "#F4C2A1",
                "eyeColor": "#8B4513"
            },
            "hair": {
                "color": "#8B4513",
                "style": "Long wavy",
                "length": "long"
            }
        },
        "voice": {
            "voiceId": "default-female",
            "pitch": 0,
            "speed": 1.0
        },
        "relationship": {
            "level": 0,
            "intimacyLevel": 0,
            "trustLevel": 0
        },
        "createdAt": datetime.now().isoformat(),
        "lastActive": datetime.now().isoformat()
    }
    
    try:
        response = requests.post(
            "http://localhost:8000/api/agents/",
            json=agent_data,
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Agent created: {result['agent']['name']} (ID: {result['agent']['id']})")
            return result['agent']['id']
        else:
            print(f"❌ Agent creation failed: {response.status_code}")
            print(f"Response: {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Agent creation error: {e}")
        return None

def test_image_generation():
    """Test image generation with different scenarios"""
    print("\\n🎨 Testing image generation...")
    
    test_cases = [
        {
            "name": "Basic Portrait",
            "request": {
                "agent_id": "preview-test-basic",
                "prompt": "beautiful woman, portrait, high quality",
                "width": 512,
                "height": 768,
                "steps": 20,
                "nsfw": False
            }
        },
        {
            "name": "NSFW Content",
            "request": {
                "agent_id": "preview-test-nsfw",
                "prompt": "attractive woman, intimate pose, artistic",
                "width": 512,
                "height": 768,
                "steps": 20,
                "nsfw": True
            }
        },
        {
            "name": "Custom Appearance",
            "request": {
                "agent_id": "preview-test-custom",
                "prompt": "smiling woman, casual outfit",
                "width": 768,
                "height": 1024,
                "steps": 30,
                "use_appearance_settings": True,
                "nsfw": False
            }
        }
    ]
    
    results = []
    
    for test_case in test_cases:
        print(f"  Testing: {test_case['name']}")
        
        try:
            response = requests.post(
                "http://localhost:8000/api/images/generate",
                json=test_case["request"],
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                image_size = len(data["image_data"])
                print(f"    ✅ Generated image ID: {data['image_id']}")
                print(f"    📏 Image data size: {image_size} characters")
                print(f"    🔞 NSFW: {data['nsfw']}")
                results.append({
                    "test": test_case['name'],
                    "success": True,
                    "image_id": data['image_id'],
                    "size": image_size
                })
            else:
                print(f"    ❌ Failed: {response.status_code}")
                print(f"    Response: {response.text}")
                results.append({
                    "test": test_case['name'],
                    "success": False,
                    "error": response.text
                })
                
        except Exception as e:
            print(f"    ❌ Error: {e}")
            results.append({
                "test": test_case['name'],
                "success": False,
                "error": str(e)
            })
    
    return results

def test_frontend_accessibility():
    """Test if frontend is accessible"""
    print("\\n🌐 Testing frontend accessibility...")
    
    try:
        response = requests.get("http://localhost:3000", timeout=5)
        if response.status_code == 200:
            print("✅ Frontend is accessible")
            print(f"   Content length: {len(response.text)} characters")
            return True
        else:
            print(f"❌ Frontend returned: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Frontend connection failed: {e}")
        return False

def test_cors_and_api_integration():
    """Test CORS and API integration"""
    print("\\n🔗 Testing CORS and API integration...")
    
    # Test preflight request
    try:
        response = requests.options(
            "http://localhost:8000/api/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET"
            },
            timeout=5
        )
        
        if response.status_code in [200, 204]:
            print("✅ CORS preflight successful")
            cors_headers = response.headers.get("Access-Control-Allow-Origin", "")
            print(f"   CORS origin: {cors_headers}")
            return True
        else:
            print(f"❌ CORS preflight failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ CORS test error: {e}")
        return False

def generate_test_report(results):
    """Generate a comprehensive test report"""
    print("\\n" + "="*60)
    print("🧪 AI GIRLFRIEND ASSISTANT - SYSTEM TEST REPORT")
    print("="*60)
    
    total_tests = len(results)
    passed_tests = sum(1 for r in results if r.get('success', False))
    
    print(f"\\n📊 SUMMARY:")
    print(f"   Total Tests: {total_tests}")
    print(f"   Passed: {passed_tests}")
    print(f"   Failed: {total_tests - passed_tests}")
    print(f"   Success Rate: {(passed_tests/total_tests)*100:.1f}%")
    
    print(f"\\n📋 DETAILED RESULTS:")
    for i, result in enumerate(results, 1):
        status = "✅ PASS" if result.get('success', False) else "❌ FAIL"
        print(f"   {i}. {result['test']}: {status}")
        if not result.get('success', False) and 'error' in result:
            print(f"      Error: {result['error']}")
    
    print(f"\\n🚀 SYSTEM STATUS:")
    if passed_tests == total_tests:
        print("   🎉 ALL SYSTEMS OPERATIONAL!")
        print("   ✨ Ready for AI model installation and full usage")
    elif passed_tests >= total_tests * 0.8:
        print("   ⚠️  MOSTLY OPERATIONAL")
        print("   🔧 Minor issues detected, but core functionality works")
    else:
        print("   🚨 SYSTEM ISSUES DETECTED")
        print("   🛠️  Requires attention before full usage")
    
    print(f"\\n💡 NEXT STEPS:")
    print("   1. Install AI image generation models:")
    print("      cd python-backend && python setup_ai_models.py")
    print("   2. Open frontend: http://localhost:3000")
    print("   3. Open test page: test_frontend_backend.html")
    print("   4. Create your first AI girlfriend!")
    
    print("\\n" + "="*60)

def main():
    """Run complete system test"""
    print("🚀 AI GIRLFRIEND ASSISTANT - COMPLETE SYSTEM TEST")
    print("="*60)
    
    results = []
    
    # Test backend health
    backend_healthy = test_backend_health()
    results.append({"test": "Backend Health", "success": backend_healthy})
    
    if not backend_healthy:
        print("\\n❌ Backend is not running. Please start it first:")
        print("   cd python-backend && python -m uvicorn api.main:app --reload --host 0.0.0.0 --port 8000")
        return
    
    # Test agent creation
    agent_id = test_agent_creation()
    results.append({"test": "Agent Creation", "success": agent_id is not None})
    
    # Test image generation
    image_results = test_image_generation()
    results.extend(image_results)
    
    # Test frontend
    frontend_ok = test_frontend_accessibility()
    results.append({"test": "Frontend Accessibility", "success": frontend_ok})
    
    # Test CORS
    cors_ok = test_cors_and_api_integration()
    results.append({"test": "CORS Integration", "success": cors_ok})
    
    # Generate report
    generate_test_report(results)

if __name__ == "__main__":
    main()