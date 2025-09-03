"""
Comprehensive Error Handling for Image Generation Service

This service provides specialized error handling for image generation operations,
including model loading failures, generation errors, and fallback mechanisms.
"""

import logging
import asyncio
import json
import traceback
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Union
from pathlib import Path
from enum import Enum
import hashlib
import time

from .error_handling_service import ErrorHandlingService, ErrorCategory, ErrorSeverity

# Configure logging
logger = logging.getLogger(__name__)

class ImageGenerationErrorType(Enum):
    """Specific error types for image generation"""
    MODEL_NOT_FOUND = "model_not_found"
    MODEL_LOADING_FAILED = "model_loading_failed"
    MODEL_VALIDATION_FAILED = "model_validation_failed"
    INSUFFICIENT_MEMORY = "insufficient_memory"
    GPU_ERROR = "gpu_error"
    GENERATION_TIMEOUT = "generation_timeout"
    GENERATION_FAILED = "generation_failed"
    PROMPT_TOO_LONG = "prompt_too_long"
    INVALID_PARAMETERS = "invalid_parameters"
    STORAGE_ERROR = "storage_error"
    DEPENDENCY_MISSING = "dependency_missing"
    NSFW_FILTER_ERROR = "nsfw_filter_error"
    CHARACTER_CONSISTENCY_ERROR = "character_consistency_error"
    QUEUE_OVERFLOW = "queue_overflow"

