#!/usr/bin/env python3
"""
Test script for agent creation
"""

import requests
import json
from datetime import datetime

def create_and_check_agent():
    """Create an agent and immediately check if it exists"""
    
    # Create agent
    create_url = "http://localhost:8000/api/agents/"
    
    agent_data = {
        "id": "test-simple-123",
        "name": "Simple Test Girl",
        "personality": {"test": "data"},
        "appearance": {"test": "data"},
        "voice": {"test": "data"},
        "relationship": {"test": "data"},
        "created_at": datetime.now().isoformat(),
        "last_active": datetime.now().isoformat()
    }
    
    try:
        print("Creating agent...")
        response = requests.post(create_url, json=agent_data, timeout=30)
        
        print(f"Create Status Code: {response.status_code}")
        print(f"Create Response: {response.text}")
        
        if response.status_code != 200:
            return False
        
        # Check if agent exists
        list_url = "http://localhost:8000/api/agents/"
        print("\nChecking agents list...")
        response = requests.get(list_url, timeout=10)
        
        print(f"List Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Memory agents: {data.get('total_memory', 0)}")
            print(f"Database agents: {data.get('total_database', 0)}")
            
            if data.get('error'):
                print(f"Database error: {data['error']}")
            
            # Try to get specific agent
            get_url = f"http://localhost:8000/api/agents/test-simple-123"
            print(f"\nTrying to get specific agent...")
            response = requests.get(get_url, timeout=10)
            print(f"Get Agent Status Code: {response.status_code}")
            print(f"Get Agent Response: {response.text}")
            
            return True
        
        return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    create_and_check_agent()