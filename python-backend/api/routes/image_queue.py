"""
Image Queue API endpoints for asynchronous image generation
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from fastapi import Query
from typing import List, Optional, Dict, Any
from datetime import datetime
import uuid

from services.image_queue_service import (
    get_image_queue_service, 
    ImageGenerationRequest, 
    QueueStatus, 
    QueuePriority
)

router = APIRouter()

# Request/Response Models
class QueueImageRequest(BaseModel):
    agent_id: str
    prompt: str
    negative_prompt: Optional[str] = None
    width: int = Field(default=768, ge=256, le=2048)
    height: int = Field(default=1024, ge=256, le=2048)
    steps: int = Field(default=50, ge=10, le=150)
    guidance_scale: float = Field(default=7.5, ge=1.0, le=30.0)
    seed: Optional[int] = None
    nsfw: bool = False
    style: Optional[str] = None
    quality: str = Field(default="standard", pattern="^(draft|standard|high|ultra)$")
    use_character_consistency: bool = True
    lora_configs: Optional[List[Dict[str, Any]]] = None
    priority: int = Field(default=2, ge=1, le=4)  # QueuePriority values
    timeout_seconds: int = Field(default=300, ge=60, le=1800)

class QueueStatusResponse(BaseModel):
    request_id: str
    status: str
    progress: float
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    retry_count: int
    queue_position: Optional[int] = None

class QueueInfoResponse(BaseModel):
    queue_length: int
    processing_count: int
    completed_count: int
    failed_count: int
    max_queue_size: int
    max_concurrent_jobs: int
    workers_running: bool
    statistics: Dict[str, Any]

@router.post("/queue", response_model=Dict[str, str])
async def queue_image_generation(request: QueueImageRequest):
    """Queue an image generation request"""
    try:
        queue_service = get_image_queue_service()
        
        # Create image generation request
        generation_request = ImageGenerationRequest(
            id=str(uuid.uuid4()),
            agent_id=request.agent_id,
            prompt=request.prompt,
            negative_prompt=request.negative_prompt,
            width=request.width,
            height=request.height,
            steps=request.steps,
            guidance_scale=request.guidance_scale,
            seed=request.seed,
            nsfw=request.nsfw,
            style=request.style,
            quality=request.quality,
            use_character_consistency=request.use_character_consistency,
            lora_configs=request.lora_configs,
            priority=QueuePriority(request.priority),
            timeout_seconds=request.timeout_seconds
        )
        
        # Queue the request
        request_id = await queue_service.queue_image_generation(generation_request)
        
        return {
            "request_id": request_id,
            "status": "queued",
            "message": "Image generation request queued successfully"
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to queue image generation: {str(e)}")

@router.get("/status/{request_id}", response_model=QueueStatusResponse)
async def get_request_status(request_id: str):
    """Get status of a queued image generation request"""
    try:
        queue_service = get_image_queue_service()
        status = queue_service.get_queue_status(request_id)
        
        if not status:
            raise HTTPException(status_code=404, detail="Request not found")
        
        # Calculate queue position if still queued
        queue_position = None
        if status['status'] == QueueStatus.QUEUED.value:
            queue_items = queue_service.get_queue_items(QueueStatus.QUEUED)
            for i, item in enumerate(queue_items):
                if item['request']['id'] == request_id:
                    queue_position = i + 1
                    break
        
        return QueueStatusResponse(
            request_id=request_id,
            status=status['status'],
            progress=status['progress'],
            created_at=datetime.fromisoformat(status['request']['created_at']),
            started_at=datetime.fromisoformat(status['started_at']) if status['started_at'] else None,
            completed_at=datetime.fromisoformat(status['completed_at']) if status['completed_at'] else None,
            error=status['error'],
            result=status['result'],
            retry_count=status['retry_count'],
            queue_position=queue_position
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get request status: {str(e)}")

@router.delete("/cancel/{request_id}")
async def cancel_request(request_id: str):
    """Cancel a queued image generation request"""
    try:
        queue_service = get_image_queue_service()
        success = queue_service.cancel_request(request_id)
        
        if success:
            return {"message": f"Request {request_id} cancelled successfully"}
        else:
            raise HTTPException(status_code=400, detail="Request cannot be cancelled (not found or already processing)")
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to cancel request: {str(e)}")

@router.get("/info", response_model=QueueInfoResponse)
async def get_queue_info():
    """Get current queue information and statistics"""
    try:
        queue_service = get_image_queue_service()
        info = queue_service.get_queue_info()
        
        return QueueInfoResponse(**info)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get queue info: {str(e)}")

@router.get("/items")
async def get_queue_items(
    status: Optional[str] = None,
    limit: int = Query(default=50, ge=1, le=200)
):
    """Get queue items with optional status filter"""
    try:
        queue_service = get_image_queue_service()
        
        # Convert status string to enum if provided
        status_filter = None
        if status:
            try:
                status_filter = QueueStatus(status.lower())
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid status: {status}")
        
        items = queue_service.get_queue_items(status_filter, limit)
        
        return {
            "items": items,
            "count": len(items),
            "status_filter": status,
            "limit": limit
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get queue items: {str(e)}")

@router.get("/agent/{agent_id}/requests")
async def get_agent_requests(
    agent_id: str,
    status: Optional[str] = None,
    limit: int = Query(default=20, ge=1, le=100)
):
    """Get image generation requests for a specific agent"""
    try:
        queue_service = get_image_queue_service()
        
        # Get all items and filter by agent_id
        status_filter = None
        if status:
            try:
                status_filter = QueueStatus(status.lower())
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid status: {status}")
        
        all_items = queue_service.get_queue_items(status_filter, limit * 2)  # Get more to filter
        agent_items = [
            item for item in all_items 
            if item['request']['agent_id'] == agent_id
        ][:limit]
        
        return {
            "agent_id": agent_id,
            "requests": agent_items,
            "count": len(agent_items),
            "status_filter": status,
            "limit": limit
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get agent requests: {str(e)}")

@router.post("/priority/{request_id}")
async def update_request_priority(request_id: str, priority: int = Query(ge=1, le=4)):
    """Update priority of a queued request"""
    try:
        queue_service = get_image_queue_service()
        
        # Get current status
        status = queue_service.get_queue_status(request_id)
        if not status:
            raise HTTPException(status_code=404, detail="Request not found")
        
        if status['status'] != QueueStatus.QUEUED.value:
            raise HTTPException(status_code=400, detail="Can only update priority of queued requests")
        
        # Find and update the request in queue
        with queue_service.queue_lock:
            for item in queue_service.queue:
                if item.request.id == request_id:
                    old_priority = item.request.priority
                    item.request.priority = QueuePriority(priority)
                    
                    # Re-sort queue by priority
                    queue_service.queue.sort(key=lambda x: x.request.priority.value, reverse=True)
                    
                    return {
                        "message": f"Priority updated from {old_priority.name} to {QueuePriority(priority).name}",
                        "request_id": request_id,
                        "old_priority": old_priority.value,
                        "new_priority": priority
                    }
        
        raise HTTPException(status_code=404, detail="Request not found in queue")
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update request priority: {str(e)}")

@router.get("/statistics")
async def get_queue_statistics():
    """Get detailed queue statistics"""
    try:
        queue_service = get_image_queue_service()
        info = queue_service.get_queue_info()
        
        # Add additional statistics
        stats = info['statistics'].copy()
        
        # Calculate success rate
        total_processed = stats['completed_requests'] + stats['failed_requests']
        if total_processed > 0:
            stats['success_rate'] = stats['completed_requests'] / total_processed
        else:
            stats['success_rate'] = 0.0
        
        # Add current queue status
        stats['current_queue_length'] = info['queue_length']
        stats['current_processing'] = info['processing_count']
        stats['workers_active'] = info['workers_running']
        
        return {
            "statistics": stats,
            "queue_info": info
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get queue statistics: {str(e)}")

@router.post("/clear")
async def clear_completed_requests():
    """Clear completed and failed requests from memory"""
    try:
        queue_service = get_image_queue_service()
        
        with queue_service.queue_lock:
            completed_count = len(queue_service.completed)
            failed_count = len(queue_service.failed)
            
            queue_service.completed.clear()
            queue_service.failed.clear()
        
        return {
            "message": "Cleared completed and failed requests",
            "completed_cleared": completed_count,
            "failed_cleared": failed_count
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to clear requests: {str(e)}")

@router.get("/health")
async def queue_health_check():
    """Health check for the image queue service"""
    try:
        queue_service = get_image_queue_service()
        info = queue_service.get_queue_info()
        
        # Determine health status
        health_status = "healthy"
        issues = []
        
        if not info['workers_running']:
            health_status = "unhealthy"
            issues.append("Workers not running")
        
        if info['queue_length'] >= info['max_queue_size'] * 0.9:
            health_status = "warning"
            issues.append("Queue nearly full")
        
        if info['statistics']['failed_requests'] > info['statistics']['completed_requests']:
            health_status = "warning"
            issues.append("High failure rate")
        
        return {
            "status": health_status,
            "issues": issues,
            "queue_info": info,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        return {
            "status": "unhealthy",
            "issues": [f"Health check failed: {str(e)}"],
            "timestamp": datetime.now().isoformat()
        }