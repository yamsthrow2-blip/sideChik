"""
API routes for image storage and metadata management
"""

from fastapi import APIRouter, HTTPException, Query, Body
from typing import Dict, List, Optional, Any
from pydantic import BaseModel
import logging

from services.image_generation_service import get_image_generation_service
from services.image_storage_manager import get_image_storage_manager

logger = logging.getLogger(__name__)
router = APIRouter()

# Request/Response Models
class ImageMetadataUpdate(BaseModel):
    favorite: Optional[bool] = None
    tags: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None
    settings: Optional[Dict[str, Any]] = None

class StorageCleanupRequest(BaseModel):
    agent_id: Optional[str] = None
    days_threshold: Optional[int] = 30
    remove_orphaned_files: Optional[bool] = False
    remove_orphaned_records: Optional[bool] = True

@router.get("/agents/{agent_id}/images")
async def list_agent_images(
    agent_id: str,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    nsfw: Optional[bool] = Query(None),
    favorite: Optional[bool] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None)
):
    """
    List images for a specific agent with filtering and pagination
    """
    try:
        # Build filters
        filters = {}
        if nsfw is not None:
            filters['nsfw'] = nsfw
        if favorite is not None:
            filters['favorite'] = favorite
        if date_from:
            filters['date_from'] = date_from
        if date_to:
            filters['date_to'] = date_to
        
        service = get_image_generation_service()
        result = await service.get_agent_images(agent_id, limit, offset, filters)
        
        return {
            "success": True,
            "data": result
        }
        
    except Exception as e:
        logger.error(f"Failed to list images for agent {agent_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/images/{image_id}")
async def get_image_metadata(image_id: str):
    """
    Get comprehensive metadata for a specific image
    """
    try:
        service = get_image_generation_service()
        metadata = await service.get_image_metadata(image_id)
        
        if not metadata:
            raise HTTPException(status_code=404, detail="Image not found")
        
        return {
            "success": True,
            "data": metadata
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get metadata for image {image_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/images/{image_id}")
async def update_image_metadata(image_id: str, updates: ImageMetadataUpdate):
    """
    Update image metadata (favorite status, tags, etc.)
    """
    try:
        service = get_image_generation_service()
        
        # Convert to dict, excluding None values
        update_dict = {k: v for k, v in updates.dict().items() if v is not None}
        
        if not update_dict:
            raise HTTPException(status_code=400, detail="No updates provided")
        
        success = await service.update_image_metadata(image_id, update_dict)
        
        if not success:
            raise HTTPException(status_code=404, detail="Image not found or update failed")
        
        return {
            "success": True,
            "message": "Image metadata updated successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update metadata for image {image_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/images/{image_id}")
async def delete_image(image_id: str):
    """
    Delete an image and its metadata
    """
    try:
        service = get_image_generation_service()
        success = await service.delete_image(image_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Image not found or deletion failed")
        
        return {
            "success": True,
            "message": "Image deleted successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete image {image_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/storage/statistics")
async def get_storage_statistics(agent_id: Optional[str] = Query(None)):
    """
    Get storage statistics for an agent or globally
    """
    try:
        service = get_image_generation_service()
        stats = await service.get_storage_statistics(agent_id)
        
        return {
            "success": True,
            "data": stats
        }
        
    except Exception as e:
        logger.error(f"Failed to get storage statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/storage/cleanup")
async def cleanup_storage(request: StorageCleanupRequest):
    """
    Clean up old or unused images
    """
    try:
        service = get_image_generation_service()
        result = await service.cleanup_old_images(
            request.agent_id, 
            request.days_threshold
        )
        
        return {
            "success": True,
            "data": result
        }
        
    except Exception as e:
        logger.error(f"Failed to cleanup storage: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/storage/integrity")
async def verify_storage_integrity(agent_id: Optional[str] = Query(None)):
    """
    Verify integrity between database records and file system
    """
    try:
        service = get_image_generation_service()
        report = await service.verify_storage_integrity(agent_id)
        
        return {
            "success": True,
            "data": report
        }
        
    except Exception as e:
        logger.error(f"Failed to verify storage integrity: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/storage/repair")
async def repair_storage_integrity(request: StorageCleanupRequest):
    """
    Repair storage integrity issues
    """
    try:
        service = get_image_generation_service()
        result = await service.repair_storage_integrity(
            request.agent_id,
            request.remove_orphaned_files,
            request.remove_orphaned_records
        )
        
        return {
            "success": True,
            "data": result
        }
        
    except Exception as e:
        logger.error(f"Failed to repair storage integrity: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/agents/{agent_id}/storage/statistics")
async def get_agent_storage_statistics(agent_id: str):
    """
    Get detailed storage statistics for a specific agent
    """
    try:
        service = get_image_generation_service()
        stats = await service.get_storage_statistics(agent_id)
        
        return {
            "success": True,
            "data": stats
        }
        
    except Exception as e:
        logger.error(f"Failed to get storage statistics for agent {agent_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/agents/{agent_id}/storage/cleanup")
async def cleanup_agent_storage(agent_id: str, days_threshold: int = Body(30)):
    """
    Clean up old images for a specific agent
    """
    try:
        service = get_image_generation_service()
        result = await service.cleanup_old_images(agent_id, days_threshold)
        
        return {
            "success": True,
            "data": result
        }
        
    except Exception as e:
        logger.error(f"Failed to cleanup storage for agent {agent_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/storage/health")
async def get_storage_health():
    """
    Get overall storage system health status
    """
    try:
        storage_manager = get_image_storage_manager()
        service = get_image_generation_service()
        
        # Get global statistics
        global_stats = await service.get_storage_statistics()
        
        # Check integrity
        integrity_report = await service.verify_storage_integrity()
        
        # Calculate health score
        health_score = 1.0
        issues = []
        
        if integrity_report.get('issues_found', 0) > 0:
            health_score -= 0.3
            issues.append(f"{integrity_report['issues_found']} integrity issues found")
        
        if global_stats.get('total_size_mb', 0) > storage_manager.max_total_storage_gb * 1024:
            health_score -= 0.4
            issues.append("Storage limit exceeded")
        
        if global_stats.get('total_images', 0) == 0:
            health_score = 0.5
            issues.append("No images found")
        
        health_status = "excellent" if health_score >= 0.9 else \
                       "good" if health_score >= 0.7 else \
                       "fair" if health_score >= 0.5 else "poor"
        
        return {
            "success": True,
            "data": {
                "health_score": health_score,
                "health_status": health_status,
                "issues": issues,
                "statistics": global_stats,
                "integrity": {
                    "total_records": integrity_report.get('total_records', 0),
                    "valid_records": integrity_report.get('valid_records', 0),
                    "issues_found": integrity_report.get('issues_found', 0),
                    "integrity_score": integrity_report.get('integrity_score', 1.0)
                }
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get storage health: {e}")
        raise HTTPException(status_code=500, detail=str(e))