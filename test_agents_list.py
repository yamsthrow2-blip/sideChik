#!/usr/bin/env python3
"""
Test script to check agents in database
"""

import requests
import json

def test_agents_list():
    """Test the agents list endpoint"""
    
    url = "http://localhost:8000/api/agents/"
    
    try:
        print("Getting agents list...")
        response = requests.get(url, timeout=10)
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Agents list retrieved!")
            print(f"Memory agents: {data.get('total_memory', 0)}")
            print(f"Database agents: {data.get('total_database', 0)}")
            
            if data.get('error'):
                print(f"Database error: {data['error']}")
            
            return True
        else:
            print(f"❌ Error: {response.status_code}")
            print(response.text)
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    test_agents_list()