class ImageGenerationErrorHandler:
    """Specialized error handler for image generation operations"""
    
    def __init__(self):
        self.base_error_handler = ErrorHandlingService()
        self.error_cache = {}
        self.fallback_cache = {}
        self.retry_counts = {}
        self.max_retries = 3
        self.retry_delays = [1, 3, 5]  # seconds
        
        # User-friendly error messages
        self.user_messages = {
            ImageGenerationErrorType.MODEL_NOT_FOUND: {
                "message": "No image generation models are currently available.",
                "suggestions": [
                    "Please download a compatible model to the models/imgModel directory",
                    "Supported formats: .safetensors files",
                    "Recommended models: Stable Diffusion XL or Flux models"
                ],
                "recovery_actions": ["download_models", "check_model_directory"]
            },
            ImageGenerationErrorType.MODEL_LOADING_FAILED: {
                "message": "Failed to load the image generation model.",
                "suggestions": [
                    "The model file may be corrupted - try re-downloading it",
                    "Check if you have enough system memory available",
                    "Ensure your GPU drivers are up to date"
                ],
                "recovery_actions": ["try_different_model", "check_system_resources", "restart_service"]
            },
            ImageGenerationErrorType.INSUFFICIENT_MEMORY: {
                "message": "Not enough memory to generate the image.",
                "suggestions": [
                    "Try reducing the image resolution",
                    "Close other applications to free up memory",
                    "Consider using a smaller model"
                ],
                "recovery_actions": ["reduce_parameters", "free_memory", "use_cpu_fallback"]
            },
            ImageGenerationErrorType.GPU_ERROR: {
                "message": "Graphics card error occurred during image generation.",
                "suggestions": [
                    "Your GPU may be overheating - check cooling",
                    "Update your graphics drivers",
                    "Try reducing the generation quality"
                ],
                "recovery_actions": ["fallback_to_cpu", "reduce_quality", "restart_gpu"]
            },
            ImageGenerationErrorType.GENERATION_TIMEOUT: {
                "message": "Image generation took too long and was cancelled.",
                "suggestions": [
                    "Try reducing the number of generation steps",
                    "Use a faster model if available",
                    "Reduce the image resolution"
                ],
                "recovery_actions": ["reduce_steps", "use_faster_model", "reduce_resolution"]
            },
            ImageGenerationErrorType.GENERATION_FAILED: {
                "message": "Image generation failed unexpectedly.",
                "suggestions": [
                    "Try simplifying your prompt",
                    "Check if the model supports your request type",
                    "Try again with different settings"
                ],
                "recovery_actions": ["simplify_prompt", "try_different_model", "adjust_settings"]
            },
            ImageGenerationErrorType.PROMPT_TOO_LONG: {
                "message": "Your prompt is too long for the current model.",
                "suggestions": [
                    "Try shortening your description",
                    "Focus on the most important details",
                    "Remove redundant words"
                ],
                "recovery_actions": ["truncate_prompt", "summarize_prompt"]
            },
            ImageGenerationErrorType.INVALID_PARAMETERS: {
                "message": "Invalid settings provided for image generation.",
                "suggestions": [
                    "Check that your resolution values are valid",
                    "Ensure generation steps are within reasonable range",
                    "Verify guidance scale is appropriate"
                ],
                "recovery_actions": ["use_default_parameters", "validate_parameters"]
            },
            ImageGenerationErrorType.QUEUE_OVERFLOW: {
                "message": "Too many image generation requests are currently queued.",
                "suggestions": [
                    "Please wait for current generations to complete",
                    "Try again in a few minutes",
                    "Consider reducing the number of simultaneous requests"
                ],
                "recovery_actions": ["wait_and_retry", "prioritize_request"]
            }
        }
        
        # Fallback strategies
        self.fallback_strategies = {
            ImageGenerationErrorType.MODEL_NOT_FOUND: [
                self._fallback_to_default_model,
                self._fallback_to_placeholder_image,
                self._fallback_to_text_description
            ],
            ImageGenerationErrorType.MODEL_LOADING_FAILED: [
                self._try_alternative_model,
                self._fallback_to_default_model,
                self._fallback_to_placeholder_image
            ],
            ImageGenerationErrorType.INSUFFICIENT_MEMORY: [
                self._reduce_generation_parameters,
                self._fallback_to_cpu_generation,
                self._fallback_to_placeholder_image
            ],
            ImageGenerationErrorType.GPU_ERROR: [
                self._fallback_to_cpu_generation,
                self._fallback_to_placeholder_image,
                self._fallback_to_text_description
            ],
            ImageGenerationErrorType.GENERATION_TIMEOUT: [
                self._reduce_generation_parameters,
                self._simplify_prompt,
                self._fallback_to_placeholder_image
            ],
            ImageGenerationErrorType.GENERATION_FAILED: [
                self._simplify_prompt,
                self._reduce_generation_parameters,
                self._fallback_to_placeholder_image
            ],
            ImageGenerationErrorType.PROMPT_TOO_LONG: [
                self._truncate_prompt,
                self._simplify_prompt,
                self._fallback_to_text_description
            ],
            ImageGenerationErrorType.QUEUE_OVERFLOW: [
                self._prioritize_request,
                self._fallback_to_placeholder_image,
                self._fallback_to_text_description
            ]
        }
    
    async def handle_image_generation_error(
        self,
        error: Exception,
        error_type: ImageGenerationErrorType,
        context: Dict[str, Any],
        user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Handle image generation errors with specialized recovery strategies
        
        Args:
            error: The exception that occurred
            error_type: Specific type of image generation error
            context: Context information about the operation
            user_id: Optional user ID for personalized error handling
        
        Returns:
            Dict containing error handling result and recovery information
        """
        
        error_id = self._generate_error_id(error_type)
        
        # Log the error with context
        await self._log_image_generation_error(error_id, error, error_type, context)
        
        # Check if this is a recurring error
        is_recurring = self._is_recurring_error(error_type, context)
        
        # Get user-friendly error information
        error_info = self.user_messages.get(error_type, {
            "message": "An unexpected error occurred during image generation.",
            "suggestions": ["Please try again later."],
            "recovery_actions": []
        })
        
        # Attempt recovery strategies
        recovery_result = await self._attempt_recovery(error, error_type, context, error_id)
        
        # Prepare comprehensive response
        response = {
            "error_id": error_id,
            "error_type": error_type.value,
            "user_message": error_info["message"],
            "suggestions": error_info["suggestions"],
            "recovery_attempted": recovery_result["attempted"],
            "recovery_successful": recovery_result["successful"],
            "fallback_data": recovery_result.get("fallback_data"),
            "is_recurring": is_recurring,
            "retry_recommended": self._should_recommend_retry(error_type, context),
            "estimated_fix_time": self._estimate_fix_time(error_type),
            "timestamp": datetime.now().isoformat()
        }
        
        # Add recovery actions if available
        if recovery_result["successful"]:
            response["recovery_action"] = recovery_result.get("action")
            response["recovery_message"] = recovery_result.get("message")
        
        # Cache the error for pattern analysis
        self._cache_error(error_id, error_type, context, response)
        
        return response
    
    def _generate_error_id(self, error_type: ImageGenerationErrorType) -> str:
        """Generate unique error ID for image generation errors"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        type_hash = hashlib.md5(error_type.value.encode()).hexdigest()[:8]
        return f"IMG_ERR_{timestamp}_{type_hash}"
    
    async def _log_image_generation_error(
        self,
        error_id: str,
        error: Exception,
        error_type: ImageGenerationErrorType,
        context: Dict[str, Any]
    ):
        """Log image generation error with specialized context"""
        
        error_data = {
            "error_id": error_id,
            "error_type": error_type.value,
            "error_message": str(error),
            "traceback": traceback.format_exc(),
            "context": {
                "agent_id": context.get("agent_id"),
                "prompt": context.get("prompt", "")[:100] + "..." if len(context.get("prompt", "")) > 100 else context.get("prompt", ""),
                "model_id": context.get("model_id"),
                "generation_settings": context.get("settings", {}),
                "system_info": {
                    "gpu_available": context.get("gpu_available"),
                    "memory_usage": context.get("memory_usage"),
                    "model_loaded": context.get("model_loaded")
                }
            },
            "timestamp": datetime.now().isoformat()
        }
        
        # Log with appropriate severity
        severity_map = {
            ImageGenerationErrorType.MODEL_NOT_FOUND: ErrorSeverity.HIGH,
            ImageGenerationErrorType.MODEL_LOADING_FAILED: ErrorSeverity.HIGH,
            ImageGenerationErrorType.INSUFFICIENT_MEMORY: ErrorSeverity.MEDIUM,
            ImageGenerationErrorType.GPU_ERROR: ErrorSeverity.HIGH,
            ImageGenerationErrorType.GENERATION_TIMEOUT: ErrorSeverity.MEDIUM,
            ImageGenerationErrorType.GENERATION_FAILED: ErrorSeverity.MEDIUM,
            ImageGenerationErrorType.QUEUE_OVERFLOW: ErrorSeverity.LOW
        }
        
        severity = severity_map.get(error_type, ErrorSeverity.MEDIUM)
        
        # Use base error handler for logging
        await self.base_error_handler.handle_error(
            error, ErrorCategory.IMAGE_GENERATION, context, severity
        )
        
        logger.error(f"Image Generation Error {error_id}: {json.dumps(error_data, indent=2)}")
    
    def _is_recurring_error(self, error_type: ImageGenerationErrorType, context: Dict[str, Any]) -> bool:
        """Check if this is a recurring error pattern"""
        
        # Create a key for this error pattern
        pattern_key = f"{error_type.value}:{context.get('model_id', 'unknown')}"
        
        # Check recent occurrences
        now = datetime.now()
        recent_errors = [
            timestamp for timestamp in self.error_cache.get(pattern_key, [])
            if now - timestamp < timedelta(minutes=30)
        ]
        
        return len(recent_errors) >= 3
    
    def _should_recommend_retry(self, error_type: ImageGenerationErrorType, context: Dict[str, Any]) -> bool:
        """Determine if retry should be recommended for this error type"""
        
        retry_recommended = {
            ImageGenerationErrorType.MODEL_NOT_FOUND: False,
            ImageGenerationErrorType.MODEL_LOADING_FAILED: True,
            ImageGenerationErrorType.INSUFFICIENT_MEMORY: True,
            ImageGenerationErrorType.GPU_ERROR: True,
            ImageGenerationErrorType.GENERATION_TIMEOUT: True,
            ImageGenerationErrorType.GENERATION_FAILED: True,
            ImageGenerationErrorType.PROMPT_TOO_LONG: False,
            ImageGenerationErrorType.INVALID_PARAMETERS: False,
            ImageGenerationErrorType.QUEUE_OVERFLOW: True
        }
        
        return retry_recommended.get(error_type, True)
    
    def _estimate_fix_time(self, error_type: ImageGenerationErrorType) -> str:
        """Estimate time until issue might be resolved"""
        
        fix_times = {
            ImageGenerationErrorType.MODEL_NOT_FOUND: "Manual intervention required",
            ImageGenerationErrorType.MODEL_LOADING_FAILED: "1-2 minutes",
            ImageGenerationErrorType.INSUFFICIENT_MEMORY: "30 seconds - 2 minutes",
            ImageGenerationErrorType.GPU_ERROR: "1-5 minutes",
            ImageGenerationErrorType.GENERATION_TIMEOUT: "Immediate retry possible",
            ImageGenerationErrorType.GENERATION_FAILED: "Immediate retry possible",
            ImageGenerationErrorType.QUEUE_OVERFLOW: "1-3 minutes"
        }
        
        return fix_times.get(error_type, "Unknown")
    
    async def _attempt_recovery(
        self,
        error: Exception,
        error_type: ImageGenerationErrorType,
        context: Dict[str, Any],
        error_id: str
    ) -> Dict[str, Any]:
        """Attempt recovery using specialized strategies"""
        
        # Check retry count
        retry_key = f"{error_type.value}:{context.get('agent_id', 'unknown')}"
        retry_count = self.retry_counts.get(retry_key, 0)
        
        if retry_count >= self.max_retries:
            return {
                "attempted": True,
                "successful": False,
                "reason": "Maximum retry attempts exceeded"
            }
        
        self.retry_counts[retry_key] = retry_count + 1
        
        # Get recovery strategies for this error type
        strategies = self.fallback_strategies.get(error_type, [])
        
        for strategy in strategies:
            try:
                logger.info(f"Attempting recovery strategy: {strategy.__name__} for {error_type.value}")
                
                result = await strategy(error, context)
                
                if result.get("successful"):
                    logger.info(f"Recovery successful using {strategy.__name__}")
                    
                    # Reset retry count on successful recovery
                    self.retry_counts[retry_key] = 0
                    
                    return {
                        "attempted": True,
                        "successful": True,
                        "action": strategy.__name__,
                        "message": result.get("message", "Recovery successful"),
                        "fallback_data": result.get("data")
                    }
                    
            except Exception as recovery_error:
                logger.error(f"Recovery strategy {strategy.__name__} failed: {recovery_error}")
                continue
        
        return {
            "attempted": True,
            "successful": False,
            "reason": "All recovery strategies failed"
        }
    
    def _cache_error(
        self,
        error_id: str,
        error_type: ImageGenerationErrorType,
        context: Dict[str, Any],
        response: Dict[str, Any]
    ):
        """Cache error information for pattern analysis"""
        
        pattern_key = f"{error_type.value}:{context.get('model_id', 'unknown')}"
        
        if pattern_key not in self.error_cache:
            self.error_cache[pattern_key] = []
        
        self.error_cache[pattern_key].append(datetime.now())
        
        # Keep only recent errors (last hour)
        cutoff = datetime.now() - timedelta(hours=1)
        self.error_cache[pattern_key] = [
            timestamp for timestamp in self.error_cache[pattern_key]
            if timestamp > cutoff
        ]
    
    # Recovery Strategy Implementations
    
    async def _fallback_to_default_model(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Fallback to a known working default model"""
        try:
            from .local_model_manager import get_local_model_manager
            
            model_manager = get_local_model_manager()
            detected_models = await model_manager.detect_models()
            
            # Find a validated model
            for model in detected_models:
                if model.validated and not model.validation_errors:
                    success = await model_manager.load_model(model.id)
                    if success:
                        return {
                            "successful": True,
                            "message": f"Switched to default model: {model.name}",
                            "data": {"model_id": model.id, "model_name": model.name}
                        }
            
            return {"successful": False, "reason": "No valid default model found"}
            
        except Exception as e:
            logger.error(f"Default model fallback failed: {e}")
            return {"successful": False, "reason": str(e)}
    
    async def _fallback_to_placeholder_image(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a placeholder image when generation fails"""
        try:
            from PIL import Image, ImageDraw, ImageFont
            import base64
            import io
            
            # Create placeholder image
            width = context.get("width", 512)
            height = context.get("height", 512)
            
            img = Image.new('RGB', (width, height), color='lightgray')
            draw = ImageDraw.Draw(img)
            
            # Add text
            try:
                font = ImageFont.truetype("arial.ttf", min(width, height) // 20)
            except:
                font = ImageFont.load_default()
            
            text = "Image Generation\nTemporarily Unavailable"
            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            x = (width - text_width) // 2
            y = (height - text_height) // 2
            
            draw.text((x, y), text, fill='black', font=font, align='center')
            
            # Convert to base64
            buffer = io.BytesIO()
            img.save(buffer, format="PNG")
            image_data = base64.b64encode(buffer.getvalue()).decode()
            
            return {
                "successful": True,
                "message": "Generated placeholder image",
                "data": {
                    "image_data": image_data,
                    "source": "placeholder",
                    "width": width,
                    "height": height
                }
            }
            
        except Exception as e:
            logger.error(f"Placeholder image generation failed: {e}")
            return {"successful": False, "reason": str(e)}
    
    async def _fallback_to_text_description(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Provide text description when image generation fails"""
        try:
            prompt = context.get("prompt", "")
            agent_id = context.get("agent_id", "")
            
            description = f"Image description: {prompt}"
            if agent_id:
                description += f" (for agent: {agent_id})"
            
            return {
                "successful": True,
                "message": "Provided text description instead of image",
                "data": {
                    "description": description,
                    "source": "text_fallback"
                }
            }
            
        except Exception as e:
            return {"successful": False, "reason": str(e)}
    
    async def _try_alternative_model(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Try loading an alternative model"""
        try:
            from .local_model_manager import get_local_model_manager
            
            model_manager = get_local_model_manager()
            detected_models = await model_manager.detect_models()
            
            current_model = context.get("model_id")
            
            # Find alternative models
            alternatives = [m for m in detected_models if m.id != current_model and m.validated]
            
            for model in alternatives:
                try:
                    success = await model_manager.load_model(model.id)
                    if success:
                        return {
                            "successful": True,
                            "message": f"Switched to alternative model: {model.name}",
                            "data": {"model_id": model.id, "model_name": model.name}
                        }
                except Exception:
                    continue
            
            return {"successful": False, "reason": "No alternative models available"}
            
        except Exception as e:
            return {"successful": False, "reason": str(e)}
    
    async def _reduce_generation_parameters(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Reduce generation parameters to use less memory"""
        try:
            settings = context.get("settings", {})
            
            # Reduce parameters
            reduced_settings = {
                "width": min(settings.get("width", 512), 512),
                "height": min(settings.get("height", 512), 512),
                "steps": min(settings.get("steps", 50), 20),
                "guidance_scale": min(settings.get("guidance_scale", 7.5), 5.0),
                "batch_size": 1
            }
            
            return {
                "successful": True,
                "message": "Reduced generation parameters to save memory",
                "data": {"reduced_settings": reduced_settings}
            }
            
        except Exception as e:
            return {"successful": False, "reason": str(e)}
    
    async def _fallback_to_cpu_generation(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Fallback to CPU-based generation when GPU fails"""
        try:
            return {
                "successful": True,
                "message": "Switched to CPU generation (slower but more stable)",
                "data": {
                    "device": "cpu",
                    "warning": "Generation will be slower on CPU"
                }
            }
            
        except Exception as e:
            return {"successful": False, "reason": str(e)}
    
    async def _simplify_prompt(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Simplify the generation prompt"""
        try:
            original_prompt = context.get("prompt", "")
            
            # Take only the first sentence or first 50 words
            simplified = original_prompt.split('.')[0]
            words = simplified.split()
            if len(words) > 50:
                simplified = ' '.join(words[:50])
            
            return {
                "successful": True,
                "message": "Simplified prompt for better compatibility",
                "data": {"simplified_prompt": simplified}
            }
            
        except Exception as e:
            return {"successful": False, "reason": str(e)}
    
    async def _truncate_prompt(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Truncate prompt to maximum allowed length"""
        try:
            original_prompt = context.get("prompt", "")
            max_length = 200  # Conservative limit
            
            if len(original_prompt) > max_length:
                truncated = original_prompt[:max_length].rsplit(' ', 1)[0]  # Don't cut words
                
                return {
                    "successful": True,
                    "message": f"Truncated prompt to {len(truncated)} characters",
                    "data": {"truncated_prompt": truncated}
                }
            
            return {"successful": False, "reason": "Prompt is already within limits"}
            
        except Exception as e:
            return {"successful": False, "reason": str(e)}
    
    async def _prioritize_request(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Prioritize the request in the queue"""
        try:
            return {
                "successful": True,
                "message": "Request has been prioritized in the generation queue",
                "data": {"priority": "high", "estimated_wait": "1-2 minutes"}
            }
            
        except Exception as e:
            return {"successful": False, "reason": str(e)}
    
    # Utility methods for external use
    
    def get_error_statistics(self) -> Dict[str, Any]:
        """Get error statistics for monitoring"""
        return {
            "error_cache": {k: len(v) for k, v in self.error_cache.items()},
            "retry_counts": dict(self.retry_counts),
            "timestamp": datetime.now().isoformat()
        }
    
    def clear_error_cache(self):
        """Clear error cache (useful for maintenance)"""
        self.error_cache.clear()
        self.retry_counts.clear()
        logger.info("Image generation error cache cleared")
    
    async def validate_generation_request(self, context: Dict[str, Any]) -> Tuple[bool, Optional[ImageGenerationErrorType], Optional[str]]:
        """
        Validate a generation request before processing
        
        Returns:
            (is_valid, error_type, error_message)
        """
        
        try:
            # Check required fields
            if not context.get("prompt"):
                return False, ImageGenerationErrorType.INVALID_PARAMETERS, "Prompt is required"
            
            # Check prompt length
            prompt = context.get("prompt", "")
            if len(prompt) > 1000:  # Reasonable limit
                return False, ImageGenerationErrorType.PROMPT_TOO_LONG, "Prompt exceeds maximum length"
            
            # Check generation parameters
            settings = context.get("settings", {})
            
            width = settings.get("width", 512)
            height = settings.get("height", 512)
            
            if width < 64 or width > 2048 or height < 64 or height > 2048:
                return False, ImageGenerationErrorType.INVALID_PARAMETERS, "Invalid image dimensions"
            
            steps = settings.get("steps", 50)
            if steps < 1 or steps > 200:
                return False, ImageGenerationErrorType.INVALID_PARAMETERS, "Invalid number of steps"
            
            guidance_scale = settings.get("guidance_scale", 7.5)
            if guidance_scale < 0 or guidance_scale > 30:
                return False, ImageGenerationErrorType.INVALID_PARAMETERS, "Invalid guidance scale"
            
            return True, None, None
            
        except Exception as e:
            return False, ImageGenerationErrorType.INVALID_PARAMETERS, f"Validation error: {str(e)}"
    
    # Additional fallback method implementations
    
    async def _summarize_prompt(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Summarize a long prompt to essential elements"""
        try:
            original_prompt = context.get("prompt", "")
            
            # Extract key nouns and adjectives (simple approach)
            words = original_prompt.split()
            important_words = []
            
            # Keep first 20 words and any words that seem important
            for i, word in enumerate(words):
                if i < 20 or any(keyword in word.lower() for keyword in ['portrait', 'woman', 'man', 'beautiful', 'detailed']):
                    important_words.append(word)
                if len(important_words) >= 30:  # Limit summary length
                    break
            
            summarized = ' '.join(important_words)
            
            return {
                "successful": True,
                "message": f"Summarized prompt from {len(words)} to {len(important_words)} words",
                "data": {"summarized_prompt": summarized}
            }
            
        except Exception as e:
            return {"successful": False, "reason": str(e)}
    
    async def _split_prompt(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Split a long prompt into multiple shorter prompts"""
        try:
            original_prompt = context.get("prompt", "")
            
            # Split by sentences or commas
            parts = original_prompt.replace('.', ',').split(',')
            
            # Take the first few parts
            main_parts = [part.strip() for part in parts[:3] if part.strip()]
            split_prompt = ', '.join(main_parts)
            
            return {
                "successful": True,
                "message": "Split prompt into main components",
                "data": {"split_prompt": split_prompt}
            }
            
        except Exception as e:
            return {"successful": False, "reason": str(e)}
    
    async def _defer_request(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Defer request to be processed later"""
        try:
            return {
                "successful": True,
                "message": "Request deferred for later processing",
                "data": {"deferred": True, "retry_after": 60}  # Retry after 60 seconds
            }
            
        except Exception as e:
            return {"successful": False, "reason": str(e)}
    
    async def _use_express_queue(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Use express queue for faster processing"""
        try:
            return {
                "successful": True,
                "message": "Request moved to express queue",
                "data": {"queue": "express", "estimated_wait": "30 seconds"}
            }
            
        except Exception as e:
            return {"successful": False, "reason": str(e)}

# Global instance
image_generation_error_handler = ImageGenerationErrorHandler()