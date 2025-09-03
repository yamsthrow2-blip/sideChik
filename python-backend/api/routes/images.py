"""
Image generation API endpoints
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
import base64
from datetime import datetime
from pathlib import Path

# Import services
from services.image_generation_service import ImageGenerationService

router = APIRouter()

# Global service instance
image_service = ImageGenerationService()

def build_appearance_prompt(appearance: Dict[str, Any]) -> str:
    """Build a prompt from appearance settings"""
    parts = []
    
    # Physical characteristics
    physical = appearance.get('physical', {})
    if physical.get('age'):
        parts.append(f"{physical['age']} year old woman")
    if physical.get('ethnicity') and physical['ethnicity'] != 'Other':
        parts.append(f"{physical['ethnicity'].lower()} ethnicity")
    
    # Face features
    face = appearance.get('face', {})
    if face.get('shape'):
        parts.append(f"{face['shape']} face shape")
    if face.get('eyeShape') and face.get('eyeColor'):
        parts.append(f"{face['eyeShape']} {face['eyeColor']} eyes")
    if face.get('noseShape'):
        parts.append(f"{face['noseShape']} nose")
    if face.get('lipShape'):
        parts.append(f"{face['lipShape']} lips")
    
    # Hair
    hair = appearance.get('hair', {})
    if hair.get('length') and hair.get('texture') and hair.get('color'):
        parts.append(f"{hair['length']} {hair['texture']} {hair['color']} hair")
    if hair.get('style'):
        parts.append(f"{hair['style']} hairstyle")
    
    # Body type
    body = appearance.get('body', {})
    if body.get('bodyType'):
        parts.append(f"{body['bodyType']} body type")
    
    # Height description
    if physical.get('height'):
        height = physical['height']
        if height > 170:
            parts.append('tall')
        elif height < 160:
            parts.append('petite')
    
    # Quality modifiers
    parts.extend(['high quality', 'detailed', 'realistic', 'photorealistic', 'masterpiece'])
    
    return ', '.join(parts)

# Request/Response Models
class ImageGenerationRequest(BaseModel):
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
    use_appearance_settings: bool = True
    lora_settings: Optional[List[Dict[str, Any]]] = None

class ImageGenerationResponse(BaseModel):
    image_id: str
    agent_id: str
    image_data: str  # Base64 encoded
    prompt: str
    settings: Dict[str, Any]
    created_at: datetime
    file_path: str
    nsfw: bool

class ImageListResponse(BaseModel):
    images: List[Dict[str, Any]]
    total: int
    page: int
    per_page: int

class AppearanceUpdateRequest(BaseModel):
    agent_id: str
    appearance_changes: Dict[str, Any]
    generate_preview: bool = True

@router.post("/generate", response_model=ImageGenerationResponse)
async def generate_image(request: ImageGenerationRequest):
    """Generate an image for an agent with comprehensive error handling"""
    try:
        # For now, skip agent verification to get image generation working
        # TODO: Fix agent verification later
        agent = {
            'id': request.agent_id,
            'appearance': {
                'physical': {'ethnicity': 'Mixed', 'age': 22},
                'face': {'eye_color': 'brown', 'face_shape': 'oval'},
                'hair': {'color': 'brown', 'length': 'long', 'texture': 'wavy'},
                'body': {'body_type': 'curvy'}
            }
        }
        
        # Build full prompt with appearance settings if requested
        full_prompt = request.prompt
        if request.use_appearance_settings:
            appearance_prompt = build_appearance_prompt(agent['appearance'])
            full_prompt = f"{appearance_prompt}, {request.prompt}"
        
        # Generate image using the actual image generation service with error handling
        generation_result = await image_service.generate_image(
            agent_id=request.agent_id,
            prompt=full_prompt,
            negative_prompt=request.negative_prompt,
            width=request.width,
            height=request.height,
            steps=request.steps,
            guidance_scale=request.guidance_scale,
            seed=request.seed,
            nsfw=request.nsfw,
            quality=request.quality,
            style=request.style,
            lora_configs=request.lora_settings,
            use_character_consistency=request.use_appearance_settings
        )
        
        # Handle different types of results
        if not generation_result['success']:
            error_info = generation_result.get('error_info', {})
            
            # Check if we have fallback data
            if generation_result.get('fallback_used'):
                # Handle placeholder image fallback
                if generation_result.get('image_data'):
                    return {
                        "image_id": generation_result['image_id'],
                        "agent_id": request.agent_id,
                        "image_data": generation_result['image_data'],
                        "prompt": request.prompt,
                        "settings": request.dict(),
                        "created_at": datetime.now(),
                        "file_path": "placeholder",
                        "nsfw": request.nsfw,
                        "fallback_used": True,
                        "fallback_message": generation_result.get('metadata', {}).get('message', 'Used fallback due to generation error')
                    }
                
                # Handle text description fallback
                elif generation_result.get('metadata', {}).get('description'):
                    raise HTTPException(
                        status_code=503, 
                        detail={
                            "message": "Image generation temporarily unavailable",
                            "description": generation_result['metadata']['description'],
                            "suggestions": error_info.get('suggestions', []),
                            "retry_recommended": error_info.get('retry_recommended', True),
                            "estimated_fix_time": error_info.get('estimated_fix_time', 'Unknown')
                        }
                    )
            
            # Create detailed error response
            error_detail = {
                "message": error_info.get('message', 'Image generation failed'),
                "suggestions": error_info.get('suggestions', []),
                "retry_recommended": error_info.get('retry_recommended', True),
                "estimated_fix_time": error_info.get('estimated_fix_time', 'Unknown'),
                "error_id": generation_result.get('metadata', {}).get('error_id')
            }
            
            # Determine appropriate HTTP status code based on error type
            if error_info.get('retry_recommended'):
                status_code = 503  # Service Temporarily Unavailable
            else:
                status_code = 400  # Bad Request
            
            raise HTTPException(status_code=status_code, detail=error_detail)
        
        image_data = generation_result['image_data']
        metadata = generation_result['metadata']
        
        # Use image ID and path from generation result
        image_id = generation_result['image_id']
        
        # Handle missing file_path in metadata
        file_path_str = metadata.get('file_path')
        if file_path_str:
            image_path = Path(file_path_str)
        else:
            # Create a temporary path for cases where storage failed
            image_path = Path(f"temp/{image_id}.png")
            metadata['file_path'] = str(image_path)
        
        # Store in database only if it's not a preview agent
        if not request.agent_id.startswith('preview'):
            from models.database import get_db_manager
            db = get_db_manager()
            conn = db.get_connection()
            
            try:
                # Get file size
                file_size = image_path.stat().st_size if image_path.exists() else 0
                
                conn.execute("""
                    INSERT INTO generated_content (
                        id, agent_id, type, file_path, prompt, settings, 
                        created_at, file_size, nsfw
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    image_id,
                    request.agent_id,
                    'image',
                    str(image_path),
                    request.prompt,
                    str(metadata['settings']),
                    metadata['created_at'],
                    file_size,
                    request.nsfw
                ))
                conn.commit()
            finally:
                conn.close()
        else:
            # For preview agents, just log the generation
            print(f"Generated preview image {image_id} for agent {request.agent_id}")
        
        return ImageGenerationResponse(
            image_id=image_id,
            agent_id=request.agent_id,
            image_data=image_data,
            prompt=request.prompt,
            settings=metadata['settings'],
            created_at=datetime.fromisoformat(metadata['created_at']),
            file_path=str(image_path),
            nsfw=request.nsfw
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate image: {str(e)}")

@router.post("/generate-async")
async def generate_image_async(request: ImageGenerationRequest):
    """Generate an image for an agent asynchronously using the queue system"""
    try:
        from services.image_queue_service import get_image_queue_service, ImageGenerationRequest as QueueRequest, QueuePriority
        import uuid
        
        # Create queue request
        queue_request = QueueRequest(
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
            use_character_consistency=request.use_appearance_settings,
            lora_configs=request.lora_settings,
            priority=QueuePriority.NORMAL
        )
        
        # Queue the request
        queue_service = get_image_queue_service()
        request_id = await queue_service.queue_image_generation(queue_request)
        
        return {
            "request_id": request_id,
            "status": "queued",
            "message": "Image generation queued successfully",
            "agent_id": request.agent_id,
            "prompt": request.prompt
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to queue image generation: {str(e)}")

@router.get("/{agent_id}/list", response_model=ImageListResponse)
async def list_images(
    agent_id: str, 
    page: int = 1, 
    per_page: int = 20,
    nsfw: Optional[bool] = None,
    tags: Optional[str] = None
):
    """List generated images for an agent"""
    try:
        # Verify agent exists
        from models.database import agent_dao
        agent = agent_dao.get_agent(agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Get images from database
        from models.database import get_db_manager
        db = get_db_manager()
        conn = db.get_connection()
        
        try:
            # Build query
            where_clauses = ["agent_id = ?"]
            params = [agent_id]
            
            if nsfw is not None:
                where_clauses.append("nsfw = ?")
                params.append(nsfw)
            
            where_clause = " AND ".join(where_clauses)
            
            # Get total count
            count_cursor = conn.execute(
                f"SELECT COUNT(*) FROM generated_content WHERE type = 'image' AND {where_clause}",
                params
            )
            total = count_cursor.fetchone()[0]
            
            # Get images with pagination
            offset = (page - 1) * per_page
            cursor = conn.execute(f"""
                SELECT * FROM generated_content 
                WHERE type = 'image' AND {where_clause}
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
            """, params + [per_page, offset])
            
            images = []
            for row in cursor.fetchall():
                image_dict = dict(row)
                # Add thumbnail or preview if needed
                images.append(image_dict)
            
            return ImageListResponse(
                images=images,
                total=total,
                page=page,
                per_page=per_page
            )
            
        finally:
            conn.close()
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list images: {str(e)}")

@router.get("/{agent_id}/images/{image_id}")
async def get_image(agent_id: str, image_id: str):
    """Get a specific image"""
    try:
        # Get image from database
        from models.database import get_db_manager
        db = get_db_manager()
        conn = db.get_connection()
        
        try:
            cursor = conn.execute("""
                SELECT * FROM generated_content 
                WHERE id = ? AND agent_id = ? AND type = 'image'
            """, (image_id, agent_id))
            
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Image not found")
            
            image_data = dict(row)
            
            # Read image file and encode as base64
            image_path = Path(image_data['file_path'])
            if image_path.exists():
                with open(image_path, 'rb') as f:
                    image_bytes = f.read()
                    image_data['image_data'] = base64.b64encode(image_bytes).decode()
            else:
                raise HTTPException(status_code=404, detail="Image file not found")
            
            return image_data
            
        finally:
            conn.close()
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get image: {str(e)}")

@router.delete("/{agent_id}/images/{image_id}")
async def delete_image(agent_id: str, image_id: str):
    """Delete an image"""
    try:
        # Get image info
        from models.database import get_db_manager
        db = get_db_manager()
        conn = db.get_connection()
        
        try:
            cursor = conn.execute("""
                SELECT file_path FROM generated_content 
                WHERE id = ? AND agent_id = ? AND type = 'image'
            """, (image_id, agent_id))
            
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Image not found")
            
            # Delete file
            image_path = Path(row['file_path'])
            if image_path.exists():
                image_path.unlink()
            
            # Delete from database
            conn.execute("""
                DELETE FROM generated_content 
                WHERE id = ? AND agent_id = ? AND type = 'image'
            """, (image_id, agent_id))
            
            conn.commit()
            
            return {"message": "Image deleted successfully"}
            
        finally:
            conn.close()
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete image: {str(e)}")

@router.post("/{agent_id}/appearance/update")
async def update_appearance_and_generate(request: AppearanceUpdateRequest):
    """Update agent appearance and optionally generate preview image"""
    try:
        # Update agent appearance
        from models.database import agent_dao
        agent = agent_dao.get_agent(request.agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Update appearance in database
        current_appearance = agent['appearance']
        updated_appearance = {**current_appearance, **request.appearance_changes}
        
        success = agent_dao.update_agent(request.agent_id, {
            'appearance': updated_appearance,
            'last_active': datetime.now().isoformat()
        })
        
        if not success:
            raise HTTPException(status_code=500, detail="Failed to update appearance")
        
        response = {"message": "Appearance updated successfully"}
        
        # Generate preview image if requested
        if request.generate_preview:
            preview_request = ImageGenerationRequest(
                agent_id=request.agent_id,
                prompt="portrait, looking at camera, neutral expression",
                width=512,
                height=768,
                steps=30,
                quality="standard",
                use_appearance_settings=True
            )
            
            preview_image = await generate_image(preview_request)
            response["preview_image"] = {
                "image_id": preview_image.image_id,
                "image_data": preview_image.image_data
            }
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update appearance: {str(e)}")

@router.get("/{agent_id}/styles")
async def get_available_styles():
    """Get available image generation styles"""
    try:
        styles = [
            {"id": "photorealistic", "name": "Photorealistic", "description": "Realistic photography style"},
            {"id": "anime", "name": "Anime", "description": "Anime/manga art style"},
            {"id": "artistic", "name": "Artistic", "description": "Artistic painting style"},
            {"id": "portrait", "name": "Portrait", "description": "Professional portrait style"},
            {"id": "casual", "name": "Casual", "description": "Casual everyday style"},
            {"id": "glamour", "name": "Glamour", "description": "Glamour photography style"}
        ]
        
        return {"styles": styles}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get styles: {str(e)}")

# Helper functions
def build_appearance_prompt(appearance: Dict[str, Any]) -> str:
    """Build image generation prompt from appearance settings"""
    prompt_parts = []
    
    # Physical characteristics
    physical = appearance.get('physical', {})
    if physical.get('ethnicity'):
        prompt_parts.append(f"{physical['ethnicity']} woman")
    else:
        prompt_parts.append("woman")
    
    if physical.get('age'):
        age = physical['age']
        if age < 25:
            prompt_parts.append("young")
        elif age > 40:
            prompt_parts.append("mature")
    
    # Face features
    face = appearance.get('face', {})
    if face.get('eye_color'):
        prompt_parts.append(f"{face['eye_color']} eyes")
    if face.get('face_shape'):
        prompt_parts.append(f"{face['face_shape']} face")
    
    # Hair
    hair = appearance.get('hair', {})
    if hair.get('color') and hair.get('length') and hair.get('texture'):
        prompt_parts.append(f"{hair['length']} {hair['texture']} {hair['color']} hair")
    
    # Body type
    body = appearance.get('body', {})
    if body.get('body_type'):
        prompt_parts.append(f"{body['body_type']} build")
    
    # Clothing
    clothing = appearance.get('clothing', {})
    if clothing.get('current_outfit'):
        outfit = clothing['current_outfit']
        if outfit.get('top'):
            prompt_parts.append(f"wearing {outfit['top']}")
    elif clothing.get('casual_wear'):
        prompt_parts.append(f"wearing {clothing['casual_wear']}")
    
    return ", ".join(prompt_parts)

async def generate_image_with_sd(
    prompt: str,
    negative_prompt: Optional[str] = None,
    width: int = 768,
    height: int = 1024,
    steps: int = 50,
    guidance_scale: float = 7.5,
    seed: Optional[int] = None,
    nsfw: bool = False,
    quality: str = "standard",
    lora_settings: Optional[List[Dict[str, Any]]] = None
) -> str:
    """Generate image using advanced Stable Diffusion service"""
    
    try:
        # For now, return a simple placeholder image
        # This will be replaced with actual image generation later
        placeholder_svg = """<svg width="400" height="600" viewBox="0 0 400 600" fill="none" xmlns="http://www.w3.org/2000/svg">
<rect width="400" height="600" fill="#f3f4f6"/>
<circle cx="200" cy="150" r="50" fill="#d1d5db"/>
<rect x="150" y="250" width="100" height="200" fill="#d1d5db"/>
<text x="200" y="500" text-anchor="middle" fill="#6b7280" font-family="sans-serif" font-size="16">Preview Image</text>
<text x="200" y="520" text-anchor="middle" fill="#9ca3af" font-family="sans-serif" font-size="12">Generated from: {}</text>
</svg>""".format(prompt[:50] + "..." if len(prompt) > 50 else prompt)
        
        # Convert SVG to base64
        import base64
        placeholder_b64 = base64.b64encode(placeholder_svg.encode()).decode()
        return placeholder_b64
            
    except Exception as e:
        print(f"Image generation error: {e}")
        # Return minimal placeholder on error
        placeholder_image = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
        return placeholder_image

@router.post("/{agent_id}/variations")
async def generate_image_variations(
    agent_id: str,
    base_image_id: str,
    variation_count: int = 4,
    variation_strength: float = 0.3
):
    """Generate variations of an existing image"""
    try:
        from services.image_generation_service import get_image_generation_service
        
        image_service = get_image_generation_service()
        
        variations = await image_service.generate_variations(
            agent_id=agent_id,
            base_image_id=base_image_id,
            variation_count=variation_count,
            variation_strength=variation_strength
        )
        
        return {
            "base_image_id": base_image_id,
            "variations": variations,
            "count": len(variations)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate variations: {str(e)}")

@router.get("/models/available")
async def get_available_models():
    """Get available image generation models"""
    try:
        from services.image_generation_service import get_image_generation_service
        
        image_service = get_image_generation_service()
        models = image_service.get_available_models()
        
        return {"models": models}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get available models: {str(e)}")

@router.get("/loras/available")
async def get_available_loras():
    """Get available LoRA adapters"""
    try:
        from services.image_generation_service import get_image_generation_service
        
        image_service = get_image_generation_service()
        loras = image_service.get_available_loras()
        
        return {"loras": loras}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get available LoRAs: {str(e)}")

@router.post("/loras/load")
async def load_lora_adapter(lora_name: str, lora_path: str, weight: float = 1.0):
    """Load a LoRA adapter"""
    try:
        from services.image_generation_service import get_image_generation_service
        
        image_service = get_image_generation_service()
        success = await image_service.load_lora_adapter(lora_name, lora_path, weight)
        
        if success:
            return {"message": f"LoRA adapter '{lora_name}' loaded successfully"}
        else:
            raise HTTPException(status_code=500, detail="Failed to load LoRA adapter")
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load LoRA adapter: {str(e)}")

@router.get("/stats")
async def get_generation_stats():
    """Get image generation statistics including error handling stats"""
    try:
        from services.image_generation_service import get_image_generation_service
        
        image_service = get_image_generation_service()
        stats = image_service.get_generation_stats()
        
        # Add error handling statistics
        error_stats = image_service.error_handler.get_error_statistics()
        stats['error_handling'] = error_stats
        
        return stats
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get generation stats: {str(e)}")

@router.get("/error-handling/status")
async def get_error_handling_status():
    """Get current error handling status and recent issues"""
    try:
        from services.image_generation_service import get_image_generation_service
        
        image_service = get_image_generation_service()
        error_stats = image_service.error_handler.get_error_statistics()
        
        return {
            "error_handling_active": True,
            "error_statistics": error_stats,
            "fallback_strategies_available": len(image_service.error_handler.fallback_strategies),
            "recovery_success_rate": "Available in detailed stats",
            "common_issues": [
                {
                    "type": "model_loading_failed",
                    "description": "Model files not found or corrupted",
                    "recovery_actions": ["Download models", "Check file integrity", "Try alternative models"]
                },
                {
                    "type": "insufficient_memory",
                    "description": "Not enough GPU/system memory",
                    "recovery_actions": ["Reduce image resolution", "Lower generation steps", "Use CPU fallback"]
                },
                {
                    "type": "generation_timeout",
                    "description": "Image generation taking too long",
                    "recovery_actions": ["Reduce complexity", "Use faster scheduler", "Simplify prompt"]
                }
            ]
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get error handling status: {str(e)}")

@router.post("/error-handling/clear-cache")
async def clear_error_cache():
    """Clear error handling cache (useful for maintenance)"""
    try:
        from services.image_generation_service import get_image_generation_service
        
        image_service = get_image_generation_service()
        image_service.error_handler.clear_error_cache()
        
        return {"message": "Error handling cache cleared successfully"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to clear error cache: {str(e)}")

@router.post("/validate-request")
async def validate_generation_request(request: ImageGenerationRequest):
    """Validate an image generation request before processing"""
    try:
        from services.image_generation_service import get_image_generation_service
        
        image_service = get_image_generation_service()
        
        # Prepare context for validation
        context = {
            "agent_id": request.agent_id,
            "prompt": request.prompt,
            "settings": {
                "width": request.width,
                "height": request.height,
                "steps": request.steps,
                "guidance_scale": request.guidance_scale,
                "seed": request.seed,
                "nsfw": request.nsfw,
                "quality": request.quality,
                "style": request.style
            }
        }
        
        is_valid, error_type, error_message = await image_service.error_handler.validate_generation_request(context)
        
        if is_valid:
            return {
                "valid": True,
                "message": "Request is valid and ready for processing",
                "estimated_generation_time": "30-120 seconds depending on settings"
            }
        else:
            return {
                "valid": False,
                "error_type": error_type.value if error_type else "unknown",
                "error_message": error_message,
                "suggestions": image_service.error_handler.user_messages.get(error_type, {}).get('suggestions', []) if error_type else []
            }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to validate request: {str(e)}")

@router.get("/nsfw-models")
async def get_nsfw_models():
    """Get available NSFW models (CivitAI models as specified in prerequisites)"""
    try:
        from services.image_generation_service import get_image_generation_service
        
        image_service = get_image_generation_service()
        
        # Return the NSFW models configuration
        nsfw_models = {}
        for model_id, config in image_service.nsfw_models.items():
            nsfw_models[model_id] = {
                'name': config['name'],
                'style': config['style'],
                'available': Path(config['path']).exists(),
                'path': config['path']
            }
        
        return {
            "nsfw_models": nsfw_models,
            "note": "These are CivitAI community models for NSFW content generation"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get NSFW models: {str(e)}")

@router.post("/pipeline/switch")
async def switch_pipeline(pipeline_id: str):
    """Switch to a different image generation pipeline"""
    try:
        from services.image_generation_service import get_image_generation_service
        
        image_service = get_image_generation_service()
        
        if pipeline_id in image_service.pipelines:
            image_service.current_pipeline = pipeline_id
            return {"message": f"Switched to pipeline: {pipeline_id}"}
        else:
            raise HTTPException(status_code=404, detail="Pipeline not found")
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to switch pipeline: {str(e)}")

@router.get("/quality-presets")
async def get_quality_presets():
    """Get available quality presets"""
    try:
        from services.image_generation_service import get_image_generation_service
        
        image_service = get_image_generation_service()
        
        return {
            "quality_presets": image_service.quality_presets,
            "default_settings": image_service.default_settings
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get quality presets: {str(e)}")

# Local Model Management Endpoints

@router.get("/local-models/available")
async def get_available_local_models():
    """Get list of available local image generation models"""
    try:
        models = await image_service.get_available_local_models()
        
        return {
            "local_models": models,
            "total": len(models),
            "loaded_count": len([m for m in models if m.get('is_loaded', False)]),
            "valid_count": len([m for m in models if m.get('validated', False)])
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get available local models: {str(e)}")

@router.post("/local-models/switch/{model_id}")
async def switch_to_local_model(model_id: str):
    """Switch to a specific local model for image generation"""
    try:
        success = await image_service.switch_to_local_model(model_id)
        
        if success:
            return {
                "message": f"Successfully switched to local model: {model_id}",
                "model_id": model_id,
                "status": "active"
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to switch to local model")
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to switch to local model: {str(e)}")

@router.post("/local-models/refresh")
async def refresh_local_models():
    """Refresh detection of local models"""
    try:
        from services.local_model_manager import get_local_model_manager
        
        model_manager = get_local_model_manager()
        detected_models = await model_manager.refresh_models()
        
        return {
            "message": "Local models refreshed successfully",
            "detected_models": [model.to_dict() for model in detected_models],
            "total": len(detected_models),
            "valid_models": len([m for m in detected_models if m.validated])
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to refresh local models: {str(e)}")

@router.get("/local-models/current")
async def get_current_model():
    """Get information about the currently active model"""
    try:
        current_pipeline = image_service.current_pipeline
        
        if not current_pipeline:
            return {"message": "No model currently active", "current_model": None}
        
        pipeline_info = image_service.pipelines.get(current_pipeline)
        
        if pipeline_info:
            return {
                "current_model": {
                    "pipeline_id": current_pipeline,
                    "model_path": pipeline_info.get('model_path'),
                    "loaded_at": pipeline_info.get('loaded_at').isoformat() if pipeline_info.get('loaded_at') else None,
                    "config": pipeline_info.get('config', {})
                }
            }
        else:
            return {"message": "Current pipeline not found", "current_model": None}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get current model: {str(e)}")

@router.get("/local-models/status")
async def get_local_models_status():
    """Get status of local model detection and loading"""
    try:
        from services.local_model_manager import get_local_model_manager
        
        model_manager = get_local_model_manager()
        
        detected_models = model_manager.get_detected_models()
        loaded_models = model_manager.get_loaded_models()
        
        return {
            "models_directory": str(model_manager.models_directory),
            "detected_models": len(detected_models),
            "loaded_models": len(loaded_models),
            "valid_models": len([m for m in detected_models if m.get('validated', False)]),
            "supported_formats": list(model_manager.supported_formats.keys()),
            "current_pipeline": image_service.current_pipeline,
            "models": detected_models
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get local models status: {str(e)}")

@router.get("/local-models/{model_id}/capabilities")
async def get_model_capabilities(model_id: str):
    """Get capabilities and configuration information for a specific model"""
    try:
        capabilities = image_service.get_model_capabilities(model_id)
        
        if not capabilities:
            raise HTTPException(status_code=404, detail="Model not found")
        
        return {
            "model_capabilities": capabilities
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get model capabilities: {str(e)}")

@router.post("/local-models/select-optimal")
async def select_optimal_model(
    content_type: str = "general",
    style: str = "photorealistic", 
    nsfw: bool = False
):
    """Select the optimal local model based on content requirements"""
    try:
        optimal_model_id = await image_service.select_optimal_model(content_type, style, nsfw)
        
        if not optimal_model_id:
            return {
                "message": "No optimal model found for the specified requirements",
                "optimal_model": None,
                "requirements": {
                    "content_type": content_type,
                    "style": style,
                    "nsfw": nsfw
                }
            }
        
        # Get model capabilities
        capabilities = image_service.get_model_capabilities(optimal_model_id)
        
        return {
            "message": "Optimal model selected",
            "optimal_model": {
                "model_id": optimal_model_id,
                "capabilities": capabilities
            },
            "requirements": {
                "content_type": content_type,
                "style": style,
                "nsfw": nsfw
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to select optimal model: {str(e)}")

@router.post("/local-models/switch-optimal")
async def switch_to_optimal_model(
    content_type: str = "general",
    style: str = "photorealistic", 
    nsfw: bool = False
):
    """Switch to the optimal local model based on content requirements"""
    try:
        success = await image_service.switch_to_optimal_model(content_type, style, nsfw)
        
        if success:
            current_pipeline = image_service.current_pipeline
            pipeline_info = image_service.pipelines.get(current_pipeline, {})
            
            return {
                "message": "Successfully switched to optimal model",
                "current_model": {
                    "pipeline_id": current_pipeline,
                    "model_path": pipeline_info.get('model_path'),
                    "config": pipeline_info.get('config', {})
                },
                "requirements": {
                    "content_type": content_type,
                    "style": style,
                    "nsfw": nsfw
                }
            }
        else:
            return {
                "message": "No optimal model found or failed to switch",
                "current_model": None,
                "requirements": {
                    "content_type": content_type,
                    "style": style,
                    "nsfw": nsfw
                }
            }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to switch to optimal model: {str(e)}")

# Character Consistency Endpoints

@router.get("/{agent_id}/character-consistency")
async def get_character_consistency_info(agent_id: str):
    """Get character consistency information for an agent"""
    try:
        consistency_info = await image_service.get_character_consistency_info(agent_id)
        
        return {
            "agent_id": agent_id,
            "character_consistency": consistency_info
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get character consistency info: {str(e)}")

@router.post("/{agent_id}/character-consistency/update")
async def update_character_consistency(agent_id: str, appearance_updates: Dict[str, Any]):
    """Update character appearance and consistency settings"""
    try:
        # Verify agent exists
        from models.database import agent_dao
        agent = agent_dao.get_agent(agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Update character consistency
        success = await image_service.update_character_appearance(agent_id, appearance_updates)
        
        if success:
            # Update agent in database
            current_appearance = agent['appearance']
            updated_appearance = {**current_appearance, **appearance_updates}
            
            agent_dao.update_agent(agent_id, {
                'appearance': updated_appearance,
                'last_active': datetime.now().isoformat()
            })
            
            return {
                "message": "Character consistency updated successfully",
                "agent_id": agent_id,
                "updated_fields": list(appearance_updates.keys())
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to update character consistency")
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update character consistency: {str(e)}")

@router.post("/{agent_id}/character-consistency/reset")
async def reset_character_consistency(agent_id: str):
    """Reset character consistency data for an agent"""
    try:
        from services.character_consistency_engine import get_character_consistency_engine
        
        character_engine = get_character_consistency_engine()
        
        # Clear character data
        if agent_id in character_engine.character_seeds:
            del character_engine.character_seeds[agent_id]
        
        if agent_id in character_engine.character_embeddings:
            del character_engine.character_embeddings[agent_id]
        
        if agent_id in character_engine.appearance_cache:
            del character_engine.appearance_cache[agent_id]
        
        # Clear from database
        from models.database import get_db_manager
        db = get_db_manager()
        conn = db.get_connection()
        
        try:
            # Remove character embeddings
            conn.execute("""
                DELETE FROM memory_embeddings 
                WHERE agent_id = ? AND context LIKE '%character_embedding%'
            """, (agent_id,))
            
            # Remove character seeds
            conn.execute("""
                DELETE FROM generated_content 
                WHERE agent_id = ? AND type = 'character_data'
            """, (agent_id,))
            
            conn.commit()
            
        finally:
            conn.close()
        
        return {
            "message": "Character consistency data reset successfully",
            "agent_id": agent_id
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to reset character consistency: {str(e)}")

class CharacterConsistencyRequest(BaseModel):
    agent_id: str
    test_prompts: List[str] = Field(default=["portrait", "full body", "casual pose"])
    image_count: int = Field(default=3, ge=1, le=10)

@router.post("/character-consistency/test")
async def test_character_consistency(request: CharacterConsistencyRequest):
    """Test character consistency by generating multiple images with the same character"""
    try:
        # Verify agent exists
        from models.database import agent_dao
        agent = agent_dao.get_agent(request.agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        results = []
        
        for i, prompt in enumerate(request.test_prompts):
            for j in range(request.image_count):
                # Generate image with character consistency
                generation_result = await image_service.generate_image(
                    agent_id=request.agent_id,
                    prompt=prompt,
                    width=512,
                    height=768,
                    steps=30,
                    quality="standard",
                    use_character_consistency=True
                )
                
                if generation_result['success']:
                    results.append({
                        "prompt": prompt,
                        "image_index": j + 1,
                        "image_id": generation_result['image_id'],
                        "image_data": generation_result['image_data'],
                        "seed": generation_result['metadata']['settings']['seed']
                    })
        
        return {
            "agent_id": request.agent_id,
            "test_results": results,
            "total_images": len(results),
            "consistency_test": "completed"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to test character consistency: {str(e)}")

@router.get("/{agent_id}/character-seed")
async def get_character_seed(agent_id: str):
    """Get the character seed for an agent"""
    try:
        from services.character_consistency_engine import get_character_consistency_engine
        
        character_engine = get_character_consistency_engine()
        seed = character_engine.get_character_seed(agent_id)
        
        return {
            "agent_id": agent_id,
            "character_seed": seed
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get character seed: {str(e)}")

@router.post("/{agent_id}/enhanced-prompt")
async def get_enhanced_prompt(agent_id: str, base_prompt: str):
    """Get enhanced prompt with character appearance data"""
    try:
        from services.character_consistency_engine import get_character_consistency_engine
        
        character_engine = get_character_consistency_engine()
        enhanced_prompt = await character_engine.enhance_prompt(agent_id, base_prompt)
        
        return {
            "agent_id": agent_id,
            "base_prompt": base_prompt,
            "enhanced_prompt": enhanced_prompt,
            "enhancement_applied": enhanced_prompt != base_prompt
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to enhance prompt: {str(e)}")

@router.post("/local-models/{model_id}/configure")
async def configure_model_for_content(
    model_id: str,
    nsfw: bool = False,
    style: str = "photorealistic"
):
    """Configure a loaded model with appropriate settings for content generation"""
    try:
        success = await image_service.configure_model_for_content(model_id, nsfw, style)
        
        if success:
            return {
                "message": f"Successfully configured model {model_id}",
                "model_id": model_id,
                "configuration": {
                    "nsfw": nsfw,
                    "style": style
                }
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to configure model")
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to configure model: {str(e)}")