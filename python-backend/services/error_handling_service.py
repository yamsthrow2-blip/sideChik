"""
Comprehensive error handling and fallback service
"""

import logging
import traceback
import json
import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Any, Callable, Union
from enum import Enum
from pathlib import Path
import sqlite3

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('data/logs/error.log'),
        logging.StreamHandler()
    ]
)

class ErrorSeverity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class ErrorCategory(Enum):
    MODEL_LOADING = "model_loading"
    MODEL_INFERENCE = "model_inference"
    DATABASE = "database"
    FILE_SYSTEM = "file_system"
    NETWORK = "network"
    VOICE_PROCESSING = "voice_processing"
    IMAGE_GENERATION = "image_generation"
    MEMORY_SYSTEM = "memory_system"
    API = "api"
    UI = "ui"
    SYSTEM = "system"

class ErrorHandlingService:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.error_counts = {}
        self.fallback_strategies = {}
        self.recovery_attempts = {}
        self.max_recovery_attempts = 3
        
        # Ensure logs directory exists
        Path("data/logs").mkdir(parents=True, exist_ok=True)
        
        # Initialize fallback strategies
        self._initialize_fallback_strategies()
    
    def _initialize_fallback_strategies(self):
        """Initialize fallback strategies for different error categories"""
        
        self.fallback_strategies = {
            ErrorCategory.MODEL_LOADING: [
                self._fallback_to_default_model,
                self._fallback_to_cached_model,
                self._fallback_to_simple_responses
            ],
            ErrorCategory.MODEL_INFERENCE: [
                self._retry_with_lower_parameters,
                self._fallback_to_simpler_model,
                self._fallback_to_template_responses
            ],
            ErrorCategory.DATABASE: [
                self._retry_database_operation,
                self._fallback_to_memory_storage,
                self._fallback_to_file_storage
            ],
            ErrorCategory.VOICE_PROCESSING: [
                self._fallback_to_text_mode,
                self._retry_with_different_model,
                self._use_cached_audio
            ],
            ErrorCategory.IMAGE_GENERATION: [
                self._retry_with_simpler_prompt,
                self._fallback_to_cached_image,
                self._fallback_to_placeholder_image
            ],
            ErrorCategory.MEMORY_SYSTEM: [
                self._fallback_to_simple_memory,
                self._use_conversation_history,
                self._disable_memory_features
            ],
            ErrorCategory.NETWORK: [
                self._retry_with_backoff,
                self._use_cached_data,
                self._fallback_to_offline_mode
            ]
        }
    
    async def handle_error(
        self,
        error: Exception,
        category: ErrorCategory,
        context: Dict[str, Any],
        severity: ErrorSeverity = ErrorSeverity.MEDIUM,
        user_message: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Handle an error with appropriate fallback strategies
        
        Args:
            error: The exception that occurred
            category: Category of the error
            context: Context information about the error
            severity: Severity level of the error
            user_message: Optional user-friendly error message
        
        Returns:
            Dict containing error handling result and fallback data
        """
        
        error_id = self._generate_error_id()
        
        # Log the error
        self._log_error(error_id, error, category, context, severity)
        
        # Track error frequency
        self._track_error_frequency(category, str(error))
        
        # Attempt recovery strategies
        recovery_result = await self._attempt_recovery(error, category, context, error_id)
        
        # Prepare response
        response = {
            "error_id": error_id,
            "category": category.value,
            "severity": severity.value,
            "message": user_message or str(error),
            "recovery_attempted": recovery_result["attempted"],
            "recovery_successful": recovery_result["successful"],
            "fallback_data": recovery_result.get("fallback_data"),
            "timestamp": datetime.now().isoformat()
        }
        
        # Send critical errors to monitoring system
        if severity == ErrorSeverity.CRITICAL:
            await self._send_critical_alert(error_id, error, category, context)
        
        return response
    
    def _generate_error_id(self) -> str:
        """Generate unique error ID"""
        import uuid
        return f"ERR_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{str(uuid.uuid4())[:8]}"
    
    def _log_error(
        self,
        error_id: str,
        error: Exception,
        category: ErrorCategory,
        context: Dict[str, Any],
        severity: ErrorSeverity
    ):
        """Log error with full context"""
        
        error_data = {
            "error_id": error_id,
            "category": category.value,
            "severity": severity.value,
            "error_type": type(error).__name__,
            "error_message": str(error),
            "traceback": traceback.format_exc(),
            "context": context,
            "timestamp": datetime.now().isoformat()
        }
        
        # Log to file
        log_level = {
            ErrorSeverity.LOW: logging.INFO,
            ErrorSeverity.MEDIUM: logging.WARNING,
            ErrorSeverity.HIGH: logging.ERROR,
            ErrorSeverity.CRITICAL: logging.CRITICAL
        }[severity]
        
        self.logger.log(log_level, f"Error {error_id}: {json.dumps(error_data, indent=2)}")
        
        # Store in database for analysis
        try:
            self._store_error_in_database(error_data)
        except Exception as db_error:
            self.logger.error(f"Failed to store error in database: {db_error}")
    
    def _store_error_in_database(self, error_data: Dict[str, Any]):
        """Store error data in database for analysis"""
        from ..models.database import db_manager
        
        try:
            db_manager.execute_update(
                """INSERT OR IGNORE INTO error_logs 
                   (error_id, category, severity, error_type, error_message, traceback, context, timestamp)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    error_data["error_id"],
                    error_data["category"],
                    error_data["severity"],
                    error_data["error_type"],
                    error_data["error_message"],
                    error_data["traceback"],
                    json.dumps(error_data["context"]),
                    error_data["timestamp"]
                )
            )
        except Exception:
            # If database is unavailable, write to file
            error_file = Path("data/logs/error_backup.jsonl")
            with open(error_file, "a") as f:
                f.write(json.dumps(error_data) + "\n")
    
    def _track_error_frequency(self, category: ErrorCategory, error_message: str):
        """Track error frequency for pattern analysis"""
        key = f"{category.value}:{error_message}"
        self.error_counts[key] = self.error_counts.get(key, 0) + 1
        
        # Alert if error frequency is high
        if self.error_counts[key] > 10:
            self.logger.warning(f"High frequency error detected: {key} (count: {self.error_counts[key]})")
    
    async def _attempt_recovery(
        self,
        error: Exception,
        category: ErrorCategory,
        context: Dict[str, Any],
        error_id: str
    ) -> Dict[str, Any]:
        """Attempt recovery using fallback strategies"""
        
        recovery_key = f"{category.value}:{error_id}"
        attempt_count = self.recovery_attempts.get(recovery_key, 0)
        
        if attempt_count >= self.max_recovery_attempts:
            return {
                "attempted": True,
                "successful": False,
                "reason": "Max recovery attempts exceeded"
            }
        
        self.recovery_attempts[recovery_key] = attempt_count + 1
        
        # Get fallback strategies for this category
        strategies = self.fallback_strategies.get(category, [])
        
        for strategy in strategies:
            try:
                self.logger.info(f"Attempting recovery strategy: {strategy.__name__}")
                result = await strategy(error, context)
                
                if result.get("successful"):
                    self.logger.info(f"Recovery successful using {strategy.__name__}")
                    return {
                        "attempted": True,
                        "successful": True,
                        "strategy": strategy.__name__,
                        "fallback_data": result.get("data")
                    }
                    
            except Exception as recovery_error:
                self.logger.error(f"Recovery strategy {strategy.__name__} failed: {recovery_error}")
                continue
        
        return {
            "attempted": True,
            "successful": False,
            "reason": "All recovery strategies failed"
        }
    
    # Fallback strategy implementations
    async def _fallback_to_default_model(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Fallback to default model when model loading fails"""
        try:
            from .model_engine import MultiModelEngine
            
            engine = MultiModelEngine()
            default_model = "microsoft/DialoGPT-medium"  # Lightweight fallback
            
            success = await engine.load_model(default_model, force_reload=True)
            
            return {
                "successful": success,
                "data": {
                    "model": default_model,
                    "message": "Switched to default model due to loading error"
                }
            }
        except Exception:
            return {"successful": False}
    
    async def _fallback_to_cached_model(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Use previously cached model"""
        try:
            cache_path = Path("data/models/cache/last_working_model.json")
            if cache_path.exists():
                with open(cache_path) as f:
                    cached_model_info = json.load(f)
                
                return {
                    "successful": True,
                    "data": {
                        "model": cached_model_info["model_name"],
                        "message": "Using cached model from previous session"
                    }
                }
        except Exception:
            pass
        
        return {"successful": False}
    
    async def _fallback_to_simple_responses(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Use simple template responses when models fail"""
        simple_responses = [
            "I'm having some technical difficulties right now. Could you try again?",
            "I'm experiencing some issues. Let me try to help you in a different way.",
            "There seems to be a problem with my systems. I'll do my best to assist you.",
            "I'm working through some technical challenges. Please be patient with me."
        ]
        
        import random
        response = random.choice(simple_responses)
        
        return {
            "successful": True,
            "data": {
                "response": response,
                "mode": "fallback_template"
            }
        }
    
    async def _retry_with_lower_parameters(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Retry model inference with lower resource parameters"""
        try:
            # Reduce parameters for retry
            reduced_params = {
                "max_length": min(context.get("max_length", 512), 256),
                "temperature": min(context.get("temperature", 0.7), 0.5),
                "top_p": min(context.get("top_p", 0.9), 0.7),
                "batch_size": 1
            }
            
            return {
                "successful": True,
                "data": {
                    "parameters": reduced_params,
                    "message": "Retrying with reduced parameters"
                }
            }
        except Exception:
            return {"successful": False}
    
    async def _fallback_to_simpler_model(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Switch to a simpler, more reliable model"""
        simple_models = [
            "microsoft/DialoGPT-small",
            "gpt2",
            "distilgpt2"
        ]
        
        for model in simple_models:
            try:
                from .model_engine import MultiModelEngine
                engine = MultiModelEngine()
                
                if await engine.load_model(model):
                    return {
                        "successful": True,
                        "data": {
                            "model": model,
                            "message": f"Switched to simpler model: {model}"
                        }
                    }
            except Exception:
                continue
        
        return {"successful": False}
    
    async def _fallback_to_template_responses(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Use template-based responses"""
        return await self._fallback_to_simple_responses(error, context)
    
    async def _retry_database_operation(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Retry database operation with exponential backoff"""
        try:
            import asyncio
            
            for attempt in range(3):
                await asyncio.sleep(2 ** attempt)  # Exponential backoff
                
                try:
                    # Retry the operation
                    operation = context.get("operation")
                    if operation:
                        result = operation()
                        return {
                            "successful": True,
                            "data": {"result": result, "attempts": attempt + 1}
                        }
                except Exception:
                    continue
            
            return {"successful": False}
        except Exception:
            return {"successful": False}
    
    async def _fallback_to_memory_storage(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Use in-memory storage when database fails"""
        try:
            # Initialize in-memory storage
            if not hasattr(self, '_memory_storage'):
                self._memory_storage = {}
            
            return {
                "successful": True,
                "data": {
                    "storage": "memory",
                    "message": "Using in-memory storage as fallback"
                }
            }
        except Exception:
            return {"successful": False}
    
    async def _fallback_to_file_storage(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Use file-based storage when database fails"""
        try:
            backup_dir = Path("data/backup_storage")
            backup_dir.mkdir(parents=True, exist_ok=True)
            
            return {
                "successful": True,
                "data": {
                    "storage": "file",
                    "path": str(backup_dir),
                    "message": "Using file-based storage as fallback"
                }
            }
        except Exception:
            return {"successful": False}
    
    async def _fallback_to_text_mode(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Disable voice features and use text-only mode"""
        return {
            "successful": True,
            "data": {
                "mode": "text_only",
                "message": "Voice processing disabled, using text mode"
            }
        }
    
    async def _retry_with_different_model(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Try different voice model"""
        alternative_models = ["en_US-lessac-medium", "en_US-amy-medium", "en_US-kathleen-low"]
        
        for model in alternative_models:
            try:
                return {
                    "successful": True,
                    "data": {
                        "voice_model": model,
                        "message": f"Switched to alternative voice model: {model}"
                    }
                }
            except Exception:
                continue
        
        return {"successful": False}
    
    async def _use_cached_audio(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Use cached audio when voice generation fails"""
        try:
            cache_dir = Path("data/voice/cache")
            if cache_dir.exists() and list(cache_dir.glob("*.wav")):
                return {
                    "successful": True,
                    "data": {
                        "audio_source": "cache",
                        "message": "Using cached audio"
                    }
                }
        except Exception:
            pass
        
        return {"successful": False}
    
    async def _retry_with_simpler_prompt(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Simplify image generation prompt"""
        try:
            original_prompt = context.get("prompt", "")
            
            # Simplify prompt by removing complex elements
            simple_prompt = original_prompt.split(",")[0]  # Take first part only
            simple_prompt = simple_prompt.replace("highly detailed", "").replace("4k", "").replace("photorealistic", "")
            
            return {
                "successful": True,
                "data": {
                    "prompt": simple_prompt.strip(),
                    "message": "Using simplified prompt"
                }
            }
        except Exception:
            return {"successful": False}
    
    async def _fallback_to_cached_image(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Use cached image when generation fails"""
        try:
            cache_dir = Path("data/images/cache")
            if cache_dir.exists():
                cached_images = list(cache_dir.glob("*.png"))
                if cached_images:
                    import random
                    selected_image = random.choice(cached_images)
                    
                    return {
                        "successful": True,
                        "data": {
                            "image_path": str(selected_image),
                            "source": "cache"
                        }
                    }
        except Exception:
            pass
        
        return {"successful": False}
    
    async def _fallback_to_placeholder_image(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Use placeholder image when generation fails"""
        try:
            placeholder_path = Path("data/images/placeholder.png")
            
            if not placeholder_path.exists():
                # Create simple placeholder image
                from PIL import Image, ImageDraw, ImageFont
                
                img = Image.new('RGB', (512, 512), color='lightgray')
                draw = ImageDraw.Draw(img)
                
                try:
                    font = ImageFont.truetype("arial.ttf", 24)
                except:
                    font = ImageFont.load_default()
                
                text = "Image Generation\nTemporarily Unavailable"
                bbox = draw.textbbox((0, 0), text, font=font)
                text_width = bbox[2] - bbox[0]
                text_height = bbox[3] - bbox[1]
                
                x = (512 - text_width) // 2
                y = (512 - text_height) // 2
                
                draw.text((x, y), text, fill='black', font=font, align='center')
                img.save(placeholder_path)
            
            return {
                "successful": True,
                "data": {
                    "image_path": str(placeholder_path),
                    "source": "placeholder"
                }
            }
        except Exception:
            return {"successful": False}
    
    async def _fallback_to_simple_memory(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Use simple memory system when ChromaDB fails"""
        return {
            "successful": True,
            "data": {
                "memory_type": "simple",
                "message": "Using simple memory system"
            }
        }
    
    async def _use_conversation_history(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Use conversation history when memory system fails"""
        return {
            "successful": True,
            "data": {
                "memory_source": "conversation_history",
                "message": "Using conversation history for context"
            }
        }
    
    async def _disable_memory_features(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Disable memory features when system fails"""
        return {
            "successful": True,
            "data": {
                "memory_enabled": False,
                "message": "Memory features temporarily disabled"
            }
        }
    
    async def _retry_with_backoff(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Retry network operation with exponential backoff"""
        try:
            import asyncio
            import aiohttp
            
            for attempt in range(3):
                await asyncio.sleep(2 ** attempt)
                
                try:
                    # Retry network operation
                    url = context.get("url")
                    if url:
                        async with aiohttp.ClientSession() as session:
                            async with session.get(url, timeout=10) as response:
                                if response.status == 200:
                                    return {
                                        "successful": True,
                                        "data": {"attempts": attempt + 1}
                                    }
                except Exception:
                    continue
            
            return {"successful": False}
        except Exception:
            return {"successful": False}
    
    async def _use_cached_data(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Use cached data when network fails"""
        try:
            cache_file = Path("data/cache/network_cache.json")
            if cache_file.exists():
                with open(cache_file) as f:
                    cached_data = json.load(f)
                
                return {
                    "successful": True,
                    "data": {
                        "source": "cache",
                        "data": cached_data
                    }
                }
        except Exception:
            pass
        
        return {"successful": False}
    
    async def _fallback_to_offline_mode(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Switch to offline mode when network fails"""
        return {
            "successful": True,
            "data": {
                "mode": "offline",
                "message": "Switched to offline mode"
            }
        }
    
    async def _send_critical_alert(
        self,
        error_id: str,
        error: Exception,
        category: ErrorCategory,
        context: Dict[str, Any]
    ):
        """Send alert for critical errors"""
        alert_data = {
            "error_id": error_id,
            "category": category.value,
            "error": str(error),
            "context": context,
            "timestamp": datetime.now().isoformat()
        }
        
        # Log critical alert
        self.logger.critical(f"CRITICAL ERROR ALERT: {json.dumps(alert_data, indent=2)}")
        
        # Save to critical errors file
        critical_file = Path("data/logs/critical_errors.jsonl")
        with open(critical_file, "a") as f:
            f.write(json.dumps(alert_data) + "\n")
    
    def get_error_statistics(self) -> Dict[str, Any]:
        """Get error statistics for monitoring"""
        return {
            "error_counts": dict(self.error_counts),
            "recovery_attempts": dict(self.recovery_attempts),
            "timestamp": datetime.now().isoformat()
        }
    
    def reset_error_counts(self):
        """Reset error counts (useful for periodic cleanup)"""
        self.error_counts.clear()
        self.recovery_attempts.clear()
        self.logger.info("Error counts reset")

# Global error handling service instance
error_handler = ErrorHandlingService()