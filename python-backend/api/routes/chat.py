"""
Chat API endpoints for conversation management
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime

from models.database import get_db_manager, conversation_dao, agent_dao
from pydantic import BaseModel
from typing import List, Dict, Any

router = APIRouter()

# Request/Response Models
class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    agent_id: str
    message: str
    conversation_history: List[ChatMessage] = []

@router.post("/")
async def chat_with_agent(request: ChatRequest):
    """Chat with an agent"""
    try:
        # Simple response for testing - replace with actual AI model later
        responses = [
            f"Hello! I'm excited to chat with you! What would you like to talk about?",
            f"That's interesting! Tell me more about that.",
            f"I really enjoy our conversations. How are you feeling today?",
            f"You seem like such a wonderful person. I'm glad we're talking!",
            f"I love learning new things from you. What's on your mind?"
        ]
        
        import random
        response = random.choice(responses)
        
        return {
            "success": True,
            "response": response,
            "agent_id": request.agent_id
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
class ChatMessage(BaseModel):
    content: str
    type: str = "text"  # text, voice, image
    metadata: Optional[Dict[str, Any]] = None
    nsfw: bool = False

class ChatRequest(BaseModel):
    agent_id: str
    message: ChatMessage
    conversation_id: Optional[str] = None
    context: Optional[Dict[str, Any]] = None

class ChatResponse(BaseModel):
    message_id: str
    conversation_id: str
    response: str
    agent_id: str
    timestamp: datetime
    metadata: Optional[Dict[str, Any]] = None
    context: Optional[Dict[str, Any]] = None

class ConversationSummary(BaseModel):
    id: str
    agent_id: str
    title: str
    last_message_at: datetime
    message_count: int
    tags: List[str]

class ConversationHistory(BaseModel):
    conversation: ConversationSummary
    messages: List[Dict[str, Any]]

@router.post("/send", response_model=ChatResponse)
async def send_message(request: ChatRequest):
    """Send a message to an agent and get response"""
    try:
        # Verify agent exists
        agent = agent_dao.get_agent(request.agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Create or get conversation
        conversation_id = request.conversation_id
        if not conversation_id:
            conversation_id = str(uuid.uuid4())
            # Create new conversation
            conversation_data = {
                'id': conversation_id,
                'agent_id': request.agent_id,
                'title': f"Chat with {agent['name']}",
                'started_at': datetime.now().isoformat(),
                'last_message_at': datetime.now().isoformat(),
                'context': request.context or {},
                'tags': []
            }
            conversation_dao.create_conversation(conversation_data)
        
        # Store user message
        user_message_id = str(uuid.uuid4())
        user_message_data = {
            'id': user_message_id,
            'conversation_id': conversation_id,
            'agent_id': request.agent_id,
            'type': request.message.type,
            'sender': 'user',
            'content': request.message.content,
            'metadata': request.message.metadata or {},
            'timestamp': datetime.now().isoformat(),
            'nsfw': request.message.nsfw
        }
        conversation_dao.add_message(user_message_data)
        
        # Generate AI response (placeholder - will be implemented in model engine task)
        ai_response = await generate_ai_response(
            agent_id=request.agent_id,
            user_message=request.message.content,
            conversation_id=conversation_id,
            context=request.context
        )
        
        # Store AI response
        ai_message_id = str(uuid.uuid4())
        ai_message_data = {
            'id': ai_message_id,
            'conversation_id': conversation_id,
            'agent_id': request.agent_id,
            'type': 'text',
            'sender': 'agent',
            'content': ai_response['content'],
            'metadata': ai_response.get('metadata', {}),
            'timestamp': datetime.now().isoformat(),
            'nsfw': ai_response.get('nsfw', False)
        }
        conversation_dao.add_message(ai_message_data)
        
        # Update agent last_active
        agent_dao.update_agent(request.agent_id, {
            'last_active': datetime.now().isoformat()
        })
        
        return ChatResponse(
            message_id=ai_message_id,
            conversation_id=conversation_id,
            response=ai_response['content'],
            agent_id=request.agent_id,
            timestamp=datetime.now(),
            metadata=ai_response.get('metadata'),
            context=ai_response.get('context')
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to send message: {str(e)}")

@router.get("/{agent_id}/conversations", response_model=List[ConversationSummary])
async def get_conversations(agent_id: str, limit: int = 20, offset: int = 0):
    """Get conversation list for an agent"""
    try:
        # Verify agent exists
        agent = agent_dao.get_agent(agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Get conversations (placeholder implementation)
        conversations = []
        
        return conversations
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get conversations: {str(e)}")

@router.get("/{agent_id}/conversations/{conversation_id}", response_model=ConversationHistory)
async def get_conversation_history(agent_id: str, conversation_id: str):
    """Get full conversation history"""
    try:
        # Verify agent exists
        agent = agent_dao.get_agent(agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Get conversation history (placeholder implementation)
        conversation_summary = ConversationSummary(
            id=conversation_id,
            agent_id=agent_id,
            title=f"Chat with {agent['name']}",
            last_message_at=datetime.now(),
            message_count=0,
            tags=[]
        )
        
        messages = []
        
        return ConversationHistory(
            conversation=conversation_summary,
            messages=messages
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get conversation history: {str(e)}")

@router.delete("/{agent_id}/conversations/{conversation_id}")
async def delete_conversation(agent_id: str, conversation_id: str):
    """Delete a conversation"""
    try:
        # Verify agent exists
        agent = agent_dao.get_agent(agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Delete conversation (placeholder implementation)
        return {"message": "Conversation deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete conversation: {str(e)}")

@router.post("/{agent_id}/conversations/{conversation_id}/archive")
async def archive_conversation(agent_id: str, conversation_id: str):
    """Archive a conversation"""
    try:
        # Verify agent exists
        agent = agent_dao.get_agent(agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Archive conversation (placeholder implementation)
        return {"message": "Conversation archived successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to archive conversation: {str(e)}")

@router.get("/{agent_id}/memory/search")
async def search_memory(agent_id: str, query: str, limit: int = 10):
    """Search conversation memory"""
    try:
        # Verify agent exists
        agent = agent_dao.get_agent(agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Search memory (placeholder implementation)
        results = []
        
        return {"query": query, "results": results}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to search memory: {str(e)}")

@router.post("/{agent_id}/context/update")
async def update_conversation_context(agent_id: str, conversation_id: str, context: Dict[str, Any]):
    """Update conversation context"""
    try:
        # Verify agent exists
        agent = agent_dao.get_agent(agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Update context (placeholder implementation)
        return {"message": "Context updated successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update context: {str(e)}")

# Helper function for AI response generation using model engine
async def generate_ai_response(agent_id: str, user_message: str, conversation_id: str, context: Optional[Dict] = None) -> Dict[str, Any]:
    """Generate AI response using the model engine"""
    
    try:
        from services.model_engine import get_model_engine
        
        model_engine = get_model_engine()
        
        # Generate response using the advanced model engine
        result = await model_engine.generate_response(
            agent_id=agent_id,
            user_input=user_message,
            conversation_id=conversation_id,
            context=context
        )
        
        return {
            'content': result.get('response', 'I apologize, but I had trouble generating a response.'),
            'metadata': {
                'model_used': result.get('model_used', 'unknown'),
                'inference_time': result.get('inference_time', 0),
                'personality_consistency': result.get('personality_consistency', 0.8),
                'context_relevance': result.get('context_relevance', 0),
                'generation_time': datetime.now().isoformat()
            },
            'nsfw': result.get('nsfw_detected', False),
            'context': context or {}
        }
        
    except Exception as e:
        # Fallback to simple response if model engine fails
        agent = agent_dao.get_agent(agent_id)
        if agent:
            personality = agent['personality']
            archetype = personality.get('primary_archetype', 'caring')
            
            fallback_responses = {
                'shy': "*looks down nervously* I'm sorry, I'm having trouble finding the right words right now...",
                'confident': "I'm experiencing some technical difficulties, but I'm still here for you.",
                'playful': "*giggles nervously* Oops! My brain seems to be taking a little break. Give me a moment? 😅",
                'intellectual': "I appear to be experiencing some cognitive processing issues at the moment.",
                'caring': "I'm so sorry, sweetie. I'm having some trouble right now, but I'm still here with you."
            }
            
            fallback_response = fallback_responses.get(archetype, "I'm having some technical difficulties, but I'm still here.")
            
            return {
                'content': fallback_response,
                'metadata': {
                    'model_used': 'fallback',
                    'error': str(e),
                    'generation_time': datetime.now().isoformat()
                },
                'nsfw': False,
                'context': context or {}
            }
        else:
            return {
                'content': "I'm sorry, I'm having trouble responding right now. Could you try again?",
                'metadata': {
                    'model_used': 'error_fallback',
                    'error': str(e),
                    'generation_time': datetime.now().isoformat()
                },
                'nsfw': False,
                'context': context or {}
            }