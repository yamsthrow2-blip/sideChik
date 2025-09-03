#!/usr/bin/env python3
"""
Test agents endpoint specifically
"""

import requests
import json

def test_agents_endpoint():
    backend_url = "http://127.0.0.1:8000"
    
    print("Testing agents endpoint...")
    
    try:
        # Test GET /api/agents
        response = requests.get(f"{backend_url}/api/agents", timeout=10)
        print(f"GET /api/agents - Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Agents endpoint working: {json.dumps(data, indent=2)}")
        else:
            print(f"❌ Agents endpoint failed: {response.status_code} - {response.text}")
            
        # Test GET /api/agents/list
        response = requests.get(f"{backend_url}/api/agents/list", timeout=10)
        print(f"GET /api/agents/list - Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Agents list endpoint working: {json.dumps(data, indent=2)}")
        else:
            print(f"❌ Agents list endpoint failed: {response.status_code} - {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Backend server not accessible - connection refused")
    except Exception as e:
        print(f"❌ Test error: {e}")

if __name__ == "__main__":
    test_agents_endpoint()