"""
Asynchronous Image Queue Service for non-blocking image generation
"""

import asyncio
import json
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from enum import Enum
from dataclasses import dataclass, asdict
from pathlib import Path
import logging
from concurrent.futures import ThreadPoolExecutor
import threading
import time

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class QueueStatus(Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class QueuePriority(Enum):
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4

@dataclass
class ImageGenerationRequest:
    """Image generation request data structure"""
    id: str
    agent_id: str
    prompt: str
    negative_prompt: Optional[str] = None
    width: int = 768
    height: int = 1024
    steps: int = 50
    guidance_scale: float = 7.5
    seed: Optional[int] = None
    nsfw: bool = False
    style: Optional[str] = None
    quality: str = "standard"
    use_character_consistency: bool = True
    lora_configs: Optional[List[Dict[str, Any]]] = None
    priority: QueuePriority = QueuePriority.NORMAL
    created_at: datetime = None
    timeout_seconds: int = 300  # 5 minutes default timeout
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        data = asdict(self)
        data['priority'] = self.priority.value
        data['created_at'] = self.created_at.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ImageGenerationRequest':
        """Create from dictionary"""
        data = data.copy()
        data['priority'] = QueuePriority(data['priority'])
        data['created_at'] = datetime.fromisoformat(data['created_at'])
        return cls(**data)

@dataclass
class QueueItem:
    """Queue item with status tracking"""
    request: ImageGenerationRequest
    status: QueueStatus = QueueStatus.QUEUED
    progress: float = 0.0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    retry_count: int = 0
    max_retries: int = 2
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            'request': self.request.to_dict(),
            'status': self.status.value,
            'progress': self.progress,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'error': self.error,
            'result': self.result,
            'retry_count': self.retry_count,
            'max_retries': self.max_retries
        }

