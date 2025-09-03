#!/usr/bin/env python3
"""
Safe Image Generator Wrapper

Provides a safe wrapper around image generation to prevent server crashes
during the generation process with comprehensive error handling and recovery.
"""

import os
import gc
import time
import asyncio
import logging
import threading
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from contextlib import contextmanager
import traceback

# AI libraries with safe imports
try:
    import torch
    import torch.cuda
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

try:
    from diffusers import StableDiffusionXLPipeline
    DIFFUSERS_AVAILABLE = True
except ImportError:
    DIFFUSERS_AVAILABLE = False

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GenerationTimeout(Exception):
    """Exception raised when image generation times out"""
    pass

class SafeImageGenerator:
    """Safe wrapper for image generation with comprehensive error handling"""
    
    def __init__(self, generation_timeout: int = 120):
        self.generation_timeout = generation_timeout
        self._generation_lock = threading.Lock()
        self.active_generations = set()
        
        logger.info("SafeImageGenerator initialized")
    
    @contextmanager
    def safe_generation_context(self, generation_id: str):
        """Context manager for safe image generation with cleanup"""
        start_time = time.time()
        
        # Track active generation
        self.active_generations.add(generation_id)
        
        try:
            logger.info(f"Starting safe generation context for {generation_id}")
            yield
            
        except Exception as e:
            logger.error(f"Error in generation context for {generation_id}: {e}")
            logger.error(f"Traceback: {traceback.format_exc()}")
            
            # Emergency cleanup
            self._emergency_cleanup_generation(generation_id)
            raise
        
        finally:
            generation_time = time.time() - start_time
            self.active_generations.discard(generation_id)
            logger.info(f"Generation context completed for {generation_id} in {generation_time:.2f}s")
    
    def _emergency_cleanup_generation(self, generation_id: str):
        """Emergency cleanup for failed generation"""
        try:
            logger.info(f"Performing emergency cleanup for generation {generation_id}")
            
            # Force garbage collection
            gc.collect()
            
            # Clear GPU cache if available
            if TORCH_AVAILABLE and torch.cuda.is_available():
                torch.cuda.empty_cache()
                torch.cuda.synchronize()
            
            logger.info(f"Emergency cleanup completed for {generation_id}")
            
        except Exception as e:
            logger.error(f"Error during emergency cleanup: {e}")
    
    async def safe_generate_with_pipeline(self, 
                                         pipeline: Any,
                                         prompt: str,
                                         generation_id: str,
                                         **generation_kwargs) -> Dict[str, Any]:
        """Safely generate image with pipeline and comprehensive error handling"""
        
        # Check if generation is already in progress
        if not self._generation_lock.acquire(blocking=False):
            return {
                'success': False,
                'error_message': 'Another image generation is in progress. Please wait.',
                'error_type': 'generation_busy'
            }
        
        try:
            # Generate with timeout
            result = await asyncio.wait_for(
                self._generate_internal(pipeline, prompt, generation_id, **generation_kwargs),
                timeout=self.generation_timeout
            )
            return result
            
        except asyncio.TimeoutError:
            self._emergency_cleanup_generation(generation_id)
            return {
                'success': False,
                'error_message': f'Image generation timed out after {self.generation_timeout} seconds',
                'error_type': 'generation_timeout'
            }
        
        except Exception as e:
            self._emergency_cleanup_generation(generation_id)
            return {
                'success': False,
                'error_message': f'Image generation failed: {str(e)}',
                'error_type': 'generation_error',
                'traceback': traceback.format_exc()
            }
        
        finally:
            self._generation_lock.release()
    
    async def _generate_internal(self, 
                               pipeline: Any,
                               prompt: str,
                               generation_id: str,
                               **generation_kwargs) -> Dict[str, Any]:
        """Internal generation method with comprehensive error handling"""
        
        start_time = time.time()
        
        try:
            with self.safe_generation_context(generation_id):
                logger.info(f"Starting image generation for {generation_id}")
                
                # Validate pipeline
                if pipeline is None:
                    raise ValueError("Pipeline is None")
                
                # Check GPU memory before generation
                if TORCH_AVAILABLE and torch.cuda.is_available():
                    try:
                        memory_before = torch.cuda.memory_allocated() / 1024**3
                        memory_total = torch.cuda.get_device_properties(0).total_memory / 1024**3
                        memory_available = memory_total - memory_before
                        
                        logger.info(f"GPU memory before generation: {memory_before:.2f}GB / {memory_total:.2f}GB")
                        
                        # Check if we have enough memory (rough estimate)
                        if memory_available < 2.0:  # Need at least 2GB free
                            logger.warning(f"Low GPU memory: {memory_available:.2f}GB available")
                            # Try to free some memory
                            torch.cuda.empty_cache()
                            gc.collect()
                            
                            # Check again
                            memory_after_cleanup = torch.cuda.memory_allocated() / 1024**3
                            memory_available_after = memory_total - memory_after_cleanup
                            
                            if memory_available_after < 1.5:  # Still not enough
                                raise RuntimeError(f"Insufficient GPU memory: {memory_available_after:.2f}GB available, need ~2GB")
                    
                    except Exception as memory_error:
                        logger.warning(f"Could not check GPU memory: {memory_error}")
                
                # Prepare generation parameters with safety defaults
                safe_kwargs = {
                    'prompt': prompt,
                    'num_inference_steps': generation_kwargs.get('steps', 30),
                    'guidance_scale': generation_kwargs.get('guidance_scale', 7.5),
                    'width': generation_kwargs.get('width', 768),
                    'height': generation_kwargs.get('height', 1024),
                    'generator': None
                }
                
                # Set up generator with seed if provided
                seed = generation_kwargs.get('seed')
                if seed is not None:
                    if TORCH_AVAILABLE:
                        device = next(pipeline.parameters()).device if hasattr(pipeline, 'parameters') else 'cpu'
                        safe_kwargs['generator'] = torch.Generator(device=device).manual_seed(seed)
                
                # Add negative prompt if provided
                negative_prompt = generation_kwargs.get('negative_prompt')
                if negative_prompt:
                    safe_kwargs['negative_prompt'] = negative_prompt
                
                # Limit parameters to safe ranges
                safe_kwargs['num_inference_steps'] = max(10, min(safe_kwargs['num_inference_steps'], 100))
                safe_kwargs['guidance_scale'] = max(1.0, min(safe_kwargs['guidance_scale'], 20.0))
                safe_kwargs['width'] = max(256, min(safe_kwargs['width'], 1536))
                safe_kwargs['height'] = max(256, min(safe_kwargs['height'], 1536))
                
                logger.info(f"Generation parameters: {safe_kwargs}")
                
                # Generate image with error handling
                try:
                    # Run generation in executor to prevent blocking
                    loop = asyncio.get_event_loop()
                    result = await loop.run_in_executor(
                        None, 
                        lambda: pipeline(**safe_kwargs)
                    )
                    
                    if result is None or not hasattr(result, 'images') or not result.images:
                        raise ValueError("Pipeline returned no images")
                    
                    image = result.images[0]
                    
                    if image is None:
                        raise ValueError("Generated image is None")
                    
                    generation_time = time.time() - start_time
                    
                    # Check GPU memory after generation
                    if TORCH_AVAILABLE and torch.cuda.is_available():
                        try:
                            memory_after = torch.cuda.memory_allocated() / 1024**3
                            logger.info(f"GPU memory after generation: {memory_after:.2f}GB")
                        except Exception:
                            pass
                    
                    logger.info(f"Successfully generated image for {generation_id} in {generation_time:.2f}s")
                    
                    return {
                        'success': True,
                        'image': image,
                        'generation_time': generation_time,
                        'parameters_used': safe_kwargs,
                        'warnings': []
                    }
                    
                except torch.cuda.OutOfMemoryError as oom_error:
                    # Handle GPU out of memory
                    logger.error(f"GPU out of memory during generation: {oom_error}")
                    
                    # Emergency cleanup
                    torch.cuda.empty_cache()
                    gc.collect()
                    
                    raise RuntimeError(f"GPU out of memory during image generation. Try reducing image size or using fewer steps.")
                
                except RuntimeError as runtime_error:
                    if "out of memory" in str(runtime_error).lower():
                        # Handle various OOM errors
                        logger.error(f"Memory error during generation: {runtime_error}")
                        
                        if TORCH_AVAILABLE and torch.cuda.is_available():
                            torch.cuda.empty_cache()
                        gc.collect()
                        
                        raise RuntimeError(f"Out of memory during image generation: {runtime_error}")
                    else:
                        raise
                
                except Exception as gen_error:
                    logger.error(f"Generation error: {gen_error}")
                    logger.error(f"Generation traceback: {traceback.format_exc()}")
                    raise
                
        except Exception as e:
            generation_time = time.time() - start_time
            logger.error(f"Image generation failed for {generation_id} after {generation_time:.2f}s: {e}")
            raise
    
    def get_active_generations(self) -> List[str]:
        """Get list of currently active generation IDs"""
        return list(self.active_generations)
    
    def is_generation_active(self, generation_id: str) -> bool:
        """Check if a specific generation is currently active"""
        return generation_id in self.active_generations
    
    def cancel_all_generations(self):
        """Cancel all active generations (emergency stop)"""
        logger.warning("Cancelling all active generations")
        
        # Clear tracking
        self.active_generations.clear()
        
        # Force cleanup
        gc.collect()
        if TORCH_AVAILABLE and torch.cuda.is_available():
            torch.cuda.empty_cache()
            torch.cuda.synchronize()
        
        logger.info("All generations cancelled")

# Global instance
_safe_image_generator = None

def get_safe_image_generator() -> SafeImageGenerator:
    """Get the global SafeImageGenerator instance"""
    global _safe_image_generator
    if _safe_image_generator is None:
        _safe_image_generator = SafeImageGenerator()
    return _safe_image_generator