"""
Agent management API endpoints
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional
import uuid
from datetime import datetime

from models.agent_models import (
    AgentProfile, CreateAgentRequest, UpdateAgentRequest, 
    AgentResponse, AgentListResponse, PersonalityArchetype,
    generate_default_personality, RelationshipData
)
from pydantic import BaseModel
from typing import Dict, Any
from models.database import get_db_manager, agent_dao
from services.personality_service import PersonalityService
from services.validation_service import ValidationService

router = APIRouter()

# Initialize services
# In-memory storage for demo (replace with database later)
agents_storage = {}

class AgentCreateRequest(BaseModel):
    id: str
    name: str
    personality: Dict[str, Any]
    appearance: Dict[str, Any]
    voice: Dict[str, Any]
    relationship: Dict[str, Any]
    createdAt: str
    lastActive: str

@router.get("/")
async def get_agents():
    """Get all agents"""
    # Get from both memory and database
    memory_agents = list(agents_storage.values())
    
    try:
        db_agents = agent_dao.list_agents()
        return {
            "memory_agents": memory_agents,
            "database_agents": db_agents,
            "total_memory": len(memory_agents),
            "total_database": len(db_agents)
        }
    except Exception as e:
        return {
            "memory_agents": memory_agents,
            "database_agents": [],
            "total_memory": len(memory_agents),
            "total_database": 0,
            "error": str(e)
        }

@router.post("/")
async def create_agent(agent_data: AgentCreateRequest):
    """Create a new agent"""
    try:
        # Store the agent in both memory and database
        agents_storage[agent_data.id] = agent_data.dict()
        
        # Also store in database for persistence (map field names)
        db_data = agent_data.dict()
        db_data['created_at'] = db_data.pop('createdAt')
        db_data['last_active'] = db_data.pop('lastActive')
        agent_dao.create_agent(db_data)
        
        return {
            "success": True,
            "message": "Agent created successfully",
            "agent": agent_data.dict()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{agent_id}")
async def get_agent(agent_id: str):
    """Get specific agent"""
    # Check memory first
    if agent_id in agents_storage:
        return {"agent": agents_storage[agent_id]}
    
    # Check database
    try:
        agent = agent_dao.get_agent(agent_id)
        if agent:
            return {"agent": agent}
    except Exception as e:
        print(f"Database error: {e}")
    
    raise HTTPException(status_code=404, detail="Agent not found")

@router.put("/{agent_id}")
async def update_agent(agent_id: str, agent_data: AgentCreateRequest):
    """Update an agent"""
    if agent_id not in agents_storage:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    agents_storage[agent_id] = agent_data.dict()
    return {
        "success": True,
        "message": "Agent updated successfully",
        "agent": agent_data.dict()
    }

@router.delete("/{agent_id}")
async def delete_agent(agent_id: str):
    """Delete an agent"""
    if agent_id not in agents_storage:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    del agents_storage[agent_id]
    return {"success": True, "message": "Agent deleted successfully"}
personality_service = PersonalityService()
validation_service = ValidationService()

@router.post("/create", response_model=AgentResponse)
async def create_agent(request: CreateAgentRequest):
    """Create a new AI girlfriend agent"""
    try:
        # Generate unique ID
        agent_id = str(uuid.uuid4())
        
        # Validate personality consistency
        if not validation_service.validate_personality_consistency(request.personality):
            raise HTTPException(
                status_code=400, 
                detail="Personality traits contain contradictions. Please review your settings."
            )
        
        # Create default voice profile if not provided
        if not request.voice:
            from models.agent_models import VoiceProfile
            request.voice = VoiceProfile()
        
        # Create default relationship data
        from models.agent_models import RelationshipData
        relationship_data = RelationshipData()
        
        # Prepare agent data
        agent_data = {
            'id': agent_id,
            'name': request.name,
            'personality': request.personality.dict(),
            'appearance': request.appearance.dict(),
            'voice': request.voice.dict(),
            'relationship': relationship_data.dict(),
            'created_at': datetime.now().isoformat(),
            'last_active': datetime.now().isoformat()
        }
        
        # Save to database
        created_id = agent_dao.create_agent(agent_data)
        
        # Return response
        return AgentResponse(
            id=created_id,
            name=request.name,
            created_at=datetime.now(),
            last_active=datetime.now(),
            relationship_level=0
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create agent: {str(e)}")

@router.get("/list", response_model=AgentListResponse)
async def list_agents():
    """Get list of all agents"""
    try:
        agents_data = agent_dao.list_agents()
        
        agents = []
        for agent_data in agents_data:
            agents.append(AgentResponse(
                id=agent_data['id'],
                name=agent_data['name'],
                created_at=datetime.fromisoformat(agent_data['created_at']),
                last_active=datetime.fromisoformat(agent_data['last_active']),
                relationship_level=0  # Will be calculated from relationship data
            ))
        
        return AgentListResponse(
            agents=agents,
            total=len(agents)
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list agents: {str(e)}")

@router.get("/{agent_id}", response_model=AgentProfile)
async def get_agent(agent_id: str):
    """Get detailed agent profile"""
    try:
        agent_data = agent_dao.get_agent(agent_id)
        
        if not agent_data:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Convert to AgentProfile model
        agent_profile = AgentProfile(
            id=agent_data['id'],
            name=agent_data['name'],
            personality=agent_data['personality'],
            appearance=agent_data['appearance'],
            voice=agent_data['voice'],
            relationship=agent_data['relationship'],
            created_at=datetime.fromisoformat(agent_data['created_at']),
            last_active=datetime.fromisoformat(agent_data['last_active'])
        )
        
        return agent_profile
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get agent: {str(e)}")

@router.put("/{agent_id}", response_model=AgentResponse)
async def update_agent(agent_id: str, request: UpdateAgentRequest):
    """Update agent profile"""
    try:
        # Check if agent exists
        existing_agent = agent_dao.get_agent(agent_id)
        if not existing_agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Prepare updates
        updates = {}
        if request.name is not None:
            updates['name'] = request.name
        if request.personality is not None:
            # Validate personality consistency
            if not validation_service.validate_personality_consistency(request.personality):
                raise HTTPException(
                    status_code=400, 
                    detail="Personality traits contain contradictions"
                )
            updates['personality'] = request.personality.dict()
        if request.appearance is not None:
            updates['appearance'] = request.appearance.dict()
        if request.voice is not None:
            updates['voice'] = request.voice.dict()
        
        # Update last_active
        updates['last_active'] = datetime.now().isoformat()
        
        # Save updates
        success = agent_dao.update_agent(agent_id, updates)
        
        if not success:
            raise HTTPException(status_code=500, detail="Failed to update agent")
        
        # Return updated agent info
        return AgentResponse(
            id=agent_id,
            name=request.name or existing_agent['name'],
            created_at=datetime.fromisoformat(existing_agent['created_at']),
            last_active=datetime.now(),
            relationship_level=existing_agent['relationship'].get('level', 0)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update agent: {str(e)}")

@router.delete("/{agent_id}")
async def delete_agent(agent_id: str):
    """Delete agent (soft delete)"""
    try:
        # Check if agent exists
        existing_agent = agent_dao.get_agent(agent_id)
        if not existing_agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Soft delete
        success = agent_dao.delete_agent(agent_id)
        
        if not success:
            raise HTTPException(status_code=500, detail="Failed to delete agent")
        
        return {"message": "Agent deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete agent: {str(e)}")

@router.post("/{agent_id}/duplicate", response_model=AgentResponse)
async def duplicate_agent(agent_id: str, new_name: str):
    """Create a duplicate of an existing agent"""
    try:
        # Get original agent
        original_agent = agent_dao.get_agent(agent_id)
        if not original_agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Generate new ID
        new_agent_id = str(uuid.uuid4())
        
        # Prepare duplicate data
        duplicate_data = {
            'id': new_agent_id,
            'name': new_name,
            'personality': original_agent['personality'],
            'appearance': original_agent['appearance'],
            'voice': original_agent['voice'],
            'relationship': RelationshipData().dict(),  # Reset relationship
            'created_at': datetime.now().isoformat(),
            'last_active': datetime.now().isoformat()
        }
        
        # Create duplicate
        created_id = agent_dao.create_agent(duplicate_data)
        
        return AgentResponse(
            id=created_id,
            name=new_name,
            created_at=datetime.now(),
            last_active=datetime.now(),
            relationship_level=0
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to duplicate agent: {str(e)}")

@router.get("/{agent_id}/personality/presets")
async def get_personality_presets():
    """Get available personality presets"""
    try:
        presets = personality_service.get_personality_presets()
        return {"presets": presets}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get presets: {str(e)}")

@router.post("/{agent_id}/personality/generate")
async def generate_personality_from_archetype(agent_id: str, archetype: PersonalityArchetype):
    """Generate personality based on archetype"""
    try:
        personality = personality_service.generate_personality_from_archetype(archetype)
        return {"personality": personality.dict()}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate personality: {str(e)}")

@router.post("/{agent_id}/relationship/event")
async def add_relationship_event(agent_id: str, event_data: dict):
    """Add a relationship event"""
    try:
        # This would be implemented with relationship tracking
        # For now, return success
        return {"message": "Relationship event added"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to add relationship event: {str(e)}")

@router.get("/{agent_id}/stats")
async def get_agent_stats(agent_id: str):
    """Get agent statistics and analytics"""
    try:
        # Check if agent exists
        agent = agent_dao.get_agent(agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Calculate stats (placeholder implementation)
        stats = {
            "total_conversations": 0,
            "total_messages": 0,
            "relationship_level": agent['relationship'].get('level', 0),
            "intimacy_level": agent['relationship'].get('intimacy_level', 0),
            "trust_level": agent['relationship'].get('trust_level', 0),
            "days_since_creation": (datetime.now() - datetime.fromisoformat(agent['created_at'])).days,
            "last_interaction": agent['last_active'],
            "personality_evolution": {
                "traits_changed": 0,
                "major_shifts": 0,
                "stability_score": 95
            }
        }
        
        return stats
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get agent stats: {str(e)}")