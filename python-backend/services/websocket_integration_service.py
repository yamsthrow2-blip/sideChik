"""
WebSocket Integration Service for Image Queue
Connects the image queue service with WebSocket notifications
"""

import asyncio
import logging
from typing import Dict, Any, Optional
from services.image_queue_service import get_image_queue_service
from api.websocket import WebSocketManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WebSocketIntegrationService:
    """Service to integrate image queue with WebSocket notifications"""
    
    def __init__(self, websocket_manager: WebSocketManager):
        self.websocket_manager = websocket_manager
        self.queue_service = get_image_queue_service()
        self.initialized = False
        
        # Setup callbacks
        self._setup_queue_callbacks()
    
    def _setup_queue_callbacks(self):
        """Setup callbacks for queue events"""
        if not self.initialized:
            # Add completion callback
            self.queue_service.add_completion_callback(self._on_image_completion)
            
            # Add progress callback
            self.queue_service.add_progress_callback(self._on_image_progress)
            
            # Add error callback
            self.queue_service.add_error_callback(self._on_image_error)
            
            self.initialized = True
            logger.info("WebSocket integration callbacks setup complete")
    
    def _on_image_completion(self, request_id: str, result: Dict[str, Any]):
        """Handle image generation completion"""
        try:
            agent_id = result.get('agent_id')
            if agent_id:
                # Create async task to send notification
                asyncio.create_task(
                    self.websocket_manager.notify_image_completion(agent_id, request_id, result)
                )
                logger.info(f"Sent completion notification for request {request_id} to agent {agent_id}")
        except Exception as e:
            logger.error(f"Error sending completion notification: {e}")
    
    def _on_image_progress(self, request_id: str, progress: float):
        """Handle image generation progress update"""
        try:
            # Get request details to find agent_id
            queue_status = self.queue_service.get_queue_status(request_id)
            if queue_status and queue_status.get('request'):
                agent_id = queue_status['request'].get('agent_id')
                if agent_id:
                    # Create async task to send notification
                    asyncio.create_task(
                        self.websocket_manager.notify_image_progress(agent_id, request_id, progress)
                    )
        except Exception as e:
            logger.error(f"Error sending progress notification: {e}")
    
    def _on_image_error(self, request_id: str, error: str):
        """Handle image generation error"""
        try:
            # Get request details to find agent_id
            queue_status = self.queue_service.get_queue_status(request_id)
            if queue_status and queue_status.get('request'):
                agent_id = queue_status['request'].get('agent_id')
                if agent_id:
                    # Create async task to send notification
                    asyncio.create_task(
                        self.websocket_manager.notify_image_error(agent_id, request_id, error)
                    )
                    logger.info(f"Sent error notification for request {request_id} to agent {agent_id}")
        except Exception as e:
            logger.error(f"Error sending error notification: {e}")
    
    async def queue_image_request(self, agent_id: str, request_data: Dict[str, Any]) -> str:
        """Queue an image generation request with WebSocket integration"""
        from services.image_queue_service import ImageGenerationRequest, QueuePriority
        import uuid
        
        # Create image generation request
        request = ImageGenerationRequest(
            id=str(uuid.uuid4()),
            agent_id=agent_id,
            prompt=request_data.get("prompt", ""),
            negative_prompt=request_data.get("negative_prompt"),
            width=request_data.get("width", 768),
            height=request_data.get("height", 1024),
            steps=request_data.get("steps", 50),
            guidance_scale=request_data.get("guidance_scale", 7.5),
            seed=request_data.get("seed"),
            nsfw=request_data.get("nsfw", False),
            style=request_data.get("style"),
            quality=request_data.get("quality", "standard"),
            use_character_consistency=request_data.get("use_character_consistency", True),
            lora_configs=request_data.get("lora_configs"),
            priority=QueuePriority(request_data.get("priority", QueuePriority.NORMAL.value))
        )
        
        # Queue the request
        request_id = await self.queue_service.queue_image_generation(request)
        
        # Send initial queued notification
        queue_info = self.queue_service.get_queue_info()
        await self.websocket_manager.send_message(agent_id, {
            "type": "image_queued",
            "request_id": request_id,
            "status": "queued",
            "message": "Image generation queued",
            "queue_position": queue_info['queue_length'],
            "estimated_wait_time": self._estimate_wait_time(queue_info),
            "timestamp": request.created_at.isoformat()
        })
        
        return request_id
    
    def _estimate_wait_time(self, queue_info: Dict[str, Any]) -> int:
        """Estimate wait time in seconds based on queue status"""
        queue_length = queue_info.get('queue_length', 0)
        processing_count = queue_info.get('processing_count', 0)
        avg_processing_time = queue_info.get('statistics', {}).get('average_processing_time', 60.0)
        max_concurrent = queue_info.get('max_concurrent_jobs', 2)
        
        if queue_length == 0:
            return 0
        
        # Simple estimation: (queue items / concurrent workers) * average time
        available_workers = max(1, max_concurrent - processing_count)
        estimated_time = (queue_length / available_workers) * avg_processing_time
        
        return int(estimated_time)
    
    async def get_request_status(self, request_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a request"""
        return self.queue_service.get_queue_status(request_id)
    
    async def cancel_request(self, request_id: str) -> bool:
        """Cancel a request"""
        return self.queue_service.cancel_request(request_id)
    
    def get_queue_stats(self) -> Dict[str, Any]:
        """Get queue statistics"""
        return self.queue_service.get_queue_info()

# Global service instance
_websocket_integration_service: Optional[WebSocketIntegrationService] = None

def get_websocket_integration_service(websocket_manager: WebSocketManager) -> WebSocketIntegrationService:
    """Get or create the global WebSocket integration service instance"""
    global _websocket_integration_service
    
    if _websocket_integration_service is None:
        _websocket_integration_service = WebSocketIntegrationService(websocket_manager)
    
    return _websocket_integration_service

def initialize_websocket_integration(websocket_manager: WebSocketManager):
    """Initialize WebSocket integration with the provided manager"""
    global _websocket_integration_service
    _websocket_integration_service = WebSocketIntegrationService(websocket_manager)
    logger.info("WebSocket integration service initialized")