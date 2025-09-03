"""
WebSocket manager for real-time communication
"""

from fastapi import WebSocket, WebSocketDisconnect
from typing import Dict, List, Any, Optional
import json
import asyncio
from datetime import datetime
import uuid

class WebSocketManager:
    def __init__(self):
        # Store active connections by agent_id
        self.active_connections: Dict[str, WebSocket] = {}
        # Store connection metadata
        self.connection_metadata: Dict[str, Dict[str, Any]] = {}
        
    async def connect(self, websocket: WebSocket, agent_id: str):
        """Accept WebSocket connection and store it"""
        await websocket.accept()
        
        # Close existing connection for this agent if any
        if agent_id in self.active_connections:
            try:
                await self.active_connections[agent_id].close()
            except:
                pass
        
        # Store new connection
        self.active_connections[agent_id] = websocket
        self.connection_metadata[agent_id] = {
            "connected_at": datetime.now(),
            "last_activity": datetime.now(),
            "message_count": 0
        }
        
        # Send connection confirmation
        await self.send_message(agent_id, {
            "type": "connection_established",
            "agent_id": agent_id,
            "timestamp": datetime.now().isoformat(),
            "message": "WebSocket connection established"
        })
        
        print(f"WebSocket connected for agent: {agent_id}")
    
    def disconnect(self, agent_id: str):
        """Remove WebSocket connection"""
        if agent_id in self.active_connections:
            del self.active_connections[agent_id]
        
        if agent_id in self.connection_metadata:
            del self.connection_metadata[agent_id]
        
        print(f"WebSocket disconnected for agent: {agent_id}")
    
    async def send_message(self, agent_id: str, message: Dict[str, Any]):
        """Send message to specific agent connection"""
        if agent_id in self.active_connections:
            try:
                await self.active_connections[agent_id].send_text(json.dumps(message))
                
                # Update metadata
                if agent_id in self.connection_metadata:
                    self.connection_metadata[agent_id]["last_activity"] = datetime.now()
                    self.connection_metadata[agent_id]["message_count"] += 1
                
            except Exception as e:
                print(f"Error sending message to {agent_id}: {e}")
                # Remove broken connection
                self.disconnect(agent_id)
    
    async def broadcast_message(self, message: Dict[str, Any], exclude_agent: Optional[str] = None):
        """Broadcast message to all connected agents"""
        disconnected_agents = []
        
        for agent_id, websocket in self.active_connections.items():
            if exclude_agent and agent_id == exclude_agent:
                continue
            
            try:
                await websocket.send_text(json.dumps(message))
            except Exception as e:
                print(f"Error broadcasting to {agent_id}: {e}")
                disconnected_agents.append(agent_id)
        
        # Clean up disconnected agents
        for agent_id in disconnected_agents:
            self.disconnect(agent_id)
    
    async def handle_message(self, agent_id: str, data: Dict[str, Any]):
        """Handle incoming WebSocket message"""
        try:
            message_type = data.get("type", "unknown")
            
            # Update activity
            if agent_id in self.connection_metadata:
                self.connection_metadata[agent_id]["last_activity"] = datetime.now()
            
            # Route message based on type
            if message_type == "ping":
                await self.handle_ping(agent_id, data)
            
            elif message_type == "voice_input":
                await self.handle_voice_input(agent_id, data)
            
            elif message_type == "typing_indicator":
                await self.handle_typing_indicator(agent_id, data)
            
            elif message_type == "chat_message":
                await self.handle_chat_message(agent_id, data)
            
            elif message_type == "image_request":
                await self.handle_image_request(agent_id, data)
            
            elif message_type == "context_update":
                await self.handle_context_update(agent_id, data)
            
            else:
                await self.send_message(agent_id, {
                    "type": "error",
                    "message": f"Unknown message type: {message_type}",
                    "timestamp": datetime.now().isoformat()
                })
        
        except Exception as e:
            print(f"Error handling message from {agent_id}: {e}")
            await self.send_message(agent_id, {
                "type": "error",
                "message": f"Error processing message: {str(e)}",
                "timestamp": datetime.now().isoformat()
            })
    
    async def handle_ping(self, agent_id: str, data: Dict[str, Any]):
        """Handle ping message"""
        await self.send_message(agent_id, {
            "type": "pong",
            "timestamp": datetime.now().isoformat(),
            "original_timestamp": data.get("timestamp")
        })
    
    async def handle_voice_input(self, agent_id: str, data: Dict[str, Any]):
        """Handle voice input message"""
        try:
            # Extract voice data
            audio_data = data.get("audio_data")
            if not audio_data:
                raise ValueError("No audio data provided")
            
            # Send processing status
            await self.send_message(agent_id, {
                "type": "voice_processing",
                "status": "processing",
                "message": "Processing voice input...",
                "timestamp": datetime.now().isoformat()
            })
            
            # Process voice to text (placeholder)
            # In real implementation, this would call the voice processing service
            text_result = await self.process_voice_to_text(audio_data)
            
            # Send transcription result
            await self.send_message(agent_id, {
                "type": "voice_transcription",
                "text": text_result["text"],
                "confidence": text_result["confidence"],
                "timestamp": datetime.now().isoformat()
            })
            
            # Generate AI response (placeholder)
            ai_response = await self.generate_ai_response(agent_id, text_result["text"])
            
            # Generate voice response
            voice_response = await self.generate_voice_response(agent_id, ai_response["text"])
            
            # Send complete response
            await self.send_message(agent_id, {
                "type": "voice_response",
                "text": ai_response["text"],
                "audio_data": voice_response["audio_data"],
                "duration": voice_response["duration"],
                "timestamp": datetime.now().isoformat()
            })
        
        except Exception as e:
            await self.send_message(agent_id, {
                "type": "voice_error",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
    
    async def handle_typing_indicator(self, agent_id: str, data: Dict[str, Any]):
        """Handle typing indicator"""
        is_typing = data.get("is_typing", False)
        
        # Could broadcast to other connections or update UI state
        # For now, just acknowledge
        await self.send_message(agent_id, {
            "type": "typing_acknowledged",
            "is_typing": is_typing,
            "timestamp": datetime.now().isoformat()
        })
    
    async def handle_chat_message(self, agent_id: str, data: Dict[str, Any]):
        """Handle chat message"""
        try:
            message = data.get("message", "")
            conversation_id = data.get("conversation_id")
            
            # Send processing status
            await self.send_message(agent_id, {
                "type": "message_processing",
                "status": "processing",
                "timestamp": datetime.now().isoformat()
            })
            
            # Generate AI response (placeholder)
            ai_response = await self.generate_ai_response(agent_id, message, conversation_id)
            
            # Send response
            await self.send_message(agent_id, {
                "type": "chat_response",
                "message_id": ai_response["message_id"],
                "conversation_id": ai_response["conversation_id"],
                "response": ai_response["text"],
                "metadata": ai_response.get("metadata", {}),
                "timestamp": datetime.now().isoformat()
            })
        
        except Exception as e:
            await self.send_message(agent_id, {
                "type": "chat_error",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
    
    async def handle_image_request(self, agent_id: str, data: Dict[str, Any]):
        """Handle image generation request using async queue"""
        try:
            from services.image_queue_service import get_image_queue_service, ImageGenerationRequest, QueuePriority
            
            # Extract request parameters
            prompt = data.get("prompt", "")
            settings = data.get("settings", {})
            
            # Create image generation request
            request = ImageGenerationRequest(
                id=str(uuid.uuid4()),
                agent_id=agent_id,
                prompt=prompt,
                negative_prompt=settings.get("negative_prompt"),
                width=settings.get("width", 768),
                height=settings.get("height", 1024),
                steps=settings.get("steps", 50),
                guidance_scale=settings.get("guidance_scale", 7.5),
                seed=settings.get("seed"),
                nsfw=settings.get("nsfw", False),
                style=settings.get("style"),
                quality=settings.get("quality", "standard"),
                use_character_consistency=settings.get("use_character_consistency", True),
                lora_configs=settings.get("lora_configs"),
                priority=QueuePriority.NORMAL
            )
            
            # Queue the request
            queue_service = get_image_queue_service()
            request_id = await queue_service.queue_image_generation(request)
            
            # Send queued status
            await self.send_message(agent_id, {
                "type": "image_queued",
                "request_id": request_id,
                "status": "queued",
                "message": "Image generation queued",
                "queue_position": len(queue_service.queue),
                "timestamp": datetime.now().isoformat()
            })
            
        except Exception as e:
            await self.send_message(agent_id, {
                "type": "image_error",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
    
    async def handle_context_update(self, agent_id: str, data: Dict[str, Any]):
        """Handle conversation context update"""
        context = data.get("context", {})
        
        # Update context (placeholder)
        # In real implementation, this would update the conversation context
        
        await self.send_message(agent_id, {
            "type": "context_updated",
            "context": context,
            "timestamp": datetime.now().isoformat()
        })
    
    def get_connection_stats(self) -> Dict[str, Any]:
        """Get WebSocket connection statistics"""
        return {
            "total_connections": len(self.active_connections),
            "active_agents": list(self.active_connections.keys()),
            "connection_metadata": self.connection_metadata
        }
    
    async def notify_image_progress(self, agent_id: str, request_id: str, progress: float):
        """Notify client of image generation progress"""
        await self.send_message(agent_id, {
            "type": "image_progress",
            "request_id": request_id,
            "progress": progress,
            "message": f"Generating image... {int(progress * 100)}%",
            "timestamp": datetime.now().isoformat()
        })
    
    async def notify_image_completion(self, agent_id: str, request_id: str, result: Dict[str, Any]):
        """Notify client of image generation completion"""
        await self.send_message(agent_id, {
            "type": "image_completed",
            "request_id": request_id,
            "image_id": result.get("image_id"),
            "image_data": result.get("image_data"),
            "file_path": result.get("file_path"),
            "processing_time": result.get("processing_time"),
            "timestamp": datetime.now().isoformat()
        })
    
    async def notify_image_error(self, agent_id: str, request_id: str, error: str):
        """Notify client of image generation error"""
        await self.send_message(agent_id, {
            "type": "image_failed",
            "request_id": request_id,
            "error": error,
            "timestamp": datetime.now().isoformat()
        })
    
    # Placeholder helper methods (to be implemented in later tasks)
    async def process_voice_to_text(self, audio_data: str) -> Dict[str, Any]:
        """Process voice to text using advanced service"""
        try:
            from services.voice_processing_service import get_voice_processing_service
            
            voice_service = get_voice_processing_service()
            result = await voice_service.speech_to_text(audio_data)
            
            return {
                "text": result.get('text', ''),
                "confidence": result.get('confidence', 0.0)
            }
            
        except Exception as e:
            logger.error(f"Voice to text processing failed: {e}")
            return {
                "text": "",
                "confidence": 0.0
            }
    
    async def generate_voice_response(self, agent_id: str, text: str) -> Dict[str, Any]:
        """Generate voice response using advanced service"""
        try:
            from services.voice_processing_service import get_voice_processing_service
            
            voice_service = get_voice_processing_service()
            result = await voice_service.text_to_speech(text, agent_id)
            
            return {
                "audio_data": result.get('audio_data', ''),
                "duration": result.get('duration', 0.0)
            }
            
        except Exception as e:
            logger.error(f"Voice response generation failed: {e}")
            return {
                "audio_data": "",
                "duration": 0.0
            }
    
    async def generate_ai_response(self, agent_id: str, message: str, conversation_id: Optional[str] = None) -> Dict[str, Any]:
        """Generate AI response using model engine"""
        try:
            from services.model_engine import get_model_engine
            
            model_engine = get_model_engine()
            
            # Generate response using the advanced model engine
            result = await model_engine.generate_response(
                agent_id=agent_id,
                user_input=message,
                conversation_id=conversation_id,
                context=None
            )
            
            return {
                "message_id": str(uuid.uuid4()),
                "conversation_id": conversation_id or str(uuid.uuid4()),
                "text": result.get('response', 'I apologize, but I had trouble generating a response.'),
                "metadata": {
                    "model": result.get('model_used', 'unknown'),
                    "generation_time": result.get('inference_time', 0),
                    "personality_consistency": result.get('personality_consistency', 0.8)
                }
            }
            
        except Exception as e:
            # Fallback response
            from models.database import agent_dao
            agent = agent_dao.get_agent(agent_id)
            
            if agent:
                personality = agent.get('personality', {})
                archetype = personality.get('primary_archetype', 'caring')
                
                fallback_responses = {
                    'shy': "*looks down nervously* I'm sorry, I'm having trouble finding the right words right now...",
                    'confident': "I'm experiencing some technical difficulties, but I'm still here for you.",
                    'playful': "*giggles nervously* Oops! My brain seems to be taking a little break. Give me a moment? 😅",
                    'intellectual': "I appear to be experiencing some cognitive processing issues at the moment.",
                    'caring': "I'm so sorry, sweetie. I'm having some trouble right now, but I'm still here with you."
                }
                
                response_text = fallback_responses.get(archetype, "I'm having some technical difficulties, but I'm still here.")
            else:
                response_text = "I'm here and ready to chat with you!"
            
            return {
                "message_id": str(uuid.uuid4()),
                "conversation_id": conversation_id or str(uuid.uuid4()),
                "text": response_text,
                "metadata": {
                    "model": "fallback",
                    "generation_time": 0.1,
                    "error": str(e)
                }
            }
    
    async def generate_image(self, agent_id: str, prompt: str, settings: Dict[str, Any]) -> Dict[str, Any]:
        """Generate image (placeholder)"""
        await asyncio.sleep(2.0)  # Simulate processing time
        
        return {
            "image_id": str(uuid.uuid4()),
            "image_data": "base64_encoded_image_placeholder"
        }