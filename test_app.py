#!/usr/bin/env python3
"""
Simple test script to verify the AI Girlfriend Assistant is working
"""

import requests
import json
import time

def test_backend():
    """Test if the backend is running and responding"""
    try:
        print("Testing backend health...")
        response = requests.get("http://127.0.0.1:8000/api/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Backend is healthy: {data['message']}")
            return True
        else:
            print(f"✗ Backend health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Backend is not accessible: {e}")
        return False

def test_agents():
    """Test agent endpoints"""
    try:
        print("\nTesting agents endpoint...")
        response = requests.get("http://127.0.0.1:8000/api/agents", timeout=5)
        if response.status_code == 200:
            data = response.json()
            agents = data.get('agents', [])
            print(f"✓ Found {len(agents)} agents")
            for agent in agents[:3]:  # Show first 3 agents
                print(f"  - {agent.get('name', 'Unknown')}: {agent.get('personality', 'No personality')}")
            return True
        else:
            print(f"✗ Agents endpoint failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Agents endpoint error: {e}")
        return False

def test_chat():
    """Test chat functionality"""
    try:
        print("\nTesting chat endpoint...")
        
        # First get an agent
        agents_response = requests.get("http://127.0.0.1:8000/api/agents", timeout=5)
        if agents_response.status_code != 200:
            print("✗ Cannot get agents for chat test")
            return False
        
        agents = agents_response.json().get('agents', [])
        if not agents:
            print("✗ No agents available for chat test")
            return False
        
        agent_id = agents[0]['id']
        agent_name = agents[0]['name']
        
        # Send a test message
        chat_data = {
            "agent_id": agent_id,
            "message": "Hello! How are you today?",
            "conversation_history": []
        }
        
        response = requests.post(
            "http://127.0.0.1:8000/api/chat", 
            json=chat_data,
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            reply = data.get('response', 'No response')
            print(f"✓ Chat with {agent_name} successful")
            print(f"  Response: {reply[:100]}{'...' if len(reply) > 100 else ''}")
            return True
        else:
            print(f"✗ Chat endpoint failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"✗ Chat endpoint error: {e}")
        return False

def test_models():
    """Test models endpoint"""
    try:
        print("\nTesting models endpoint...")
        response = requests.get("http://127.0.0.1:8000/api/models", timeout=5)
        if response.status_code == 200:
            data = response.json()
            models = data.get('models', [])
            print(f"✓ Found {len(models)} available models")
            for model in models[:3]:  # Show first 3 models
                print(f"  - {model.get('name', 'Unknown')}: {model.get('status', 'Unknown status')}")
            return True
        else:
            print(f"✗ Models endpoint failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Models endpoint error: {e}")
        return False

def main():
    """Run all tests"""
    print("AI Girlfriend Assistant - System Test")
    print("=" * 50)
    
    tests = [
        ("Backend Health", test_backend),
        ("Agents", test_agents),
        ("Models", test_models),
        ("Chat", test_chat),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
        except Exception as e:
            print(f"✗ {test_name} test crashed: {e}")
    
    print("\n" + "=" * 50)
    print(f"Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! The AI Girlfriend Assistant is working correctly.")
    else:
        print("⚠️  Some tests failed. Check the backend server and configuration.")
    
    return passed == total

if __name__ == "__main__":
    main()