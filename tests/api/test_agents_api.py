"""
API tests for agents endpoints
"""

import pytest
import requests
import json
import time
from typing import Dict, Any

BASE_URL = "http://localhost:8000/api"

@pytest.fixture
def api_client():
    """API client fixture"""
    session = requests.Session()
    session.headers.update({'Content-Type': 'application/json'})
    return session

@pytest.fixture
def sample_agent_data():
    """Sample agent data for testing"""
    return {
        "name": "Test Agent",
        "personality": {
            "openness": 0.8,
            "extraversion": 0.7,
            "humor": 0.6
        },
        "appearance": {
            "physical": {
                "height": 170.0,
                "age": 25
            },
            "hair": {
                "color": "brown",
                "style": "wavy"
            }
        },
        "voice": {
            "voice_id": "test_voice",
            "pitch": 1.1
        },
        "nsfw_enabled": False
    }

class TestAgentsAPI:
    """Test agents API endpoints"""
    
    def test_api_health(self, api_client):
        """Test API health endpoint"""
        try:
            response = api_client.get(f"{BASE_URL}/health")
            assert response.status_code == 200
            data = response.json()
            assert data.get("status") == "healthy"
        except requests.exceptions.RequestException:
            pytest.skip("API not available")
    
    def test_get_agents_empty(self, api_client):
        """Test getting agents when none exist"""
        try:
            response = api_client.get(f"{BASE_URL}/agents")
            assert response.status_code == 200
            data = response.json()
            assert isinstance(data, list)
        except requests.exceptions.RequestException:
            pytest.skip("API not available")
    
    def test_create_agent(self, api_client, sample_agent_data):
        """Test creating a new agent"""
        try:
            response = api_client.post(
                f"{BASE_URL}/agents",
                json=sample_agent_data
            )
            
            if response.status_code == 422:
                # Validation error - check what's wrong
                error_data = response.json()
                pytest.fail(f"Validation error: {error_data}")
            
            assert response.status_code == 200
            data = response.json()
            
            assert data["name"] == sample_agent_data["name"]
            assert "id" in data
            assert "created_at" in data
            assert "updated_at" in data
            assert data["is_active"] is False
            
            # Verify personality data
            assert data["personality"]["openness"] == 0.8
            assert data["personality"]["extraversion"] == 0.7
            assert data["personality"]["humor"] == 0.6
            
            # Verify appearance data
            assert data["appearance"]["physical"]["height"] == 170.0
            assert data["appearance"]["physical"]["age"] == 25
            assert data["appearance"]["hair"]["color"] == "brown"
            
            # Verify voice data
            assert data["voice"]["voice_id"] == "test_voice"
            assert data["voice"]["pitch"] == 1.1
            
            return data["id"]  # Return agent ID for cleanup
            
        except requests.exceptions.RequestException:
            pytest.skip("API not available")
    
    def test_create_agent_minimal(self, api_client):
        """Test creating agent with minimal data"""
        try:
            minimal_data = {"name": "Minimal Agent"}
            
            response = api_client.post(
                f"{BASE_URL}/agents",
                json=minimal_data
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert data["name"] == "Minimal Agent"
            assert "id" in data
            assert "personality" in data
            assert "appearance" in data
            assert "voice" in data
            
            return data["id"]
            
        except requests.exceptions.RequestException:
            pytest.skip("API not available")
    
    def test_get_agent_by_id(self, api_client, sample_agent_data):
        """Test getting specific agent by ID"""
        try:
            # First create an agent
            create_response = api_client.post(
                f"{BASE_URL}/agents",
                json=sample_agent_data
            )
            
            if create_response.status_code != 200:
                pytest.skip("Could not create test agent")
            
            agent_id = create_response.json()["id"]
            
            # Now get the agent
            response = api_client.get(f"{BASE_URL}/agents/{agent_id}")
            assert response.status_code == 200
            
            data = response.json()
            assert data["id"] == agent_id
            assert data["name"] == sample_agent_data["name"]
            
        except requests.exceptions.RequestException:
            pytest.skip("API not available")
    
    def test_get_nonexistent_agent(self, api_client):
        """Test getting agent that doesn't exist"""
        try:
            fake_id = "nonexistent-agent-id"
            response = api_client.get(f"{BASE_URL}/agents/{fake_id}")
            assert response.status_code == 404
            
        except requests.exceptions.RequestException:
            pytest.skip("API not available")
    
    def test_update_agent(self, api_client, sample_agent_data):
        """Test updating an existing agent"""
        try:
            # First create an agent
            create_response = api_client.post(
                f"{BASE_URL}/agents",
                json=sample_agent_data
            )
            
            if create_response.status_code != 200:
                pytest.skip("Could not create test agent")
            
            agent_id = create_response.json()["id"]
            
            # Update the agent
            update_data = {
                "name": "Updated Agent Name",
                "personality": {
                    "openness": 0.9,
                    "extraversion": 0.8
                }
            }
            
            response = api_client.put(
                f"{BASE_URL}/agents/{agent_id}",
                json=update_data
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert data["name"] == "Updated Agent Name"
            assert data["personality"]["openness"] == 0.9
            assert data["personality"]["extraversion"] == 0.8
            
        except requests.exceptions.RequestException:
            pytest.skip("API not available")
    
    def test_activate_agent(self, api_client, sample_agent_data):
        """Test activating an agent"""
        try:
            # First create an agent
            create_response = api_client.post(
                f"{BASE_URL}/agents",
                json=sample_agent_data
            )
            
            if create_response.status_code != 200:
                pytest.skip("Could not create test agent")
            
            agent_id = create_response.json()["id"]
            
            # Activate the agent
            response = api_client.post(f"{BASE_URL}/agents/{agent_id}/activate")
            assert response.status_code == 200
            
            data = response.json()
            assert "message" in data
            assert "successfully" in data["message"].lower()
            
            # Verify agent is activated
            get_response = api_client.get(f"{BASE_URL}/agents/{agent_id}")
            if get_response.status_code == 200:
                agent_data = get_response.json()
                assert agent_data["is_active"] is True
            
        except requests.exceptions.RequestException:
            pytest.skip("API not available")
    
    def test_export_agent(self, api_client, sample_agent_data):
        """Test exporting agent configuration"""
        try:
            # First create an agent
            create_response = api_client.post(
                f"{BASE_URL}/agents",
                json=sample_agent_data
            )
            
            if create_response.status_code != 200:
                pytest.skip("Could not create test agent")
            
            agent_id = create_response.json()["id"]
            
            # Export the agent
            response = api_client.get(f"{BASE_URL}/agents/{agent_id}/export")
            assert response.status_code == 200
            
            data = response.json()
            assert data["name"] == sample_agent_data["name"]
            assert "personality" in data
            assert "appearance" in data
            assert "voice" in data
            assert "exported_at" in data
            assert "version" in data
            
        except requests.exceptions.RequestException:
            pytest.skip("API not available")
    
    def test_import_agent(self, api_client):
        """Test importing agent configuration"""
        try:
            import_data = {
                "name": "Imported Agent",
                "personality": {
                    "openness": 0.7,
                    "extraversion": 0.6
                },
                "appearance": {
                    "physical": {
                        "height": 165.0
                    }
                },
                "voice": {
                    "voice_id": "imported_voice"
                },
                "nsfw_enabled": False,
                "version": "1.0"
            }
            
            response = api_client.post(
                f"{BASE_URL}/agents/import",
                json=import_data
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert data["name"] == "Imported Agent"
            assert data["personality"]["openness"] == 0.7
            assert data["personality"]["extraversion"] == 0.6
            assert data["appearance"]["physical"]["height"] == 165.0
            assert data["voice"]["voice_id"] == "imported_voice"
            
        except requests.exceptions.RequestException:
            pytest.skip("API not available")
    
    def test_duplicate_agent(self, api_client, sample_agent_data):
        """Test duplicating an existing agent"""
        try:
            # First create an agent
            create_response = api_client.post(
                f"{BASE_URL}/agents",
                json=sample_agent_data
            )
            
            if create_response.status_code != 200:
                pytest.skip("Could not create test agent")
            
            agent_id = create_response.json()["id"]
            
            # Duplicate the agent
            response = api_client.post(
                f"{BASE_URL}/agents/{agent_id}/duplicate",
                params={"new_name": "Duplicated Agent"}
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert data["name"] == "Duplicated Agent"
            assert data["id"] != agent_id  # Should have different ID
            assert data["personality"]["openness"] == sample_agent_data["personality"]["openness"]
            
        except requests.exceptions.RequestException:
            pytest.skip("API not available")
    
    def test_delete_agent(self, api_client, sample_agent_data):
        """Test deleting an agent"""
        try:
            # First create an agent
            create_response = api_client.post(
                f"{BASE_URL}/agents",
                json=sample_agent_data
            )
            
            if create_response.status_code != 200:
                pytest.skip("Could not create test agent")
            
            agent_id = create_response.json()["id"]
            
            # Delete the agent
            response = api_client.delete(f"{BASE_URL}/agents/{agent_id}")
            assert response.status_code == 200
            
            data = response.json()
            assert "message" in data
            assert "successfully" in data["message"].lower()
            
            # Verify agent is deleted
            get_response = api_client.get(f"{BASE_URL}/agents/{agent_id}")
            assert get_response.status_code == 404
            
        except requests.exceptions.RequestException:
            pytest.skip("API not available")

class TestAgentsAPIValidation:
    """Test API validation and error handling"""
    
    def test_create_agent_invalid_name(self, api_client):
        """Test creating agent with invalid name"""
        try:
            # Empty name
            response = api_client.post(
                f"{BASE_URL}/agents",
                json={"name": ""}
            )
            assert response.status_code == 422
            
            # Name too long
            response = api_client.post(
                f"{BASE_URL}/agents",
                json={"name": "x" * 101}
            )
            assert response.status_code == 422
            
        except requests.exceptions.RequestException:
            pytest.skip("API not available")
    
    def test_create_agent_invalid_personality(self, api_client):
        """Test creating agent with invalid personality values"""
        try:
            # Personality value out of range
            response = api_client.post(
                f"{BASE_URL}/agents",
                json={
                    "name": "Test Agent",
                    "personality": {
                        "openness": 1.5  # > 1.0
                    }
                }
            )
            assert response.status_code == 422
            
            response = api_client.post(
                f"{BASE_URL}/agents",
                json={
                    "name": "Test Agent",
                    "personality": {
                        "extraversion": -0.1  # < 0.0
                    }
                }
            )
            assert response.status_code == 422
            
        except requests.exceptions.RequestException:
            pytest.skip("API not available")
    
    def test_create_agent_invalid_appearance(self, api_client):
        """Test creating agent with invalid appearance values"""
        try:
            # Height out of range
            response = api_client.post(
                f"{BASE_URL}/agents",
                json={
                    "name": "Test Agent",
                    "appearance": {
                        "physical": {
                            "height": 100.0  # Too short
                        }
                    }
                }
            )
            assert response.status_code == 422
            
        except requests.exceptions.RequestException:
            pytest.skip("API not available")
    
    def test_malformed_json(self, api_client):
        """Test API with malformed JSON"""
        try:
            response = api_client.post(
                f"{BASE_URL}/agents",
                data="invalid json",
                headers={'Content-Type': 'application/json'}
            )
            assert response.status_code == 422
            
        except requests.exceptions.RequestException:
            pytest.skip("API not available")

class TestAgentsAPIPerformance:
    """Test API performance"""
    
    def test_create_agent_response_time(self, api_client, sample_agent_data):
        """Test agent creation response time"""
        try:
            start_time = time.time()
            
            response = api_client.post(
                f"{BASE_URL}/agents",
                json=sample_agent_data
            )
            
            end_time = time.time()
            response_time = end_time - start_time
            
            # Should respond within 2 seconds
            assert response_time < 2.0, f"Response time too slow: {response_time}s"
            
            if response.status_code == 200:
                # Cleanup
                agent_id = response.json()["id"]
                api_client.delete(f"{BASE_URL}/agents/{agent_id}")
            
        except requests.exceptions.RequestException:
            pytest.skip("API not available")
    
    def test_get_agents_response_time(self, api_client):
        """Test getting agents list response time"""
        try:
            start_time = time.time()
            
            response = api_client.get(f"{BASE_URL}/agents")
            
            end_time = time.time()
            response_time = end_time - start_time
            
            # Should respond within 1 second
            assert response_time < 1.0, f"Response time too slow: {response_time}s"
            assert response.status_code == 200
            
        except requests.exceptions.RequestException:
            pytest.skip("API not available")

if __name__ == '__main__':
    pytest.main([__file__, '-v'])