"""
Advanced image generation service with Stable Diffusion XL and LoRA support
"""

import os
import json
import asyncio
import time
import base64
import io
from pathlib import Path
from typing import Dict, List, Optional, Any, Union, Tuple
from datetime import datetime
import logging
import hashlib
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

# Stable Diffusion and image generation libraries
try:
    from diffusers import (
        StableDiffusionXLPipeline, 
        DiffusionPipeline,
        StableDiffusionXLImg2ImgPipeline,
        StableDiffusionXLInpaintPipeline,
        AutoencoderKL,
        UNet2DConditionModel,
        DDIMScheduler,
        EulerAncestralDiscreteScheduler,
        DPMSolverMultistepScheduler
    )
    import torch
    DIFFUSERS_AVAILABLE = True
except ImportError:
    DIFFUSERS_AVAILABLE = False
    print("Warning: diffusers not available. Install with: pip install diffusers torch torchvision")

try:
    import safetensors
    from safetensors.torch import load_file
    SAFETENSORS_AVAILABLE = True
except ImportError:
    SAFETENSORS_AVAILABLE = False
    print("Warning: safetensors not available. Install with: pip install safetensors")

from models.database import get_db_manager
from services.local_model_manager import get_local_model_manager
from services.character_consistency_engine import get_character_consistency_engine
from services.image_storage_manager import get_image_storage_manager
from services.image_generation_error_handler import (
    ImageGenerationErrorHandler, 
    ImageGenerationErrorType,
    image_generation_error_handler
)
from services.image_generation_performance_optimizer import (
    get_performance_optimizer,
    QualityPreset,
    DeviceType
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ImageGenerationService:
    def __init__(self):
        self.pipelines: Dict[str, Any] = {}
        self.current_pipeline = None
        self.lora_adapters: Dict[str, Dict] = {}
        self.loaded_loras: List[str] = []
        self.character_seeds: Dict[str, int] = {}  # Store character seeds for consistency
        
        # Character consistency engine
        self.character_engine = get_character_consistency_engine()
        
        # Image storage manager
        self.storage_manager = get_image_storage_manager()
        
        # Error handler
        self.error_handler = image_generation_error_handler
        
        # Performance optimizer
        self.performance_optimizer = get_performance_optimizer()
        
        # Generation settings
        self.default_settings = {
            'width': 768,
            'height': 1024,
            'steps': 50,
            'guidance_scale': 7.5,
            'scheduler': 'euler_ancestral',
            'safety_checker': False
        }
        
        # Quality presets
        self.quality_presets = {
            'draft': {'steps': 20, 'guidance_scale': 5.0},
            'standard': {'steps': 50, 'guidance_scale': 7.5},
            'high': {'steps': 80, 'guidance_scale': 9.0},
            'ultra': {'steps': 150, 'guidance_scale': 12.0}
        }
        
        # NSFW model configurations (CivitAI models as specified in prerequisites)
        self.nsfw_models = {
            'realistic_vision_v6': {
                'name': 'Realistic Vision V6.0 B1',
                'path': 'models/image/realistic_vision_v6_b1.safetensors',
                'type': 'checkpoint',
                'nsfw_capable': True,
                'style': 'photorealistic'
            },
            'flux_reality_nsfw': {
                'name': 'getphat FLUX Reality NSFW',
                'path': 'models/image/flux_reality_nsfw.safetensors',
                'type': 'checkpoint',
                'nsfw_capable': True,
                'style': 'realistic'
            },
            'nsfw_master_flux': {
                'name': 'NSFW MASTER FLUX',
                'path': 'models/image/nsfw_master_flux.safetensors',
                'type': 'checkpoint',
                'nsfw_capable': True,
                'style': 'versatile'
            },
            'realistic_visionary_nsfw': {
                'name': 'Realistic Visionary - NSFW',
                'path': 'models/image/realistic_visionary_nsfw.safetensors',
                'type': 'checkpoint',
                'nsfw_capable': True,
                'style': 'photorealistic'
            },
            'pony_realism_nsfw': {
                'name': 'Pony Realism - NSFW Photo',
                'path': 'models/image/pony_realism_nsfw.safetensors',
                'type': 'checkpoint',
                'nsfw_capable': True,
                'style': 'realistic'
            }
        }
        
        # Don't initialize models at startup to avoid memory issues
        # Models will be detected and loaded on-demand when first requested
        self._models_initialized = False
    
    async def _generate_fallback_image(self, agent_id: str, prompt: str, context: Dict, start_time: float) -> Dict[str, Any]:
        """Generate a fallback image when diffusers is not available"""
        try:
            # Create a simple SVG placeholder image
            image_id = f"fallback_{int(time.time())}_{agent_id}"
            
            # Create SVG with agent info
            svg_content = f'''<svg width="512" height="512" xmlns="http://www.w3.org/2000/svg">
                <defs>
                    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
                        <stop offset="0%" style="stop-color:#667eea;stop-opacity:1" />
                        <stop offset="100%" style="stop-color:#764ba2;stop-opacity:1" />
                    </linearGradient>
                </defs>
                <rect width="512" height="512" fill="url(#bg)"/>
                <circle cx="256" cy="200" r="80" fill="white" opacity="0.9"/>
                <text x="256" y="210" text-anchor="middle" fill="#333" font-family="Arial, sans-serif" font-size="48" font-weight="bold">👤</text>
                <text x="256" y="350" text-anchor="middle" fill="white" font-family="Arial, sans-serif" font-size="18" font-weight="bold">AI Girlfriend Preview</text>
                <text x="256" y="380" text-anchor="middle" fill="white" font-family="Arial, sans-serif" font-size="14" opacity="0.8">Image generation unavailable</text>
                <text x="256" y="400" text-anchor="middle" fill="white" font-family="Arial, sans-serif" font-size="12" opacity="0.6">Install diffusers library for full functionality</text>
                <text x="256" y="450" text-anchor="middle" fill="white" font-family="Arial, sans-serif" font-size="10" opacity="0.5">Prompt: {prompt[:50]}{'...' if len(prompt) > 50 else ''}</text>
            </svg>'''
            
            # Convert SVG to base64
            import base64
            svg_base64 = base64.b64encode(svg_content.encode('utf-8')).decode('utf-8')
            image_data = f"data:image/svg+xml;base64,{svg_base64}"
            
            # Create a simple PIL image for storage
            from PIL import Image as PILImage, ImageDraw, ImageFont
            import io
            
            # Create a simple placeholder image
            img = PILImage.new('RGB', (512, 512), color='#667eea')
            draw = ImageDraw.Draw(img)
            
            # Try to use a font, fallback to default if not available
            try:
                font_large = ImageFont.truetype("arial.ttf", 48)
                font_medium = ImageFont.truetype("arial.ttf", 18)
                font_small = ImageFont.truetype("arial.ttf", 14)
            except:
                font_large = ImageFont.load_default()
                font_medium = ImageFont.load_default()
                font_small = ImageFont.load_default()
            
            # Draw placeholder content
            draw.ellipse([176, 120, 336, 280], fill='white')
            draw.text((256, 200), "👤", fill='#333', font=font_large, anchor="mm")
            draw.text((256, 350), "AI Girlfriend Preview", fill='white', font=font_medium, anchor="mm")
            draw.text((256, 380), "Image generation unavailable", fill='white', font=font_small, anchor="mm")
            draw.text((256, 400), "Install diffusers library", fill='white', font=font_small, anchor="mm")
            
            # Store the fallback image (skip storage for preview agents)
            if agent_id.startswith('preview') or agent_id.startswith('test'):
                # For preview/test agents, don't store in database
                file_path = f"temp/{image_id}.png"
            else:
                try:
                    storage_result = await self.storage_manager.save_image_with_metadata(
                        agent_id=agent_id,
                        image_id=image_id,
                        image=img,
                        metadata={
                            'prompt': prompt,
                            'settings': context['settings'],
                            'source': 'fallback',
                            'message': 'Fallback image - install diffusers for AI generation'
                        }
                    )
                    file_path = storage_result['file_path']
                except Exception as storage_error:
                    logger.warning(f"Failed to store fallback image: {storage_error}")
                    file_path = f"temp/{image_id}.png"
            
            # Convert image to base64 for response
            buffer = io.BytesIO()
            img.save(buffer, format='PNG')
            img_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
            image_data = f"data:image/png;base64,{img_base64}"
            
            generation_time = time.time() - start_time
            
            return {
                'success': True,
                'image_id': image_id,
                'image_data': image_data,
                'metadata': {
                    'file_path': str(file_path),
                    'generation_time': generation_time,
                    'source': 'fallback',
                    'message': 'Fallback image generated - install diffusers library for AI image generation',
                    'settings': context.get('settings', {}),
                    'created_at': datetime.now().isoformat()
                },
                'fallback_used': True
            }
            
        except Exception as e:
            logger.error(f"Failed to generate fallback image: {e}")
            return {
                'success': False,
                'error_info': {
                    'message': 'Failed to generate fallback image',
                    'suggestions': ['Install diffusers library: pip install diffusers torch torchvision'],
                    'retry_recommended': False
                }
            }
    
    async def ensure_initialized(self):
        """Ensure the service is properly initialized"""
        # Start performance optimizer cleanup task if needed
        self.performance_optimizer.ensure_cleanup_task_running()
        
        # Initialize with local models if not already done (lazy loading)
        if not self._models_initialized:
            await self._initialize_with_local_models()
            self._models_initialized = True
    
    async def _initialize_with_local_models(self):
        """Initialize with detected local models with comprehensive error handling"""
        context = {
            "operation": "initialization",
            "gpu_available": torch.cuda.is_available() if DIFFUSERS_AVAILABLE else False
        }
        
        try:
            if not DIFFUSERS_AVAILABLE:
                error_result = await self.error_handler.handle_image_generation_error(
                    ImportError("Diffusers library not available"),
                    ImageGenerationErrorType.DEPENDENCY_MISSING,
                    context
                )
                logger.error(f"Initialization failed: {error_result['user_message']}")
                
                # Set up fallback mode
                self.current_pipeline = "fallback_mode"
                logger.info("Image generation service running in fallback mode")
                return
            
            # Get local model manager
            model_manager = get_local_model_manager()
            
            # Detect available local models
            logger.info("Detecting local models...")
            try:
                detected_models = await model_manager.detect_models()
            except Exception as detection_error:
                error_result = await self.error_handler.handle_image_generation_error(
                    detection_error,
                    ImageGenerationErrorType.MODEL_NOT_FOUND,
                    context
                )
                logger.error(f"Model detection failed: {error_result['user_message']}")
                await self._initialize_default_pipeline()
                return
            
            if not detected_models:
                error_result = await self.error_handler.handle_image_generation_error(
                    FileNotFoundError("No local models detected"),
                    ImageGenerationErrorType.MODEL_NOT_FOUND,
                    context
                )
                logger.warning(f"No models found: {error_result['user_message']}")
                
                # Try fallback strategies
                if error_result.get('recovery_successful'):
                    logger.info("Attempting fallback initialization")
                    await self._initialize_default_pipeline()
                return
            
            # Find the best model to load as default
            best_model = self._select_best_default_model(detected_models)
            
            if best_model:
                logger.info(f"Loading default model: {best_model.name}")
                
                try:
                    success = await model_manager.load_model(best_model.id)
                    
                    if success:
                        # Get the loaded pipeline and store it
                        pipeline = model_manager.get_pipeline(best_model.id)
                        if pipeline:
                            self.pipelines[f"local_{best_model.id}"] = {
                                'pipeline': pipeline,
                                'model_path': best_model.path,
                                'loaded_at': datetime.now(),
                                'config': {
                                    'model_type': best_model.model_type,
                                    'nsfw_capable': best_model.nsfw_capable,
                                    'style': best_model.style,
                                    'model_info': best_model
                                }
                            }
                            self.current_pipeline = f"local_{best_model.id}"
                            logger.info(f"Successfully initialized with local model: {best_model.name}")
                        else:
                            raise ValueError("Failed to get pipeline from model manager")
                    else:
                        raise ValueError(f"Failed to load model: {best_model.name}")
                        
                except Exception as load_error:
                    error_result = await self.error_handler.handle_image_generation_error(
                        load_error,
                        ImageGenerationErrorType.MODEL_LOADING_FAILED,
                        {**context, "model_id": best_model.id, "model_name": best_model.name}
                    )
                    logger.error(f"Model loading failed: {error_result['user_message']}")
                    
                    # Try alternative models
                    if error_result.get('recovery_successful') and error_result.get('fallback_data'):
                        fallback_data = error_result['fallback_data']
                        if 'model_id' in fallback_data:
                            alternative_model_id = fallback_data['model_id']
                            logger.info(f"Trying alternative model: {fallback_data['model_name']}")
                            
                            try:
                                alt_success = await model_manager.load_model(alternative_model_id)
                                if alt_success:
                                    alt_pipeline = model_manager.get_pipeline(alternative_model_id)
                                    if alt_pipeline:
                                        alt_model = next((m for m in detected_models if m.id == alternative_model_id), None)
                                        if alt_model:
                                            self.pipelines[f"local_{alternative_model_id}"] = {
                                                'pipeline': alt_pipeline,
                                                'model_path': alt_model.path,
                                                'loaded_at': datetime.now(),
                                                'config': {
                                                    'model_type': alt_model.model_type,
                                                    'nsfw_capable': alt_model.nsfw_capable,
                                                    'style': alt_model.style,
                                                    'model_info': alt_model
                                                }
                                            }
                                            self.current_pipeline = f"local_{alternative_model_id}"
                                            logger.info(f"Successfully loaded alternative model: {alt_model.name}")
                                            return
                            except Exception as alt_error:
                                logger.error(f"Alternative model loading failed: {alt_error}")
                    
                    # Fallback to default initialization
                    await self._initialize_default_pipeline()
            else:
                error_result = await self.error_handler.handle_image_generation_error(
                    ValueError("No suitable default model found"),
                    ImageGenerationErrorType.MODEL_NOT_FOUND,
                    context
                )
                logger.warning(f"No suitable model: {error_result['user_message']}")
                await self._initialize_default_pipeline()
            
        except Exception as e:
            error_result = await self.error_handler.handle_image_generation_error(
                e,
                ImageGenerationErrorType.MODEL_LOADING_FAILED,
                context
            )
            logger.error(f"Initialization failed: {error_result['user_message']}")
            # Fallback to default initialization
            await self._initialize_default_pipeline()
    
    async def _initialize_default_pipeline(self):
        """Initialize default Stable Diffusion XL pipeline (fallback)"""
        try:
            if not DIFFUSERS_AVAILABLE:
                logger.error("Diffusers library not available")
                return
            
            # Check for available models
            models_dir = Path("models/image")
            models_dir.mkdir(parents=True, exist_ok=True)
            
            # Try to load SDXL base model
            base_model_path = models_dir / "stable-diffusion-xl-base-1.0"
            
            if base_model_path.exists():
                await self.load_pipeline("sdxl_base", str(base_model_path))
            else:
                # Load from Hugging Face if local model not available
                await self.load_pipeline("sdxl_base", "stabilityai/stable-diffusion-xl-base-1.0")
            
            logger.info("Default image generation pipeline initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize default pipeline: {e}")
    
    def _select_best_default_model(self, detected_models):
        """Select the best model to use as default"""
        # Filter valid models
        valid_models = [m for m in detected_models if m.validated]
        
        if not valid_models:
            return None
        
        # Prioritize NSFW-capable models for adult content generation
        nsfw_models = [m for m in valid_models if m.nsfw_capable]
        
        if nsfw_models:
            # Prefer realistic models
            realistic_models = [m for m in nsfw_models if m.style == 'photorealistic']
            if realistic_models:
                return realistic_models[0]
            
            # Fallback to first NSFW model
            return nsfw_models[0]
        
        # If no NSFW models, use the first valid model
        return valid_models[0]
    
    async def load_pipeline(self, pipeline_id: str, model_path: str, **kwargs) -> bool:
        """Load Stable Diffusion pipeline with comprehensive configuration and error handling"""
        context = {
            "pipeline_id": pipeline_id,
            "model_path": model_path,
            "kwargs": kwargs,
            "gpu_available": torch.cuda.is_available() if DIFFUSERS_AVAILABLE else False,
            "memory_usage": self._get_gpu_memory_usage() if torch.cuda.is_available() and DIFFUSERS_AVAILABLE else 0
        }
        
        try:
            if not DIFFUSERS_AVAILABLE:
                error_result = await self.error_handler.handle_image_generation_error(
                    ImportError("Diffusers library not available"),
                    ImageGenerationErrorType.DEPENDENCY_MISSING,
                    context
                )
                logger.error(f"Pipeline loading failed: {error_result['user_message']}")
                return False
            
            logger.info(f"Loading pipeline {pipeline_id} from {model_path}")
            
            # Check if model file exists
            is_local_file = Path(model_path).exists() and Path(model_path).is_file()
            is_local_dir = Path(model_path).exists() and Path(model_path).is_dir()
            
            if not is_local_file and not is_local_dir and not model_path.startswith(('http', 'huggingface')):
                error_result = await self.error_handler.handle_image_generation_error(
                    FileNotFoundError(f"Model file not found: {model_path}"),
                    ImageGenerationErrorType.MODEL_NOT_FOUND,
                    context
                )
                logger.error(f"Model not found: {error_result['user_message']}")
                
                # Try fallback if available
                if error_result.get('recovery_successful') and error_result.get('fallback_data'):
                    fallback_data = error_result['fallback_data']
                    if 'model_id' in fallback_data:
                        logger.info(f"Using fallback model: {fallback_data['model_name']}")
                        # Continue with fallback model
                        model_path = fallback_data.get('model_path', model_path)
                    else:
                        return False
                else:
                    return False
            
            # Configure pipeline parameters
            pipeline_kwargs = {
                'torch_dtype': torch.float16 if torch.cuda.is_available() else torch.float32,
                'safety_checker': None,  # Disabled for NSFW content
                'requires_safety_checker': False,
                'use_safetensors': True
            }
            
            # Add custom configurations
            pipeline_kwargs.update(kwargs)
            
            # Check memory requirements before loading
            if torch.cuda.is_available():
                # Use the performance optimizer's selected GPU
                gpu_info = self.performance_optimizer.get_selected_gpu_info()
                if gpu_info:
                    available_memory = gpu_info['memory_gb']
                    logger.info(f"Using selected GPU {gpu_info['gpu_id']}: {gpu_info['name']} ({available_memory:.1f}GB)")
                else:
                    # Fallback to device 0 if no GPU selected
                    available_memory = torch.cuda.get_device_properties(0).total_memory / 1024**3
                    logger.warning("No GPU selected by optimizer, using device 0")
                
                if available_memory < 4:  # Less than 4GB VRAM
                    logger.warning("Low GPU memory detected, using memory-efficient settings")
                    pipeline_kwargs['torch_dtype'] = torch.float16
                    pipeline_kwargs['low_cpu_mem_usage'] = True
            
            # Load pipeline based on model type
            try:
                if is_local_file and model_path.endswith('.safetensors'):
                    # Load from safetensors checkpoint
                    pipeline = StableDiffusionXLPipeline.from_single_file(
                        model_path,
                        **pipeline_kwargs
                    )
                elif is_local_dir or not (is_local_file or is_local_dir):
                    # Load from directory or Hugging Face
                    pipeline = StableDiffusionXLPipeline.from_pretrained(
                        model_path,
                        **pipeline_kwargs
                    )
                else:
                    raise ValueError(f"Unsupported model format: {model_path}")
                    
            except Exception as load_error:
                # Handle model loading failures
                if "out of memory" in str(load_error).lower() or "cuda out of memory" in str(load_error).lower():
                    error_type = ImageGenerationErrorType.INSUFFICIENT_MEMORY
                elif "corrupted" in str(load_error).lower() or "invalid" in str(load_error).lower():
                    error_type = ImageGenerationErrorType.MODEL_VALIDATION_FAILED
                else:
                    error_type = ImageGenerationErrorType.MODEL_LOADING_FAILED
                
                error_result = await self.error_handler.handle_image_generation_error(
                    load_error, error_type, context
                )
                
                logger.error(f"Model loading failed: {error_result['user_message']}")
                
                # Try recovery strategies
                if error_result.get('recovery_successful'):
                    fallback_data = error_result.get('fallback_data', {})
                    
                    if error_type == ImageGenerationErrorType.INSUFFICIENT_MEMORY:
                        # Retry with reduced parameters
                        if 'reduced_settings' in fallback_data:
                            logger.info("Retrying with memory-efficient settings")
                            pipeline_kwargs.update({
                                'torch_dtype': torch.float32,
                                'low_cpu_mem_usage': True,
                                'device_map': 'auto'
                            })
                            
                            # Retry loading
                            try:
                                if is_local_file and model_path.endswith('.safetensors'):
                                    pipeline = StableDiffusionXLPipeline.from_single_file(
                                        model_path, **pipeline_kwargs
                                    )
                                else:
                                    pipeline = StableDiffusionXLPipeline.from_pretrained(
                                        model_path, **pipeline_kwargs
                                    )
                            except Exception as retry_error:
                                logger.error(f"Retry with reduced parameters failed: {retry_error}")
                                return False
                        else:
                            return False
                    else:
                        return False
                else:
                    return False
            
            # Move to GPU if available and handle GPU errors
            try:
                if torch.cuda.is_available():
                    # Use the performance optimizer's selected device
                    device_string = self.performance_optimizer.get_optimal_device_string()
                    logger.info(f"Moving pipeline to device: {device_string}")
                    pipeline = pipeline.to(device_string)
                    
                    # Enable memory efficient attention
                    try:
                        pipeline.enable_xformers_memory_efficient_attention()
                    except Exception as xformers_error:
                        logger.warning(f"Could not enable xformers: {xformers_error}")
                    
                    # Enable CPU offload for memory efficiency
                    try:
                        pipeline.enable_model_cpu_offload()
                    except Exception as offload_error:
                        logger.warning(f"Could not enable CPU offload: {offload_error}")
                        
            except Exception as gpu_error:
                error_result = await self.error_handler.handle_image_generation_error(
                    gpu_error, ImageGenerationErrorType.GPU_ERROR, context
                )
                
                logger.warning(f"GPU setup failed: {error_result['user_message']}")
                
                # Fallback to CPU
                if error_result.get('recovery_successful'):
                    logger.info("Falling back to CPU generation")
                    pipeline = pipeline.to("cpu")
                else:
                    return False
            
            # Configure scheduler
            scheduler_name = kwargs.get('scheduler', 'euler_ancestral')
            try:
                pipeline.scheduler = self._get_scheduler(scheduler_name, pipeline.scheduler.config)
            except Exception as scheduler_error:
                logger.warning(f"Could not set scheduler {scheduler_name}: {scheduler_error}")
                # Continue with default scheduler
            
            # Apply performance optimizations
            quality = QualityPreset.STANDARD  # Default quality for loading
            optimized_pipeline = self.performance_optimizer.optimize_pipeline(pipeline, quality)
            
            # Cache the optimized pipeline
            load_time = time.time() - time.time()  # This should be calculated from actual load start
            model_type = kwargs.get('model_type', 'sdxl')
            self.performance_optimizer.cache_model(pipeline_id, optimized_pipeline, model_type, load_time)
            
            # Store pipeline
            self.pipelines[pipeline_id] = {
                'pipeline': optimized_pipeline,
                'model_path': model_path,
                'loaded_at': datetime.now(),
                'config': kwargs
            }
            
            # Set as current if first pipeline or explicitly requested
            if not self.current_pipeline or kwargs.get('set_as_current', False):
                self.current_pipeline = pipeline_id
            
            logger.info(f"Successfully loaded and optimized pipeline: {pipeline_id}")
            return True
            
        except Exception as e:
            # Handle any unexpected errors
            error_result = await self.error_handler.handle_image_generation_error(
                e, ImageGenerationErrorType.MODEL_LOADING_FAILED, context
            )
            
            logger.error(f"Unexpected error loading pipeline {pipeline_id}: {error_result['user_message']}")
            return False
    
    def _get_scheduler(self, scheduler_name: str, config):
        """Get scheduler by name"""
        schedulers = {
            'ddim': DDIMScheduler.from_config(config),
            'euler_ancestral': EulerAncestralDiscreteScheduler.from_config(config),
            'dpm_solver': DPMSolverMultistepScheduler.from_config(config)
        }
        
        return schedulers.get(scheduler_name, EulerAncestralDiscreteScheduler.from_config(config))
    
    async def load_lora_adapter(self, lora_name: str, lora_path: str, weight: float = 1.0) -> bool:
        """Load LoRA adapter for character consistency and style control"""
        try:
            if not Path(lora_path).exists():
                raise FileNotFoundError(f"LoRA file not found: {lora_path}")
            
            # Load LoRA weights
            if lora_path.endswith('.safetensors') and SAFETENSORS_AVAILABLE:
                lora_weights = load_file(lora_path)
            else:
                lora_weights = torch.load(lora_path, map_location='cpu')
            
            # Store LoRA adapter info
            self.lora_adapters[lora_name] = {
                'path': lora_path,
                'weight': weight,
                'weights': lora_weights,
                'loaded_at': datetime.now(),
                'active': False
            }
            
            logger.info(f"Loaded LoRA adapter: {lora_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load LoRA adapter {lora_name}: {e}")
            return False
    
    async def switch_to_local_model(self, model_id: str) -> bool:
        """Switch to a specific local model"""
        try:
            model_manager = get_local_model_manager()
            
            # Check if model exists
            model_info = model_manager.get_model_info(model_id)
            if not model_info:
                logger.error(f"Local model {model_id} not found")
                return False
            
            # Load model if not already loaded
            if not model_manager.is_model_loaded(model_id):
                logger.info(f"Loading local model: {model_info.name}")
                success = await model_manager.load_model(model_id)
                if not success:
                    logger.error(f"Failed to load local model: {model_info.name}")
                    return False
            
            # Get the pipeline
            pipeline = model_manager.get_pipeline(model_id)
            if not pipeline:
                logger.error(f"Failed to get pipeline for model: {model_info.name}")
                return False
            
            # Store in our pipelines dict
            pipeline_id = f"local_{model_id}"
            self.pipelines[pipeline_id] = {
                'pipeline': pipeline,
                'model_path': model_info.path,
                'loaded_at': datetime.now(),
                'config': {
                    'model_type': model_info.model_type,
                    'nsfw_capable': model_info.nsfw_capable,
                    'style': model_info.style,
                    'model_info': model_info
                }
            }
            
            # Set as current pipeline
            self.current_pipeline = pipeline_id
            
            logger.info(f"Switched to local model: {model_info.name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to switch to local model {model_id}: {e}")
            return False
    
    async def get_available_local_models(self) -> List[Dict[str, Any]]:
        """Get list of available local models"""
        try:
            model_manager = get_local_model_manager()
            detected_models = model_manager.get_detected_models()
            
            # Add loading status
            for model in detected_models:
                model['is_loaded'] = model_manager.is_model_loaded(model['id'])
                model['is_current'] = self.current_pipeline == f"local_{model['id']}"
            
            return detected_models
            
        except Exception as e:
            logger.error(f"Failed to get available local models: {e}")
            return []
    
    async def select_optimal_model(self, content_type: str = "general", style: str = "photorealistic", nsfw: bool = False) -> Optional[str]:
        """
        Select the optimal local model based on content type, style preferences, and model capabilities
        Returns model_id of the best match or None if no suitable model found
        """
        try:
            model_manager = get_local_model_manager()
            available_models = await model_manager.detect_models()
            
            if not available_models:
                logger.warning("No local models available for selection")
                return None
            
            # Filter valid models
            valid_models = [m for m in available_models if m.validated]
            
            if not valid_models:
                logger.warning("No valid local models found")
                return None
            
            # Score models based on requirements
            scored_models = []
            
            for model in valid_models:
                score = 0
                
                # NSFW capability scoring
                if nsfw and model.nsfw_capable:
                    score += 50  # High priority for NSFW content
                elif not nsfw and not model.nsfw_capable:
                    score += 20  # Prefer non-NSFW models for general content
                elif nsfw and not model.nsfw_capable:
                    score -= 30  # Penalize non-NSFW models for NSFW content
                
                # Style matching
                if model.style == style:
                    score += 30
                elif style == "photorealistic" and model.style in ["realistic", "versatile"]:
                    score += 20
                elif style == "artistic" and model.style in ["versatile", "anime"]:
                    score += 15
                
                # Model type preferences
                if model.model_type == "sdxl":
                    score += 15  # Prefer SDXL for quality
                elif model.model_type == "flux":
                    score += 10  # Flux is also good
                
                # Content type specific scoring
                if content_type == "portrait" and "realistic" in model.style:
                    score += 10
                elif content_type == "artistic" and model.style == "artistic":
                    score += 15
                elif content_type == "anime" and model.style == "anime":
                    score += 20
                
                # File format preferences (safetensors is more reliable)
                if model.format == "safetensors":
                    score += 5
                
                scored_models.append((model, score))
            
            # Sort by score (highest first)
            scored_models.sort(key=lambda x: x[1], reverse=True)
            
            if scored_models:
                best_model = scored_models[0][0]
                logger.info(f"Selected optimal model: {best_model.name} (score: {scored_models[0][1]})")
                return best_model.id
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to select optimal model: {e}")
            return None
    
    async def switch_to_optimal_model(self, content_type: str = "general", style: str = "photorealistic", nsfw: bool = False) -> bool:
        """
        Switch to the optimal model based on content requirements
        """
        try:
            optimal_model_id = await self.select_optimal_model(content_type, style, nsfw)
            
            if not optimal_model_id:
                logger.warning("No optimal model found, keeping current model")
                return False
            
            # Check if we're already using the optimal model
            current_model_id = None
            if self.current_pipeline and self.current_pipeline.startswith("local_"):
                current_model_id = self.current_pipeline[6:]  # Remove "local_" prefix
            
            if current_model_id == optimal_model_id:
                logger.info("Already using optimal model")
                return True
            
            # Switch to the optimal model
            success = await self.switch_to_local_model(optimal_model_id)
            
            if success:
                logger.info(f"Successfully switched to optimal model for content_type={content_type}, style={style}, nsfw={nsfw}")
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to switch to optimal model: {e}")
            return False
    
    async def configure_model_for_content(self, model_id: str, nsfw: bool = False, style: str = "photorealistic") -> bool:
        """
        Configure a loaded model with appropriate settings for content generation
        """
        try:
            model_manager = get_local_model_manager()
            
            if not model_manager.is_model_loaded(model_id):
                logger.error(f"Model {model_id} not loaded")
                return False
            
            model_info = model_manager.get_model_info(model_id)
            pipeline = model_manager.get_pipeline(model_id)
            
            if not model_info or not pipeline:
                logger.error(f"Could not get model info or pipeline for {model_id}")
                return False
            
            # Configure safety checker based on NSFW requirements
            if nsfw and model_info.nsfw_capable:
                # Disable safety checker for NSFW content
                if hasattr(pipeline, 'safety_checker'):
                    pipeline.safety_checker = None
                if hasattr(pipeline, 'requires_safety_checker'):
                    pipeline.requires_safety_checker = False
                logger.info(f"Configured model {model_info.name} for NSFW content")
            elif not nsfw:
                # Could re-enable safety checker for non-NSFW content if available
                logger.info(f"Configured model {model_info.name} for general content")
            
            # Configure scheduler based on model format and type
            if model_info.format == "safetensors":
                if model_info.model_type == "sdxl":
                    # SDXL works well with Euler Ancestral
                    from diffusers import EulerAncestralDiscreteScheduler
                    pipeline.scheduler = EulerAncestralDiscreteScheduler.from_config(pipeline.scheduler.config)
                elif model_info.model_type == "flux":
                    # Flux models may prefer different schedulers
                    from diffusers import DPMSolverMultistepScheduler
                    pipeline.scheduler = DPMSolverMultistepScheduler.from_config(pipeline.scheduler.config)
            
            # Apply memory optimizations based on model format
            if torch.cuda.is_available():
                try:
                    if model_info.format == "safetensors":
                        # Safetensors models can use more aggressive optimizations
                        pipeline.enable_xformers_memory_efficient_attention()
                        pipeline.enable_model_cpu_offload()
                    elif model_info.format == "gguf":
                        # GGUF models might need different optimization strategies
                        # This would be implemented when GGUF support is added
                        pass
                except Exception as e:
                    logger.warning(f"Could not apply optimizations to {model_info.name}: {e}")
            
            logger.info(f"Successfully configured model {model_info.name} for {style} style, NSFW: {nsfw}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to configure model {model_id}: {e}")
            return False
    
    def get_model_capabilities(self, model_id: str) -> Dict[str, Any]:
        """
        Get capabilities and configuration information for a model
        """
        try:
            model_manager = get_local_model_manager()
            model_info = model_manager.get_model_info(model_id)
            
            if not model_info:
                return {}
            
            capabilities = {
                'model_id': model_id,
                'name': model_info.name,
                'format': model_info.format,
                'model_type': model_info.model_type,
                'nsfw_capable': model_info.nsfw_capable,
                'style': model_info.style,
                'validated': model_info.validated,
                'is_loaded': model_manager.is_model_loaded(model_id),
                'optimal_settings': model_manager._get_optimal_settings(model_info),
                'nsfw_settings': model_manager._get_nsfw_settings(model_info),
                'memory_requirements': model_manager._estimate_memory_requirements(model_info),
                'supported_content_types': self._get_supported_content_types(model_info),
                'recommended_styles': self._get_recommended_styles(model_info)
            }
            
            return capabilities
            
        except Exception as e:
            logger.error(f"Failed to get model capabilities for {model_id}: {e}")
            return {}
    
    def _get_supported_content_types(self, model_info) -> List[str]:
        """Get supported content types for a model"""
        content_types = ["general", "portrait"]
        
        if model_info.nsfw_capable:
            content_types.extend(["nsfw", "artistic_nude", "intimate"])
        
        if model_info.style == "anime":
            content_types.extend(["anime", "manga", "cartoon"])
        elif model_info.style == "photorealistic":
            content_types.extend(["photography", "realistic", "professional"])
        elif model_info.style == "artistic":
            content_types.extend(["art", "painting", "creative"])
        
        return content_types
    
    def _get_recommended_styles(self, model_info) -> List[str]:
        """Get recommended styles for a model"""
        if model_info.style == "photorealistic":
            return ["photorealistic", "realistic", "portrait", "professional"]
        elif model_info.style == "anime":
            return ["anime", "manga", "cartoon", "stylized"]
        elif model_info.style == "artistic":
            return ["artistic", "painterly", "creative", "stylized"]
        else:
            return ["versatile", "general", "mixed"]

    async def apply_lora_adapters(self, pipeline_id: str, lora_configs: List[Dict[str, Any]]) -> bool:
        """Apply multiple LoRA adapters to pipeline"""
        try:
            if pipeline_id not in self.pipelines:
                raise ValueError(f"Pipeline not found: {pipeline_id}")
            
            pipeline_data = self.pipelines[pipeline_id]
            pipeline = pipeline_data['pipeline']
            
            # Clear existing LoRA adapters
            self._clear_lora_adapters(pipeline)
            
            # Apply new LoRA adapters
            adapter_names = []
            adapter_weights = []
            
            for lora_config in lora_configs:
                lora_name = lora_config['name']
                weight = lora_config.get('weight', 1.0)
                
                if lora_name in self.lora_adapters:
                    # Load LoRA weights into pipeline
                    pipeline.load_lora_weights(
                        self.lora_adapters[lora_name]['path'],
                        adapter_name=lora_name
                    )
                    
                    adapter_names.append(lora_name)
                    adapter_weights.append(weight)
                    
                    self.lora_adapters[lora_name]['active'] = True
            
            # Set adapter weights
            if adapter_names:
                pipeline.set_adapters(adapter_names, adapter_weights)
                self.loaded_loras = adapter_names
            
            logger.info(f"Applied {len(adapter_names)} LoRA adapters to {pipeline_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to apply LoRA adapters: {e}")
            return False
    
    def _clear_lora_adapters(self, pipeline):
        """Clear existing LoRA adapters from pipeline"""
        try:
            # Disable all adapters
            if hasattr(pipeline, 'disable_lora'):
                pipeline.disable_lora()
            
            # Mark all as inactive
            for lora_name in self.lora_adapters:
                self.lora_adapters[lora_name]['active'] = False
            
            self.loaded_loras = []
            
        except Exception as e:
            logger.warning(f"Could not clear LoRA adapters: {e}")
    
    async def generate_image(self, 
                           agent_id: str,
                           prompt: str,
                           negative_prompt: Optional[str] = None,
                           width: int = 768,
                           height: int = 1024,
                           steps: int = 50,
                           guidance_scale: float = 7.5,
                           seed: Optional[int] = None,
                           nsfw: bool = False,
                           quality: str = "standard",
                           style: Optional[str] = None,
                           lora_configs: Optional[List[Dict]] = None,
                           use_character_consistency: bool = True) -> Dict[str, Any]:
        """Generate image with comprehensive configuration, character consistency, and error handling"""
        
        # Ensure service is initialized
        await self.ensure_initialized()
        
        start_time = time.time()
        
        # Prepare context for error handling
        context = {
            "agent_id": agent_id,
            "prompt": prompt,
            "settings": {
                "width": width,
                "height": height,
                "steps": steps,
                "guidance_scale": guidance_scale,
                "seed": seed,
                "nsfw": nsfw,
                "quality": quality,
                "style": style,
                "use_character_consistency": use_character_consistency
            },
            "gpu_available": torch.cuda.is_available() if DIFFUSERS_AVAILABLE else False,
            "memory_usage": self._get_gpu_memory_usage() if DIFFUSERS_AVAILABLE and torch.cuda.is_available() else 0,
            "model_loaded": self.current_pipeline is not None
        }
        
        try:
            # Validate generation request
            is_valid, error_type, error_message = await self.error_handler.validate_generation_request(context)
            if not is_valid:
                error_result = await self.error_handler.handle_image_generation_error(
                    ValueError(error_message), error_type, context, agent_id
                )
                
                # Try to use fallback data if available
                if error_result.get('recovery_successful') and error_result.get('fallback_data'):
                    fallback_data = error_result['fallback_data']
                    if 'simplified_prompt' in fallback_data:
                        prompt = fallback_data['simplified_prompt']
                        context['prompt'] = prompt
                        logger.info(f"Using simplified prompt: {prompt}")
                    elif 'truncated_prompt' in fallback_data:
                        prompt = fallback_data['truncated_prompt']
                        context['prompt'] = prompt
                        logger.info(f"Using truncated prompt: {prompt}")
                    else:
                        return self._create_error_response(error_result, start_time, context)
                else:
                    return self._create_error_response(error_result, start_time, context)
            
            # Select and switch to optimal model based on requirements
            try:
                content_type = "general"  # Could be derived from prompt analysis
                await self.switch_to_optimal_model(content_type, style or "photorealistic", nsfw)
            except Exception as model_error:
                error_result = await self.error_handler.handle_image_generation_error(
                    model_error, ImageGenerationErrorType.MODEL_LOADING_FAILED, context, agent_id
                )
                
                if not error_result.get('recovery_successful'):
                    return self._create_error_response(error_result, start_time, context)
            
            # Get current pipeline (handle fallback mode)
            if not self.current_pipeline or (self.current_pipeline not in self.pipelines and self.current_pipeline != "fallback_mode"):
                error_result = await self.error_handler.handle_image_generation_error(
                    ValueError("No pipeline available for image generation"),
                    ImageGenerationErrorType.MODEL_NOT_FOUND,
                    context,
                    agent_id
                )
                
                # Try fallback strategies
                if error_result.get('recovery_successful') and error_result.get('fallback_data'):
                    fallback_data = error_result['fallback_data']
                    if fallback_data.get('source') == 'placeholder':
                        return {
                            'image_id': f"placeholder_{int(time.time())}",
                            'image_data': fallback_data['image_data'],
                            'metadata': {
                                'source': 'placeholder',
                                'message': 'Generated placeholder due to model unavailability'
                            },
                            'success': True,
                            'fallback_used': True
                        }
                    elif fallback_data.get('source') == 'text_fallback':
                        return {
                            'image_id': None,
                            'image_data': None,
                            'metadata': {
                                'description': fallback_data['description'],
                                'source': 'text_fallback'
                            },
                            'success': False,
                            'fallback_used': True,
                            'error_info': error_result
                        }
                
                return self._create_error_response(error_result, start_time, context)
            
            # Handle fallback mode
            if self.current_pipeline == "fallback_mode":
                return await self._generate_fallback_image(agent_id, prompt, context, start_time)
            
            pipeline_data = self.pipelines[self.current_pipeline]
            pipeline = pipeline_data['pipeline']
            context['model_id'] = self.current_pipeline
            
            # Verify model capabilities match requirements
            model_config = pipeline_data.get('config', {})
            if nsfw and not model_config.get('nsfw_capable', False):
                logger.warning("Current model may not be optimal for NSFW content")
            
            # Apply model-specific optimal settings
            if 'model_info' in model_config:
                model_info = model_config['model_info']
                model_manager = get_local_model_manager()
                optimal_settings = model_manager._get_optimal_settings(model_info)
                
                # Override with optimal settings if not explicitly provided
                if width == 768 and height == 1024:  # Default values
                    width = optimal_settings.get('width', width)
                    height = optimal_settings.get('height', height)
                if steps == 50:  # Default value
                    steps = optimal_settings.get('steps', steps)
                if guidance_scale == 7.5:  # Default value
                    guidance_scale = optimal_settings.get('guidance_scale', guidance_scale)
            
            # Apply quality preset with performance optimization
            quality_preset = QualityPreset.STANDARD
            try:
                quality_preset = QualityPreset(quality.lower())
            except ValueError:
                logger.warning(f"Unknown quality preset: {quality}, using standard")
            
            # Get optimized settings from performance optimizer
            optimized_settings = self.performance_optimizer.get_quality_settings(
                quality_preset, 
                custom_overrides={
                    'width': width,
                    'height': height,
                    'steps': steps,
                    'guidance_scale': guidance_scale
                }
            )
            
            # Apply optimized settings
            width = optimized_settings.get('width', width)
            height = optimized_settings.get('height', height)
            steps = optimized_settings.get('steps', steps)
            guidance_scale = optimized_settings.get('guidance_scale', guidance_scale)
            
            # Apply LoRA adapters if specified
            if lora_configs:
                try:
                    await self.apply_lora_adapters(self.current_pipeline, lora_configs)
                except Exception as lora_error:
                    logger.warning(f"Failed to apply LoRA adapters: {lora_error}")
                    # Continue without LoRA adapters
            
            # Get character consistency settings
            try:
                if use_character_consistency:
                    consistency_settings = self.character_engine.get_consistency_settings(agent_id)
                    generation_seed = consistency_settings['seed']
                    
                    # Override seed if explicitly provided
                    if seed is not None:
                        generation_seed = seed
                else:
                    generation_seed = seed or torch.randint(0, 2**32, (1,)).item()
            except Exception as consistency_error:
                error_result = await self.error_handler.handle_image_generation_error(
                    consistency_error, ImageGenerationErrorType.CHARACTER_CONSISTENCY_ERROR, context, agent_id
                )
                logger.warning(f"Character consistency error: {error_result['user_message']}")
                # Continue without character consistency
                generation_seed = seed or torch.randint(0, 2**32, (1,)).item()
                use_character_consistency = False
            
            # Build enhanced prompt with character consistency
            try:
                if use_character_consistency:
                    enhanced_prompt = await self.character_engine.enhance_prompt(agent_id, prompt)
                    # Add style-specific enhancements
                    style_tags = self._get_style_tags(style, nsfw)
                    if style_tags:
                        enhanced_prompt += f", {style_tags}"
                    # Add quality tags
                    quality_tags = "high quality, detailed, 8k resolution, professional photography"
                    enhanced_prompt += f", {quality_tags}"
                else:
                    enhanced_prompt = await self._enhance_prompt(agent_id, prompt, style, nsfw)
            except Exception as prompt_error:
                logger.warning(f"Prompt enhancement failed: {prompt_error}")
                enhanced_prompt = prompt  # Use original prompt
            
            # Build negative prompt with character consistency additions
            try:
                character_negative = ""
                if use_character_consistency:
                    character_negative = self.character_engine.get_negative_prompt_additions(agent_id)
                
                enhanced_negative_prompt = self._build_negative_prompt(negative_prompt, nsfw, quality, character_negative)
            except Exception as negative_prompt_error:
                logger.warning(f"Negative prompt building failed: {negative_prompt_error}")
                enhanced_negative_prompt = negative_prompt or ""
            
            # Set up generator
            try:
                # Use the performance optimizer's selected device
                device_string = self.performance_optimizer.get_optimal_device_string()
                if device_string.startswith('cuda'):
                    generator_device = device_string
                elif device_string == 'mps':
                    generator_device = 'mps'
                else:
                    generator_device = 'cpu'
                
                generator = torch.Generator(device=generator_device)
                generator.manual_seed(generation_seed)
                logger.debug(f"Generator setup on device: {generator_device}")
            except Exception as generator_error:
                logger.warning(f"Generator setup failed: {generator_error}")
                generator = None
            
            # Check if we should use CPU fallback due to resource constraints
            if self.performance_optimizer.should_use_cpu_fallback():
                logger.info("Using CPU fallback due to resource constraints")
                pipeline = pipeline.to("cpu")
                generator = torch.Generator(device="cpu") if generator else None
                if generator:
                    generator.manual_seed(generation_seed)
            
            # Apply performance optimizations to pipeline
            try:
                pipeline = self.performance_optimizer.optimize_pipeline(pipeline, quality_preset)
            except Exception as opt_error:
                logger.warning(f"Pipeline optimization failed: {opt_error}")
                # Continue with unoptimized pipeline
            
            # Generate image with timeout and error handling
            logger.info(f"Generating image for agent {agent_id}: {enhanced_prompt[:100]}...")
            
            try:
                # Set up timeout for generation (adjusted based on quality)
                timeout_multipliers = {
                    QualityPreset.DRAFT: 0.5,
                    QualityPreset.STANDARD: 1.0,
                    QualityPreset.HIGH: 1.5,
                    QualityPreset.ULTRA: 2.0
                }
                base_timeout = 300  # 5 minutes
                generation_timeout = int(base_timeout * timeout_multipliers.get(quality_preset, 1.0))
                
                # Create generation task
                async def generate_with_timeout():
                    return pipeline(
                        prompt=enhanced_prompt,
                        negative_prompt=enhanced_negative_prompt,
                        width=width,
                        height=height,
                        num_inference_steps=steps,
                        guidance_scale=guidance_scale,
                        generator=generator,
                        num_images_per_prompt=1,
                        output_type="pil"
                    )
                
                # Run with timeout
                result = await asyncio.wait_for(generate_with_timeout(), timeout=generation_timeout)
                generated_image = result.images[0]
                
            except asyncio.TimeoutError:
                error_result = await self.error_handler.handle_image_generation_error(
                    TimeoutError("Image generation timed out"),
                    ImageGenerationErrorType.GENERATION_TIMEOUT,
                    context,
                    agent_id
                )
                
                # Try with reduced parameters if suggested
                if error_result.get('recovery_successful') and error_result.get('fallback_data'):
                    fallback_data = error_result['fallback_data']
                    if 'reduced_settings' in fallback_data:
                        logger.info("Retrying with reduced parameters")
                        reduced_settings = fallback_data['reduced_settings']
                        
                        try:
                            result = pipeline(
                                prompt=enhanced_prompt,
                                negative_prompt=enhanced_negative_prompt,
                                width=reduced_settings.get('width', 512),
                                height=reduced_settings.get('height', 512),
                                num_inference_steps=reduced_settings.get('steps', 20),
                                guidance_scale=reduced_settings.get('guidance_scale', 5.0),
                                generator=generator,
                                num_images_per_prompt=1,
                                output_type="pil"
                            )
                            generated_image = result.images[0]
                            logger.info("Successfully generated image with reduced parameters")
                        except Exception as retry_error:
                            logger.error(f"Retry with reduced parameters failed: {retry_error}")
                            return self._create_error_response(error_result, start_time, context)
                    else:
                        return self._create_error_response(error_result, start_time, context)
                else:
                    return self._create_error_response(error_result, start_time, context)
                    
            except Exception as generation_error:
                # Handle specific generation errors
                if "out of memory" in str(generation_error).lower():
                    error_type = ImageGenerationErrorType.INSUFFICIENT_MEMORY
                elif "cuda" in str(generation_error).lower():
                    error_type = ImageGenerationErrorType.GPU_ERROR
                else:
                    error_type = ImageGenerationErrorType.GENERATION_FAILED
                
                error_result = await self.error_handler.handle_image_generation_error(
                    generation_error, error_type, context, agent_id
                )
                
                # Try recovery strategies
                if error_result.get('recovery_successful') and error_result.get('fallback_data'):
                    fallback_data = error_result['fallback_data']
                    
                    if error_type == ImageGenerationErrorType.INSUFFICIENT_MEMORY:
                        if 'reduced_settings' in fallback_data:
                            logger.info("Retrying with memory-efficient settings")
                            reduced_settings = fallback_data['reduced_settings']
                            
                            try:
                                result = pipeline(
                                    prompt=enhanced_prompt,
                                    negative_prompt=enhanced_negative_prompt,
                                    width=reduced_settings.get('width', 512),
                                    height=reduced_settings.get('height', 512),
                                    num_inference_steps=reduced_settings.get('steps', 20),
                                    guidance_scale=reduced_settings.get('guidance_scale', 5.0),
                                    generator=generator,
                                    num_images_per_prompt=1,
                                    output_type="pil"
                                )
                                generated_image = result.images[0]
                                logger.info("Successfully generated image with memory-efficient settings")
                            except Exception as retry_error:
                                logger.error(f"Memory-efficient retry failed: {retry_error}")
                                return self._create_error_response(error_result, start_time, context)
                        else:
                            return self._create_error_response(error_result, start_time, context)
                    
                    elif error_type == ImageGenerationErrorType.GPU_ERROR:
                        if fallback_data.get('device') == 'cpu':
                            logger.info("Retrying on CPU")
                            try:
                                # Move pipeline to CPU
                                pipeline = pipeline.to("cpu")
                                generator = torch.Generator(device="cpu")
                                generator.manual_seed(generation_seed)
                                
                                result = pipeline(
                                    prompt=enhanced_prompt,
                                    negative_prompt=enhanced_negative_prompt,
                                    width=min(width, 512),  # Reduce size for CPU
                                    height=min(height, 512),
                                    num_inference_steps=min(steps, 30),  # Reduce steps for CPU
                                    guidance_scale=guidance_scale,
                                    generator=generator,
                                    num_images_per_prompt=1,
                                    output_type="pil"
                                )
                                generated_image = result.images[0]
                                logger.info("Successfully generated image on CPU")
                            except Exception as cpu_retry_error:
                                logger.error(f"CPU retry failed: {cpu_retry_error}")
                                return self._create_error_response(error_result, start_time, context)
                        else:
                            return self._create_error_response(error_result, start_time, context)
                    
                    elif 'simplified_prompt' in fallback_data:
                        logger.info("Retrying with simplified prompt")
                        try:
                            result = pipeline(
                                prompt=fallback_data['simplified_prompt'],
                                negative_prompt=enhanced_negative_prompt,
                                width=width,
                                height=height,
                                num_inference_steps=steps,
                                guidance_scale=guidance_scale,
                                generator=generator,
                                num_images_per_prompt=1,
                                output_type="pil"
                            )
                            generated_image = result.images[0]
                            enhanced_prompt = fallback_data['simplified_prompt']  # Update for metadata
                            logger.info("Successfully generated image with simplified prompt")
                        except Exception as simple_retry_error:
                            logger.error(f"Simplified prompt retry failed: {simple_retry_error}")
                            return self._create_error_response(error_result, start_time, context)
                    else:
                        return self._create_error_response(error_result, start_time, context)
                else:
                    return self._create_error_response(error_result, start_time, context)
            
            # Clean up memory after generation
            try:
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            except Exception as cleanup_error:
                logger.warning(f"Memory cleanup failed: {cleanup_error}")
            
            # Post-process image
            try:
                processed_image = await self._post_process_image(generated_image, quality, nsfw)
            except Exception as post_process_error:
                logger.warning(f"Post-processing failed: {post_process_error}")
                processed_image = generated_image  # Use original image
            
            # Convert to base64
            try:
                image_data = self._image_to_base64(processed_image)
            except Exception as conversion_error:
                error_result = await self.error_handler.handle_image_generation_error(
                    conversion_error, ImageGenerationErrorType.STORAGE_ERROR, context, agent_id
                )
                return self._create_error_response(error_result, start_time, context)
            
            generation_time = time.time() - start_time
            
            # Generate unique image ID
            image_id = hashlib.md5(
                f"{agent_id}_{enhanced_prompt}_{generation_seed}_{datetime.now().isoformat()}".encode()
            ).hexdigest()
            
            # Prepare comprehensive metadata
            metadata = {
                'image_id': image_id,
                'agent_id': agent_id,
                'prompt': prompt,
                'enhanced_prompt': enhanced_prompt,
                'negative_prompt': enhanced_negative_prompt,
                'settings': {
                    'width': width,
                    'height': height,
                    'steps': steps,
                    'guidance_scale': guidance_scale,
                    'seed': generation_seed,
                    'quality': quality,
                    'style': style,
                    'nsfw': nsfw,
                    'use_character_consistency': use_character_consistency
                },
                'pipeline_used': self.current_pipeline,
                'lora_adapters': [config['name'] for config in (lora_configs or [])],
                'generation_time': generation_time,
                'created_at': datetime.now().isoformat(),
                'character_seed': generation_seed if use_character_consistency else None,
                'tags': [style] if style else []
            }
            
            # Save image with enhanced storage management
            try:
                storage_result = await self.storage_manager.save_image_with_metadata(
                    agent_id, image_id, processed_image, metadata
                )
                
                if storage_result['success']:
                    metadata.update(storage_result['metadata'])
                    logger.info(f"Successfully saved image {image_id} with enhanced storage")
                else:
                    logger.warning(f"Storage manager failed: {storage_result.get('error', 'Unknown error')}")
                    # Fallback to basic storage
                    image_path = await self._save_image_fallback(agent_id, image_id, processed_image)
                    metadata['file_path'] = str(image_path) if image_path else None
                    
            except Exception as save_error:
                error_result = await self.error_handler.handle_image_generation_error(
                    save_error, ImageGenerationErrorType.STORAGE_ERROR, context, agent_id
                )
                logger.warning(f"Image save failed: {error_result['user_message']}")
                # Fallback to basic storage
                try:
                    image_path = await self._save_image_fallback(agent_id, image_id, processed_image)
                    metadata['file_path'] = str(image_path) if image_path else None
                except Exception as fallback_error:
                    logger.error(f"Fallback storage also failed: {fallback_error}")
                    metadata['file_path'] = None
            
            # Store character embedding for consistency (if using character consistency)
            if use_character_consistency:
                try:
                    await self._store_character_embedding(agent_id, enhanced_prompt, generation_seed)
                except Exception as embedding_error:
                    logger.warning(f"Character embedding storage failed: {embedding_error}")
                    # Continue without embedding storage
            
            return {
                'image_id': image_id,
                'image_data': image_data,
                'metadata': metadata,
                'success': True
            }
            
        except Exception as e:
            # Handle any unexpected errors
            error_result = await self.error_handler.handle_image_generation_error(
                e, ImageGenerationErrorType.GENERATION_FAILED, context, agent_id
            )
            
            return self._create_error_response(error_result, start_time, context)
    
    def _create_error_response(self, error_result: Dict[str, Any], start_time: float, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Create standardized error response"""
        # Extract settings from context if available
        settings = {}
        if context and 'settings' in context:
            settings = context['settings']
        
        return {
            'image_id': None,
            'image_data': None,
            'metadata': {
                'error_id': error_result.get('error_id'),
                'error_type': error_result.get('error_type'),
                'generation_time': time.time() - start_time,
                'created_at': datetime.now().isoformat(),
                'settings': settings,
                'file_path': None
            },
            'success': False,
            'error_info': {
                'message': error_result.get('user_message'),
                'suggestions': error_result.get('suggestions', []),
                'retry_recommended': error_result.get('retry_recommended', False),
                'estimated_fix_time': error_result.get('estimated_fix_time'),
                'recovery_attempted': error_result.get('recovery_attempted', False),
                'recovery_successful': error_result.get('recovery_successful', False)
            }
        }
    
    async def _get_nsfw_pipeline(self, style: Optional[str] = None) -> Optional[str]:
        """Get appropriate NSFW pipeline based on style preference - now uses local model selection"""
        
        try:
            # Use the new optimal model selection for NSFW content
            optimal_model_id = await self.select_optimal_model(
                content_type="general",
                style=style or "photorealistic", 
                nsfw=True
            )
            
            if optimal_model_id:
                # Switch to the optimal NSFW model
                success = await self.switch_to_local_model(optimal_model_id)
                if success:
                    return f"local_{optimal_model_id}"
            
            # Fallback to legacy NSFW model loading if no local models available
            style_mapping = {
                'photorealistic': 'realistic_vision_v6',
                'realistic': 'flux_reality_nsfw',
                'versatile': 'nsfw_master_flux'
            }
            
            preferred_model = style_mapping.get(style, 'realistic_vision_v6')
            nsfw_pipeline_id = f"nsfw_{preferred_model}"
            
            if nsfw_pipeline_id not in self.pipelines:
                # Try to load the legacy NSFW model
                model_config = self.nsfw_models.get(preferred_model)
                if model_config and Path(model_config['path']).exists():
                    success = await self.load_pipeline(
                        nsfw_pipeline_id, 
                        model_config['path'],
                        scheduler='euler_ancestral'
                    )
                    if success:
                        return nsfw_pipeline_id
            else:
                return nsfw_pipeline_id
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get NSFW pipeline: {e}")
            return None
    
    async def _enhance_prompt(self, agent_id: str, base_prompt: str, style: Optional[str], nsfw: bool) -> str:
        """Enhance prompt with agent appearance and style information"""
        
        try:
            # Get agent appearance data
            from models.database import agent_dao
            agent = agent_dao.get_agent(agent_id)
            
            if not agent:
                return base_prompt
            
            appearance = agent.get('appearance', {})
            
            # Build appearance description
            appearance_parts = []
            
            # Physical characteristics
            physical = appearance.get('physical', {})
            if physical.get('ethnicity'):
                appearance_parts.append(f"{physical['ethnicity']} woman")
            
            # Face features
            face = appearance.get('face', {})
            if face.get('eye_color'):
                appearance_parts.append(f"{face['eye_color']} eyes")
            if face.get('skin_tone'):
                appearance_parts.append(f"skin tone {face['skin_tone']}")
            
            # Hair
            hair = appearance.get('hair', {})
            if hair.get('color') and hair.get('length') and hair.get('texture'):
                appearance_parts.append(f"{hair['length']} {hair['texture']} {hair['color']} hair")
            
            # Body type
            body = appearance.get('body', {})
            if body.get('body_type'):
                appearance_parts.append(f"{body['body_type']} build")
            
            # Clothing (if not NSFW)
            if not nsfw:
                clothing = appearance.get('clothing', {})
                current_outfit = clothing.get('current_outfit', {})
                if current_outfit.get('top'):
                    appearance_parts.append(f"wearing {current_outfit['top']}")
                elif clothing.get('casual_wear'):
                    appearance_parts.append(f"wearing {clothing['casual_wear']}")
            
            # Combine with base prompt
            if appearance_parts:
                appearance_desc = ", ".join(appearance_parts)
                enhanced_prompt = f"{appearance_desc}, {base_prompt}"
            else:
                enhanced_prompt = base_prompt
            
            # Add style tags
            style_tags = self._get_style_tags(style, nsfw)
            if style_tags:
                enhanced_prompt += f", {style_tags}"
            
            # Add quality tags
            quality_tags = "high quality, detailed, 8k resolution, professional photography"
            enhanced_prompt += f", {quality_tags}"
            
            return enhanced_prompt
            
        except Exception as e:
            logger.error(f"Failed to enhance prompt: {e}")
            return base_prompt
    
    def _get_style_tags(self, style: Optional[str], nsfw: bool) -> str:
        """Get style-specific tags for prompt enhancement"""
        
        style_tags = {
            'photorealistic': 'photorealistic, realistic, lifelike, natural lighting',
            'realistic': 'realistic, detailed, natural, high definition',
            'artistic': 'artistic, painterly, creative, stylized',
            'portrait': 'portrait photography, professional headshot, studio lighting',
            'casual': 'casual photography, candid, natural pose',
            'glamour': 'glamour photography, elegant, sophisticated, dramatic lighting'
        }
        
        base_tags = style_tags.get(style, 'high quality, detailed')
        
        if nsfw:
            base_tags += ', sensual, intimate, artistic nude'
        
        return base_tags
    
    def _build_negative_prompt(self, base_negative: Optional[str], nsfw: bool, quality: str, character_negative: str = "") -> str:
        """Build comprehensive negative prompt"""
        
        # Base negative prompt for quality
        quality_negative = [
            "low quality", "blurry", "distorted", "deformed", "ugly", "bad anatomy",
            "bad proportions", "extra limbs", "missing limbs", "bad hands", "bad fingers",
            "watermark", "signature", "text", "logo", "cropped", "out of frame"
        ]
        
        # Add NSFW-specific negative prompts if not NSFW
        if not nsfw:
            quality_negative.extend([
                "nsfw", "nude", "naked", "explicit", "sexual", "inappropriate"
            ])
        
        # Combine all negative prompts
        all_negative = []
        if base_negative:
            all_negative.append(base_negative)
        if character_negative:
            all_negative.append(character_negative)
        all_negative.extend(quality_negative)
        
        return ", ".join(all_negative)
    
    async def _post_process_image(self, image: Image.Image, quality: str, nsfw: bool) -> Image.Image:
        """Post-process generated image for quality enhancement"""
        
        try:
            # Apply quality-based enhancements
            if quality in ['high', 'ultra']:
                # Enhance sharpness
                enhancer = ImageEnhance.Sharpness(image)
                image = enhancer.enhance(1.1)
                
                # Enhance contrast slightly
                enhancer = ImageEnhance.Contrast(image)
                image = enhancer.enhance(1.05)
            
            # Apply subtle noise reduction for ultra quality
            if quality == 'ultra':
                image = image.filter(ImageFilter.SMOOTH_MORE)
            
            return image
            
        except Exception as e:
            logger.error(f"Post-processing failed: {e}")
            return image
    
    def _image_to_base64(self, image: Image.Image) -> str:
        """Convert PIL Image to base64 string"""
        buffer = io.BytesIO()
        image.save(buffer, format="PNG", quality=95)
        image_data = base64.b64encode(buffer.getvalue()).decode()
        return image_data
    
    async def _save_image_fallback(self, agent_id: str, image_id: str, image: Image.Image) -> Path:
        """Fallback image saving method (legacy compatibility)"""
        
        # Create agent-specific directory
        images_dir = Path("data/generated/images") / agent_id
        images_dir.mkdir(parents=True, exist_ok=True)
        
        # Save image
        image_filename = f"{image_id}.png"
        image_path = images_dir / image_filename
        
        image.save(image_path, format="PNG", quality=95)
        
        return image_path
    
    async def _store_character_embedding(self, agent_id: str, enhanced_prompt: str, seed: int):
        """Store character embedding for future consistency"""
        try:
            # Create a simple embedding from prompt and seed for consistency
            # In a more advanced implementation, this could use actual image embeddings
            prompt_hash = hashlib.md5(enhanced_prompt.encode()).hexdigest()
            seed_hash = hashlib.md5(str(seed).encode()).hexdigest()
            
            # Create a simple embedding vector (in practice, this would be from a vision model)
            embedding_data = np.array([
                float(int(prompt_hash[i:i+2], 16)) / 255.0 
                for i in range(0, min(len(prompt_hash), 32), 2)
            ] + [
                float(int(seed_hash[i:i+2], 16)) / 255.0 
                for i in range(0, min(len(seed_hash), 32), 2)
            ], dtype=np.float32)
            
            # Pad or truncate to standard size
            if len(embedding_data) < 512:
                embedding_data = np.pad(embedding_data, (0, 512 - len(embedding_data)))
            else:
                embedding_data = embedding_data[:512]
            
            # Store using character consistency engine
            await self.character_engine.store_character_embedding(agent_id, embedding_data)
            
        except Exception as e:
            logger.error(f"Failed to store character embedding: {e}")
    
    async def update_character_appearance(self, agent_id: str, appearance_updates: Dict[str, Any]) -> bool:
        """Update character appearance and invalidate consistency cache"""
        try:
            # Update through character consistency engine
            success = await self.character_engine.update_character_profile(agent_id, appearance_updates)
            
            if success:
                logger.info(f"Updated character appearance for agent {agent_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to update character appearance: {e}")
            return False
    
    async def get_character_consistency_info(self, agent_id: str) -> Dict[str, Any]:
        """Get character consistency information for an agent"""
        try:
            consistency_settings = self.character_engine.get_consistency_settings(agent_id)
            character_embedding = await self.character_engine.get_character_embedding(agent_id)
            
            return {
                'agent_id': agent_id,
                'has_character_seed': True,
                'character_seed': consistency_settings['seed'],
                'has_character_embedding': character_embedding is not None,
                'consistency_settings': consistency_settings,
                'embedding_dimensions': len(character_embedding) if character_embedding is not None else 0
            }
            
        except Exception as e:
            logger.error(f"Failed to get character consistency info: {e}")
            return {'agent_id': agent_id, 'has_character_seed': False, 'has_character_embedding': False}
    
    async def generate_variations(self, 
                                agent_id: str, 
                                base_image_id: str, 
                                variation_count: int = 4,
                                variation_strength: float = 0.3) -> List[Dict[str, Any]]:
        """Generate variations of an existing image"""
        
        try:
            # Get base image metadata
            db = get_db_manager()
            conn = db.get_connection()
            
            cursor = conn.execute("""
                SELECT * FROM generated_content 
                WHERE id = ? AND agent_id = ? AND type = 'image'
            """, (base_image_id, agent_id))
            
            base_metadata = cursor.fetchone()
            conn.close()
            
            if not base_metadata:
                raise ValueError("Base image not found")
            
            # Load base image
            base_image_path = Path(base_metadata['file_path'])
            if not base_image_path.exists():
                raise FileNotFoundError("Base image file not found")
            
            base_image = Image.open(base_image_path)
            
            # Get original settings
            original_settings = json.loads(base_metadata['settings'])
            original_metadata = json.loads(base_metadata['metadata'])
            
            variations = []
            
            for i in range(variation_count):
                # Modify seed for variation
                variation_seed = original_settings['seed'] + i + 1
                
                # Generate variation
                result = await self.generate_image(
                    agent_id=agent_id,
                    prompt=original_metadata['enhanced_prompt'],
                    negative_prompt=original_metadata['negative_prompt'],
                    width=original_settings['width'],
                    height=original_settings['height'],
                    steps=original_settings['steps'],
                    guidance_scale=original_settings['guidance_scale'],
                    seed=variation_seed,
                    nsfw=original_settings['nsfw'],
                    quality=original_settings['quality'],
                    style=original_settings['style'],
                    use_character_consistency=True
                )
                
                if result['success']:
                    variations.append(result)
            
            return variations
            
        except Exception as e:
            logger.error(f"Failed to generate variations: {e}")
            return []
    
    def get_available_models(self) -> Dict[str, Any]:
        """Get information about available image generation models"""
        
        available_models = {}
        
        # Check for base models
        models_dir = Path("models/image")
        if models_dir.exists():
            for model_file in models_dir.iterdir():
                if model_file.suffix in ['.safetensors', '.ckpt', '.bin']:
                    model_id = model_file.stem
                    available_models[model_id] = {
                        'name': model_id,
                        'path': str(model_file),
                        'type': 'checkpoint',
                        'size': model_file.stat().st_size,
                        'nsfw_capable': 'nsfw' in model_id.lower()
                    }
        
        # Add NSFW models info
        for model_id, config in self.nsfw_models.items():
            if Path(config['path']).exists():
                available_models[model_id] = {
                    'name': config['name'],
                    'path': config['path'],
                    'type': config['type'],
                    'nsfw_capable': config['nsfw_capable'],
                    'style': config['style']
                }
        
        return available_models
    
    def get_available_loras(self) -> Dict[str, Any]:
        """Get information about available LoRA adapters"""
        
        available_loras = {}
        
        # Check for LoRA files
        lora_dir = Path("models/lora")
        if lora_dir.exists():
            for lora_file in lora_dir.iterdir():
                if lora_file.suffix in ['.safetensors', '.bin', '.pt']:
                    lora_id = lora_file.stem
                    available_loras[lora_id] = {
                        'name': lora_id,
                        'path': str(lora_file),
                        'size': lora_file.stat().st_size,
                        'loaded': lora_id in self.lora_adapters,
                        'active': self.lora_adapters.get(lora_id, {}).get('active', False)
                    }
        
        return available_loras
    
    def _get_gpu_memory_usage(self) -> float:
        """Get GPU memory usage for the selected GPU device"""
        if not TORCH_AVAILABLE or not torch.cuda.is_available():
            return 0.0
        
        # Use the performance optimizer's selected GPU
        gpu_info = self.performance_optimizer.get_selected_gpu_info()
        if gpu_info:
            gpu_id = gpu_info['gpu_id']
            return torch.cuda.memory_allocated(gpu_id) / 1024**3
        else:
            # Fallback to device 0
            return torch.cuda.memory_allocated(0) / 1024**3
    
    def get_generation_stats(self) -> Dict[str, Any]:
        """Get image generation statistics"""
        
        return {
            'loaded_pipelines': len(self.pipelines),
            'current_pipeline': self.current_pipeline,
            'loaded_loras': len(self.lora_adapters),
            'active_loras': len([l for l in self.lora_adapters.values() if l.get('active', False)]),
            'character_seeds': len(self.character_seeds),
            'cuda_available': torch.cuda.is_available() if DIFFUSERS_AVAILABLE and 'torch' in globals() else False,
            'memory_usage': self._get_gpu_memory_usage() if DIFFUSERS_AVAILABLE and 'torch' in globals() and torch.cuda.is_available() else 0
        }
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get comprehensive performance statistics"""
        base_stats = self.get_generation_stats()
        performance_stats = self.performance_optimizer.get_performance_stats()
        
        return {
            **base_stats,
            'performance_optimization': performance_stats
        }
    
    def optimize_for_quality(self, quality: str) -> Dict[str, Any]:
        """Get optimization recommendations for a specific quality level"""
        try:
            quality_preset = QualityPreset(quality.lower())
        except ValueError:
            return {'error': f'Unknown quality preset: {quality}'}
        
        # Get system resources
        resources = self.performance_optimizer.get_system_resources()
        
        # Get quality settings
        settings = self.performance_optimizer.get_quality_settings(quality_preset)
        
        # Check if current system can handle the quality level
        recommendations = []
        
        if quality_preset in [QualityPreset.HIGH, QualityPreset.ULTRA]:
            if not resources.gpu_available:
                recommendations.append("GPU acceleration recommended for high/ultra quality")
            elif resources.gpu_memory_free < 4000:  # Less than 4GB free
                recommendations.append("More GPU memory recommended for optimal performance")
        
        if resources.cpu_memory_free < 8000:  # Less than 8GB free
            recommendations.append("More system RAM recommended for stable generation")
        
        # Check if CPU fallback would be used
        would_use_cpu = self.performance_optimizer.should_use_cpu_fallback()
        
        return {
            'quality': quality,
            'settings': settings,
            'system_resources': {
                'gpu_available': resources.gpu_available,
                'gpu_memory_free_mb': resources.gpu_memory_free,
                'cpu_memory_free_mb': resources.cpu_memory_free,
                'gpu_utilization': resources.gpu_utilization
            },
            'would_use_cpu_fallback': would_use_cpu,
            'recommendations': recommendations,
            'estimated_generation_time': self._estimate_generation_time(quality_preset, resources)
        }
    
    def _estimate_generation_time(self, quality: QualityPreset, resources) -> Dict[str, float]:
        """Estimate generation time based on quality and system resources"""
        # Base times in seconds (rough estimates)
        base_times = {
            QualityPreset.DRAFT: 15,
            QualityPreset.STANDARD: 45,
            QualityPreset.HIGH: 90,
            QualityPreset.ULTRA: 180
        }
        
        base_time = base_times.get(quality, 45)
        
        # Adjust based on system capabilities
        if resources.gpu_available:
            if resources.gpu_memory_total > 12000:  # High-end GPU
                multiplier = 0.7
            elif resources.gpu_memory_total > 8000:  # Mid-range GPU
                multiplier = 1.0
            else:  # Low-end GPU
                multiplier = 1.5
        else:
            multiplier = 3.0  # CPU is much slower
        
        # Adjust for memory pressure
        if resources.gpu_available:
            memory_usage = resources.gpu_memory_used / resources.gpu_memory_total
            if memory_usage > 0.8:
                multiplier *= 1.3
        
        estimated_time = base_time * multiplier
        
        return {
            'estimated_seconds': estimated_time,
            'estimated_minutes': estimated_time / 60,
            'confidence': 'medium'  # Could be improved with actual benchmarking
        }
    
    def cleanup_performance_cache(self, force: bool = False) -> Dict[str, Any]:
        """Clean up performance cache and return cleanup results"""
        initial_stats = self.performance_optimizer.get_performance_stats()
        
        self.performance_optimizer.cleanup_memory(force=force)
        
        final_stats = self.performance_optimizer.get_performance_stats()
        
        return {
            'cleanup_performed': True,
            'forced': force,
            'cache_before': {
                'cached_models': initial_stats['cache_stats']['cached_models'],
                'cache_size_mb': initial_stats['cache_stats']['cache_size_mb']
            },
            'cache_after': {
                'cached_models': final_stats['cache_stats']['cached_models'],
                'cache_size_mb': final_stats['cache_stats']['cache_size_mb']
            },
            'memory_freed_mb': initial_stats['cache_stats']['cache_size_mb'] - final_stats['cache_stats']['cache_size_mb']
        }
    
    # Image Storage Management Methods
    
    async def get_agent_images(self, agent_id: str, limit: int = 50, 
                             offset: int = 0, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """Get list of images for an agent with filtering and pagination"""
        return await self.storage_manager.list_agent_images(agent_id, limit, offset, filters)
    
    async def get_image_metadata(self, image_id: str) -> Optional[Dict[str, Any]]:
        """Get comprehensive metadata for a specific image"""
        return await self.storage_manager.get_image_metadata(image_id)
    
    async def update_image_metadata(self, image_id: str, updates: Dict[str, Any]) -> bool:
        """Update image metadata (e.g., favorite status, tags)"""
        return await self.storage_manager.update_image_metadata(image_id, updates)
    
    async def delete_image(self, image_id: str) -> bool:
        """Delete an image and its metadata"""
        return await self.storage_manager.delete_image(image_id)
    
    async def get_storage_statistics(self, agent_id: str = None) -> Dict[str, Any]:
        """Get storage statistics for an agent or globally"""
        return await self.storage_manager.get_storage_statistics(agent_id)
    
    async def cleanup_old_images(self, agent_id: str = None, days_threshold: int = 30) -> Dict[str, Any]:
        """Clean up old unused images"""
        if agent_id:
            # Agent-specific cleanup
            await self.storage_manager._cleanup_old_images(agent_id)
            return {'message': f'Cleaned up old images for agent {agent_id}'}
        else:
            # Global cleanup
            return await self.storage_manager.cleanup_unused_images(days_threshold)
    
    async def verify_storage_integrity(self, agent_id: str = None) -> Dict[str, Any]:
        """Verify integrity between database and file system"""
        return await self.storage_manager.verify_storage_integrity(agent_id)
    
    async def repair_storage_integrity(self, agent_id: str = None, 
                                     remove_orphaned_files: bool = False,
                                     remove_orphaned_records: bool = True) -> Dict[str, Any]:
        """Repair storage integrity issues"""
        return await self.storage_manager.repair_storage_integrity(
            agent_id, remove_orphaned_files, remove_orphaned_records
        )

# Global image generation service instance
image_generation_service = ImageGenerationService()

def get_image_generation_service() -> ImageGenerationService:
    """Get the global image generation service instance"""
    return image_generation_service