class ImageQueueService:
    """Asynchronous image generation queue service"""
    
    def __init__(self, max_concurrent_jobs: int = 2, max_queue_size: int = 100):
        self.max_concurrent_jobs = max_concurrent_jobs
        self.max_queue_size = max_queue_size
        
        # Queue storage
        self.queue: List[QueueItem] = []
        self.processing: Dict[str, QueueItem] = {}
        self.completed: Dict[str, QueueItem] = {}
        self.failed: Dict[str, QueueItem] = {}
        
        # Thread safety
        self.queue_lock = threading.RLock()
        
        # Worker management
        self.workers_running = False
        self.worker_tasks: List[asyncio.Task] = []
        self.executor = ThreadPoolExecutor(max_workers=max_concurrent_jobs, thread_name_prefix="ImageGen")
        
        # Event callbacks
        self.completion_callbacks: List[Callable[[str, Dict[str, Any]], None]] = []
        self.progress_callbacks: List[Callable[[str, float], None]] = []
        self.error_callbacks: List[Callable[[str, str], None]] = []
        
        # Statistics
        self.stats = {
            'total_requests': 0,
            'completed_requests': 0,
            'failed_requests': 0,
            'cancelled_requests': 0,
            'average_processing_time': 0.0,
            'queue_high_water_mark': 0
        }
        
        # Start background workers
        self.start_workers()
        
        logger.info(f"Image queue service initialized with {max_concurrent_jobs} workers")
    
    def start_workers(self):
        """Start background worker tasks"""
        if not self.workers_running:
            self.workers_running = True
            
            try:
                # Check if there's a running event loop
                loop = asyncio.get_running_loop()
                
                # Create worker tasks
                for i in range(self.max_concurrent_jobs):
                    task = asyncio.create_task(self._worker_loop(f"worker-{i}"))
                    self.worker_tasks.append(task)
                
                # Create cleanup task
                cleanup_task = asyncio.create_task(self._cleanup_loop())
                self.worker_tasks.append(cleanup_task)
                
                logger.info(f"Started {len(self.worker_tasks)} background tasks")
            except RuntimeError:
                # No event loop running, defer task creation
                logger.info("No event loop running, deferring worker task creation")
    
    def stop_workers(self):
        """Stop background worker tasks"""
        if self.workers_running:
            self.workers_running = False
            
            # Cancel all worker tasks
            for task in self.worker_tasks:
                task.cancel()
            
            # Shutdown executor
            self.executor.shutdown(wait=True)
            
            logger.info("Stopped all background workers")
    
    async def queue_image_generation(self, request: ImageGenerationRequest) -> str:
        """Queue an image generation request"""
        with self.queue_lock:
            # Check queue size limit
            if len(self.queue) >= self.max_queue_size:
                raise ValueError(f"Queue is full (max {self.max_queue_size} items)")
            
            # Create queue item
            queue_item = QueueItem(request=request)
            
            # Insert based on priority (higher priority first)
            inserted = False
            for i, item in enumerate(self.queue):
                if request.priority.value > item.request.priority.value:
                    self.queue.insert(i, queue_item)
                    inserted = True
                    break
            
            if not inserted:
                self.queue.append(queue_item)
            
            # Update statistics
            self.stats['total_requests'] += 1
            self.stats['queue_high_water_mark'] = max(
                self.stats['queue_high_water_mark'], 
                len(self.queue)
            )
            
            logger.info(f"Queued image generation request {request.id} (priority: {request.priority.name})")
            
            return request.id
    
    def get_queue_status(self, request_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a queued request"""
        with self.queue_lock:
            # Check processing
            if request_id in self.processing:
                return self.processing[request_id].to_dict()
            
            # Check completed
            if request_id in self.completed:
                return self.completed[request_id].to_dict()
            
            # Check failed
            if request_id in self.failed:
                return self.failed[request_id].to_dict()
            
            # Check queue
            for item in self.queue:
                if item.request.id == request_id:
                    return item.to_dict()
            
            return None
    
    def cancel_request(self, request_id: str) -> bool:
        """Cancel a queued request"""
        with self.queue_lock:
            # Remove from queue if not started
            for i, item in enumerate(self.queue):
                if item.request.id == request_id:
                    self.queue.pop(i)
                    item.status = QueueStatus.CANCELLED
                    self.stats['cancelled_requests'] += 1
                    logger.info(f"Cancelled queued request {request_id}")
                    return True
            
            # Cannot cancel if already processing or completed
            if request_id in self.processing:
                logger.warning(f"Cannot cancel request {request_id} - already processing")
                return False
            
            if request_id in self.completed or request_id in self.failed:
                logger.warning(f"Cannot cancel request {request_id} - already completed")
                return False
            
            logger.warning(f"Request {request_id} not found for cancellation")
            return False
    
    def get_queue_info(self) -> Dict[str, Any]:
        """Get current queue information"""
        with self.queue_lock:
            return {
                'queue_length': len(self.queue),
                'processing_count': len(self.processing),
                'completed_count': len(self.completed),
                'failed_count': len(self.failed),
                'max_queue_size': self.max_queue_size,
                'max_concurrent_jobs': self.max_concurrent_jobs,
                'workers_running': self.workers_running,
                'statistics': self.stats.copy()
            }
    
    def get_queue_items(self, status: Optional[QueueStatus] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """Get queue items with optional status filter"""
        with self.queue_lock:
            items = []
            
            if status is None or status == QueueStatus.QUEUED:
                items.extend([item.to_dict() for item in self.queue[:limit]])
            
            if status is None or status == QueueStatus.PROCESSING:
                items.extend([item.to_dict() for item in self.processing.values()])
            
            if status is None or status == QueueStatus.COMPLETED:
                completed_items = list(self.completed.values())[-limit:]
                items.extend([item.to_dict() for item in completed_items])
            
            if status is None or status == QueueStatus.FAILED:
                failed_items = list(self.failed.values())[-limit:]
                items.extend([item.to_dict() for item in failed_items])
            
            return items[:limit]
    
    def add_completion_callback(self, callback: Callable[[str, Dict[str, Any]], None]):
        """Add callback for when image generation completes"""
        self.completion_callbacks.append(callback)
    
    def add_progress_callback(self, callback: Callable[[str, float], None]):
        """Add callback for progress updates"""
        self.progress_callbacks.append(callback)
    
    def add_error_callback(self, callback: Callable[[str, str], None]):
        """Add callback for errors"""
        self.error_callbacks.append(callback)
    
    async def _worker_loop(self, worker_name: str):
        """Main worker loop for processing queue items"""
        logger.info(f"Worker {worker_name} started")
        
        while self.workers_running:
            try:
                # Get next item from queue
                queue_item = None
                with self.queue_lock:
                    if self.queue:
                        queue_item = self.queue.pop(0)
                        queue_item.status = QueueStatus.PROCESSING
                        queue_item.started_at = datetime.now()
                        self.processing[queue_item.request.id] = queue_item
                
                if queue_item is None:
                    # No work available, wait a bit
                    await asyncio.sleep(1.0)
                    continue
                
                logger.info(f"Worker {worker_name} processing request {queue_item.request.id}")
                
                # Process the image generation
                try:
                    result = await self._process_image_generation(queue_item, worker_name)
                    
                    # Mark as completed
                    with self.queue_lock:
                        queue_item.status = QueueStatus.COMPLETED
                        queue_item.completed_at = datetime.now()
                        queue_item.result = result
                        queue_item.progress = 1.0
                        
                        # Move to completed
                        if queue_item.request.id in self.processing:
                            del self.processing[queue_item.request.id]
                        self.completed[queue_item.request.id] = queue_item
                        
                        # Update statistics
                        self.stats['completed_requests'] += 1
                        processing_time = (queue_item.completed_at - queue_item.started_at).total_seconds()
                        self._update_average_processing_time(processing_time)
                    
                    # Notify completion callbacks
                    for callback in self.completion_callbacks:
                        try:
                            callback(queue_item.request.id, result)
                        except Exception as e:
                            logger.error(f"Error in completion callback: {e}")
                    
                    logger.info(f"Worker {worker_name} completed request {queue_item.request.id}")
                
                except Exception as e:
                    # Handle processing error
                    error_msg = str(e)
                    logger.error(f"Worker {worker_name} failed to process {queue_item.request.id}: {error_msg}")
                    
                    with self.queue_lock:
                        queue_item.error = error_msg
                        queue_item.retry_count += 1
                        
                        # Check if we should retry
                        if queue_item.retry_count <= queue_item.max_retries:
                            # Retry: move back to queue with lower priority
                            queue_item.status = QueueStatus.QUEUED
                            queue_item.started_at = None
                            queue_item.request.priority = QueuePriority.LOW
                            
                            if queue_item.request.id in self.processing:
                                del self.processing[queue_item.request.id]
                            
                            self.queue.append(queue_item)
                            logger.info(f"Retrying request {queue_item.request.id} (attempt {queue_item.retry_count})")
                        else:
                            # Max retries exceeded, mark as failed
                            queue_item.status = QueueStatus.FAILED
                            queue_item.completed_at = datetime.now()
                            
                            if queue_item.request.id in self.processing:
                                del self.processing[queue_item.request.id]
                            self.failed[queue_item.request.id] = queue_item
                            
                            self.stats['failed_requests'] += 1
                            
                            # Notify error callbacks
                            for callback in self.error_callbacks:
                                try:
                                    callback(queue_item.request.id, error_msg)
                                except Exception as cb_e:
                                    logger.error(f"Error in error callback: {cb_e}")
            
            except asyncio.CancelledError:
                logger.info(f"Worker {worker_name} cancelled")
                break
            except Exception as e:
                logger.error(f"Unexpected error in worker {worker_name}: {e}")
                await asyncio.sleep(5.0)  # Wait before retrying
        
        logger.info(f"Worker {worker_name} stopped")
    
    async def _process_image_generation(self, queue_item: QueueItem, worker_name: str) -> Dict[str, Any]:
        """Process a single image generation request"""
        request = queue_item.request
        
        # Check for timeout
        if datetime.now() - request.created_at > timedelta(seconds=request.timeout_seconds):
            raise TimeoutError(f"Request {request.id} timed out after {request.timeout_seconds} seconds")
        
        # Update progress
        queue_item.progress = 0.1
        for callback in self.progress_callbacks:
            try:
                callback(request.id, queue_item.progress)
            except Exception as e:
                logger.error(f"Error in progress callback: {e}")
        
        # Import image generation service
        from services.image_generation_service import ImageGenerationService
        
        # Get or create image service instance
        image_service = ImageGenerationService()
        
        # Update progress
        queue_item.progress = 0.2
        for callback in self.progress_callbacks:
            try:
                callback(request.id, queue_item.progress)
            except Exception as e:
                logger.error(f"Error in progress callback: {e}")
        
        # Check system resources and optimize if needed
        try:
            from services.image_generation_performance_optimizer import get_performance_optimizer
            performance_optimizer = get_performance_optimizer()
            
            # Check if we should use CPU fallback
            if performance_optimizer.should_use_cpu_fallback():
                logger.info(f"Using CPU fallback for request {request.id} due to resource constraints")
                # Adjust settings for CPU generation
                request.width = min(request.width, 512)
                request.height = min(request.height, 512)
                request.steps = min(request.steps, 30)
        except Exception as opt_error:
            logger.warning(f"Performance optimization check failed: {opt_error}")
        
        # Generate the image
        logger.info(f"Generating image for request {request.id}")
        
        generation_result = await image_service.generate_image(
            agent_id=request.agent_id,
            prompt=request.prompt,
            negative_prompt=request.negative_prompt,
            width=request.width,
            height=request.height,
            steps=request.steps,
            guidance_scale=request.guidance_scale,
            seed=request.seed,
            nsfw=request.nsfw,
            quality=request.quality,
            style=request.style,
            lora_configs=request.lora_configs,
            use_character_consistency=request.use_character_consistency
        )
        
        if not generation_result.get('success', False):
            raise RuntimeError(f"Image generation failed: {generation_result.get('error', 'Unknown error')}")
        
        # Update progress
        queue_item.progress = 0.9
        for callback in self.progress_callbacks:
            try:
                callback(request.id, queue_item.progress)
            except Exception as e:
                logger.error(f"Error in progress callback: {e}")
        
        # Prepare result
        result = {
            'request_id': request.id,
            'agent_id': request.agent_id,
            'image_id': generation_result['image_id'],
            'image_data': generation_result['image_data'],
            'file_path': generation_result['metadata'].get('file_path'),
            'prompt': request.prompt,
            'settings': generation_result['metadata'].get('settings', {}),
            'created_at': generation_result['metadata'].get('created_at'),
            'processing_time': (datetime.now() - queue_item.started_at).total_seconds(),
            'worker': worker_name
        }
        
        logger.info(f"Successfully generated image for request {request.id}")
        return result
    
    async def _cleanup_loop(self):
        """Background cleanup task for old completed/failed items"""
        logger.info("Cleanup task started")
        
        while self.workers_running:
            try:
                await asyncio.sleep(300)  # Run every 5 minutes
                
                cutoff_time = datetime.now() - timedelta(hours=24)  # Keep items for 24 hours
                
                with self.queue_lock:
                    # Clean up old completed items
                    completed_to_remove = []
                    for request_id, item in self.completed.items():
                        if item.completed_at and item.completed_at < cutoff_time:
                            completed_to_remove.append(request_id)
                    
                    for request_id in completed_to_remove:
                        del self.completed[request_id]
                    
                    # Clean up old failed items
                    failed_to_remove = []
                    for request_id, item in self.failed.items():
                        if item.completed_at and item.completed_at < cutoff_time:
                            failed_to_remove.append(request_id)
                    
                    for request_id in failed_to_remove:
                        del self.failed[request_id]
                    
                    if completed_to_remove or failed_to_remove:
                        logger.info(f"Cleaned up {len(completed_to_remove)} completed and {len(failed_to_remove)} failed items")
            
            except asyncio.CancelledError:
                logger.info("Cleanup task cancelled")
                break
            except Exception as e:
                logger.error(f"Error in cleanup task: {e}")
        
        logger.info("Cleanup task stopped")
    
    def _update_average_processing_time(self, processing_time: float):
        """Update average processing time statistic"""
        current_avg = self.stats['average_processing_time']
        completed_count = self.stats['completed_requests']
        
        if completed_count == 1:
            self.stats['average_processing_time'] = processing_time
        else:
            # Calculate running average
            self.stats['average_processing_time'] = (
                (current_avg * (completed_count - 1) + processing_time) / completed_count
            )

# Global service instance
_image_queue_service: Optional[ImageQueueService] = None

def get_image_queue_service() -> ImageQueueService:
    """Get or create the global image queue service instance"""
    global _image_queue_service
    
    if _image_queue_service is None:
        _image_queue_service = ImageQueueService()
    
    return _image_queue_service

def shutdown_image_queue_service():
    """Shutdown the global image queue service"""
    global _image_queue_service
    
    if _image_queue_service is not None:
        _image_queue_service.stop_workers()
        _image_queue_service = None