"""
Model management API endpoints
"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import os
import shutil
from pathlib import Path
import json
import hashlib
from datetime import datetime

# Import local model manager
from services.local_model_manager import get_local_model_manager

router = APIRouter()

# Request/Response Models
class ModelInfo(BaseModel):
    id: str
    name: str
    type: str  # language, image, lora, voice_stt, voice_tts
    format: str  # gguf, safetensors, bin, etc.
    path: str
    size: int
    description: Optional[str] = None
    version: Optional[str] = None
    author: Optional[str] = None
    is_active: bool = False
    is_default: bool = False
    installed_at: datetime
    performance: Optional[Dict[str, Any]] = None

class ModelListResponse(BaseModel):
    models: List[ModelInfo]
    total: int
    active_models: Dict[str, str]  # type -> active model id

class ModelValidationResult(BaseModel):
    is_valid: bool
    type: Optional[str] = None
    format: Optional[str] = None
    size: Optional[int] = None
    errors: List[str] = []
    warnings: List[str] = []

class ModelDownloadRequest(BaseModel):
    url: str
    model_type: str
    name: Optional[str] = None
    description: Optional[str] = None

class ModelSwitchRequest(BaseModel):
    model_id: str
    model_type: str

@router.get("/list", response_model=ModelListResponse)
async def list_models(model_type: Optional[str] = None):
    """List all installed models"""
    try:
        models_dir = Path("models")
        models = []
        active_models = {}
        
        # Get model configuration
        config_path = models_dir / "config.json"
        config = {}
        if config_path.exists():
            with open(config_path, 'r') as f:
                config = json.load(f)
        
        # Scan model directories
        for type_dir in models_dir.iterdir():
            if type_dir.is_dir() and type_dir.name != "__pycache__":
                model_type_name = type_dir.name
                
                # Skip if filtering by type
                if model_type and model_type_name != model_type:
                    continue
                
                for model_file in type_dir.iterdir():
                    if model_file.is_file() and not model_file.name.startswith('.'):
                        # Get file info
                        stat = model_file.stat()
                        
                        # Generate model ID
                        model_id = hashlib.md5(str(model_file).encode()).hexdigest()
                        
                        # Check if this is the active model
                        is_active = False
                        is_default = False
                        if model_type_name in config.get('models', {}):
                            default_model = config['models'][model_type_name].get('default', '')
                            if model_file.name == default_model:
                                is_active = True
                                is_default = True
                                active_models[model_type_name] = model_id
                        
                        model_info = ModelInfo(
                            id=model_id,
                            name=model_file.name,
                            type=model_type_name,
                            format=model_file.suffix[1:] if model_file.suffix else 'unknown',
                            path=str(model_file),
                            size=stat.st_size,
                            description=f"{model_type_name.title()} model",
                            is_active=is_active,
                            is_default=is_default,
                            installed_at=datetime.fromtimestamp(stat.st_ctime)
                        )
                        
                        models.append(model_info)
        
        return ModelListResponse(
            models=models,
            total=len(models),
            active_models=active_models
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list models: {str(e)}")

@router.post("/upload", response_model=ModelInfo)
async def upload_model(
    file: UploadFile = File(...),
    model_type: str = Form(...),
    name: Optional[str] = Form(None),
    description: Optional[str] = Form(None)
):
    """Upload a new model file"""
    try:
        # Validate file
        if not file.filename:
            raise HTTPException(status_code=400, detail="No file provided")
        
        # Validate model type
        valid_types = ['language', 'image', 'lora', 'voice_stt', 'voice_tts', 'embedding']
        if model_type not in valid_types:
            raise HTTPException(status_code=400, detail=f"Invalid model type. Must be one of: {valid_types}")
        
        # Create model directory
        models_dir = Path("models") / model_type
        models_dir.mkdir(parents=True, exist_ok=True)
        
        # Use provided name or original filename
        model_name = name or file.filename
        model_path = models_dir / model_name
        
        # Check if model already exists
        if model_path.exists():
            raise HTTPException(status_code=409, detail="Model with this name already exists")
        
        # Save file
        with open(model_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Validate uploaded model
        validation_result = await validate_model_file(model_path, model_type)
        if not validation_result.is_valid:
            # Remove invalid file
            model_path.unlink()
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid model file: {', '.join(validation_result.errors)}"
            )
        
        # Generate model ID
        model_id = hashlib.md5(str(model_path).encode()).hexdigest()
        
        # Get file info
        stat = model_path.stat()
        
        # Create model info
        model_info = ModelInfo(
            id=model_id,
            name=model_name,
            type=model_type,
            format=validation_result.format or model_path.suffix[1:],
            path=str(model_path),
            size=stat.st_size,
            description=description or f"Uploaded {model_type} model",
            is_active=False,
            is_default=False,
            installed_at=datetime.now()
        )
        
        # Save model info to database (placeholder)
        # In a real implementation, this would save to the models table
        
        return model_info
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload model: {str(e)}")

@router.post("/validate", response_model=ModelValidationResult)
async def validate_model(file: UploadFile = File(...), model_type: str = Form(...)):
    """Validate a model file without installing it"""
    try:
        # Create temporary file
        temp_path = Path("temp") / file.filename
        temp_path.parent.mkdir(exist_ok=True)
        
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Validate
        result = await validate_model_file(temp_path, model_type)
        
        # Clean up
        temp_path.unlink()
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to validate model: {str(e)}")

@router.post("/switch", response_model=dict)
async def switch_model(request: ModelSwitchRequest):
    """Switch active model for a given type"""
    try:
        # Find model by ID
        models_dir = Path("models")
        model_found = False
        model_path = None
        
        for type_dir in models_dir.iterdir():
            if type_dir.is_dir() and type_dir.name == request.model_type:
                for model_file in type_dir.iterdir():
                    if model_file.is_file():
                        model_id = hashlib.md5(str(model_file).encode()).hexdigest()
                        if model_id == request.model_id:
                            model_found = True
                            model_path = model_file
                            break
                break
        
        if not model_found:
            raise HTTPException(status_code=404, detail="Model not found")
        
        # Update configuration
        config_path = models_dir / "config.json"
        config = {}
        if config_path.exists():
            with open(config_path, 'r') as f:
                config = json.load(f)
        
        if 'models' not in config:
            config['models'] = {}
        
        if request.model_type not in config['models']:
            config['models'][request.model_type] = {}
        
        config['models'][request.model_type]['default'] = model_path.name
        config['models'][request.model_type]['path'] = str(model_path)
        
        # Save configuration
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)
        
        return {"message": f"Switched {request.model_type} model to {model_path.name}"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to switch model: {str(e)}")

@router.delete("/{model_id}")
async def delete_model(model_id: str):
    """Delete a model"""
    try:
        # Find and delete model
        models_dir = Path("models")
        model_found = False
        
        for type_dir in models_dir.iterdir():
            if type_dir.is_dir():
                for model_file in type_dir.iterdir():
                    if model_file.is_file():
                        file_model_id = hashlib.md5(str(model_file).encode()).hexdigest()
                        if file_model_id == model_id:
                            model_file.unlink()
                            model_found = True
                            break
                if model_found:
                    break
        
        if not model_found:
            raise HTTPException(status_code=404, detail="Model not found")
        
        return {"message": "Model deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete model: {str(e)}")

@router.post("/download", response_model=dict)
async def download_model(request: ModelDownloadRequest):
    """Download a model from URL"""
    try:
        # This would implement model downloading from Hugging Face, CivitAI, etc.
        # For now, return a placeholder response
        
        return {
            "message": "Model download started",
            "download_id": "placeholder",
            "status": "pending"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start download: {str(e)}")

@router.get("/download/{download_id}/status")
async def get_download_status(download_id: str):
    """Get download status"""
    try:
        # Placeholder implementation
        return {
            "download_id": download_id,
            "status": "completed",
            "progress": 100,
            "message": "Download completed successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get download status: {str(e)}")

@router.get("/repositories")
async def list_model_repositories():
    """List available model repositories"""
    try:
        repositories = [
            {
                "name": "Hugging Face",
                "url": "https://huggingface.co",
                "type": "huggingface",
                "categories": ["language", "image", "embedding", "voice"]
            },
            {
                "name": "CivitAI",
                "url": "https://civitai.com",
                "type": "civitai",
                "categories": ["image", "lora"]
            }
        ]
        
        return {"repositories": repositories}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list repositories: {str(e)}")

# Model Detection Endpoints

@router.get("/detect")
async def detect_models():
    """Detect models (compatibility endpoint)"""
    return await detect_local_models()

# Local Model Management Endpoints

@router.get("/local/detect")
async def detect_local_models():
    """Detect and validate local image generation models"""
    try:
        model_manager = get_local_model_manager()
        detected_models = await model_manager.detect_models()
        
        return {
            "models": [model.to_dict() for model in detected_models],
            "total": len(detected_models),
            "valid_models": len([m for m in detected_models if m.validated]),
            "invalid_models": len([m for m in detected_models if not m.validated])
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to detect local models: {str(e)}")

@router.post("/local/load/{model_id}")
async def load_local_model(model_id: str, device: str = "auto"):
    """Load a local model for image generation"""
    try:
        model_manager = get_local_model_manager()
        
        # Check if model exists
        model_info = model_manager.get_model_info(model_id)
        if not model_info:
            raise HTTPException(status_code=404, detail="Model not found")
        
        # Check if already loaded
        if model_manager.is_model_loaded(model_id):
            return {
                "message": f"Model {model_info.name} is already loaded",
                "model_id": model_id,
                "status": "already_loaded"
            }
        
        # Load the model
        success = await model_manager.load_model(model_id, device)
        
        if success:
            return {
                "message": f"Successfully loaded model {model_info.name}",
                "model_id": model_id,
                "model_name": model_info.name,
                "device": device,
                "status": "loaded"
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to load model")
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load model: {str(e)}")

@router.post("/local/unload/{model_id}")
async def unload_local_model(model_id: str):
    """Unload a local model from memory"""
    try:
        model_manager = get_local_model_manager()
        
        # Check if model is loaded
        if not model_manager.is_model_loaded(model_id):
            raise HTTPException(status_code=404, detail="Model not loaded")
        
        success = model_manager.unload_model(model_id)
        
        if success:
            return {
                "message": "Model unloaded successfully",
                "model_id": model_id,
                "status": "unloaded"
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to unload model")
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to unload model: {str(e)}")

@router.get("/local/loaded")
async def get_loaded_models():
    """Get list of currently loaded local models"""
    try:
        model_manager = get_local_model_manager()
        loaded_models = model_manager.get_loaded_models()
        
        return {
            "loaded_models": loaded_models,
            "total": len(loaded_models)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get loaded models: {str(e)}")

@router.get("/local/info/{model_id}")
async def get_local_model_info(model_id: str):
    """Get detailed information about a local model"""
    try:
        model_manager = get_local_model_manager()
        model_info = model_manager.get_model_info(model_id)
        
        if not model_info:
            raise HTTPException(status_code=404, detail="Model not found")
        
        return {
            "model_info": model_info.to_dict(),
            "is_loaded": model_manager.is_model_loaded(model_id)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get model info: {str(e)}")

@router.post("/local/refresh")
async def refresh_local_models():
    """Refresh the detection of local models"""
    try:
        model_manager = get_local_model_manager()
        detected_models = await model_manager.refresh_models()
        
        return {
            "message": "Model detection refreshed",
            "models": [model.to_dict() for model in detected_models],
            "total": len(detected_models),
            "valid_models": len([m for m in detected_models if m.validated])
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to refresh models: {str(e)}")

@router.get("/local/validate/{model_id}")
async def validate_local_model(model_id: str):
    """Re-validate a specific local model"""
    try:
        model_manager = get_local_model_manager()
        model_info = model_manager.get_model_info(model_id)
        
        if not model_info:
            raise HTTPException(status_code=404, detail="Model not found")
        
        # Re-run validation
        file_path = Path(model_info.path)
        if model_info.format == 'safetensors':
            is_valid, errors = await model_manager._validate_safetensors(file_path)
        elif model_info.format == 'gguf':
            is_valid, errors = await model_manager._validate_gguf(file_path)
        else:
            is_valid, errors = False, ["Unsupported format"]
        
        return {
            "model_id": model_id,
            "model_name": model_info.name,
            "is_valid": is_valid,
            "validation_errors": errors,
            "format": model_info.format,
            "size_mb": round(model_info.size / (1024 * 1024), 2)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to validate model: {str(e)}")

# Helper functions
async def validate_model_file(file_path: Path, expected_type: str) -> ModelValidationResult:
    """Validate a model file"""
    errors = []
    warnings = []
    
    try:
        # Check file exists and is readable
        if not file_path.exists():
            errors.append("File does not exist")
            return ModelValidationResult(is_valid=False, errors=errors)
        
        if not file_path.is_file():
            errors.append("Path is not a file")
            return ModelValidationResult(is_valid=False, errors=errors)
        
        # Check file size
        file_size = file_path.stat().st_size
        if file_size == 0:
            errors.append("File is empty")
            return ModelValidationResult(is_valid=False, errors=errors)
        
        # Check file format based on extension
        file_format = file_path.suffix[1:].lower()
        
        valid_formats = {
            'language': ['gguf', 'bin', 'safetensors'],
            'image': ['safetensors', 'ckpt', 'bin'],
            'lora': ['safetensors', 'bin'],
            'voice_stt': ['bin', 'onnx'],
            'voice_tts': ['onnx', 'bin'],
            'embedding': ['bin', 'safetensors']
        }
        
        if expected_type in valid_formats:
            if file_format not in valid_formats[expected_type]:
                warnings.append(f"Unusual format '{file_format}' for {expected_type} model")
        
        # Additional validation based on file format
        if file_format == 'gguf':
            # Validate GGUF file (basic check)
            with open(file_path, 'rb') as f:
                header = f.read(4)
                if header != b'GGUF':
                    errors.append("Invalid GGUF file header")
        
        elif file_format == 'safetensors':
            # Basic safetensors validation
            try:
                with open(file_path, 'rb') as f:
                    # Read first 8 bytes to get header length
                    header_size_bytes = f.read(8)
                    if len(header_size_bytes) < 8:
                        errors.append("Invalid safetensors file: too short")
            except Exception as e:
                errors.append(f"Error reading safetensors file: {str(e)}")
        
        # Size warnings
        if file_size > 10 * 1024 * 1024 * 1024:  # 10GB
            warnings.append("Large model file (>10GB) may require significant resources")
        
        is_valid = len(errors) == 0
        
        return ModelValidationResult(
            is_valid=is_valid,
            type=expected_type,
            format=file_format,
            size=file_size,
            errors=errors,
            warnings=warnings
        )
        
    except Exception as e:
        errors.append(f"Validation error: {str(e)}")
        return ModelValidationResult(is_valid=False, errors=errors)