"""
Unit tests for Image Queue Service
"""

import pytest
import asyncio
import json
import uuid
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from concurrent.futures import ThreadPoolExecutor

# Add python-backend to path
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "python-backend"))

# Import the module to test
try:
    from services.image_queue_service import ImageQueueService
except ImportError:
    # Create mock classes for testing if imports fail
    from enum import Enum
    from dataclasses import dataclass
    from datetime import datetime
    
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
        id: str
        agent_id: str
        prompt: str
        priority: QueuePriority = QueuePriority.NORMAL
        created_at: datetime = None
        status: QueueStatus = QueueStatus.QUEUED
        
        def to_dict(self):
            return {
                'id': self.id,
                'agent_id': self.agent_id,
                'prompt': self.prompt,
                'priority': self.priority.value,
                'status': self.status.value
            }
    
    @dataclass
    class ImageGenerationResult:
        request_id: str
        success: bool
        image_id: str = None
        image_path: str = None
        image_base64: str = None
        metadata: dict = None
        error_message: str = None
        processing_time: float = 0.0
        completed_at: datetime = None
        
        def to_dict(self):
            return {
                'request_id': self.request_id,
                'success': self.success,
                'image_id': self.image_id,
                'processing_time': self.processing_time
            }
    
    class ImageQueueService:
        def __init__(self):
            self.request_queue = asyncio.Queue()
            self.active_requests = {}
            self.completed_requests = {}
            self.failed_requests = {}
            self.max_concurrent_requests = 2
            self.max_queue_size = 100
            self.is_processing = False

class TestImageQueueService:
    """Test cases for Image Queue Service"""
    
    @pytest.fixture
    def queue_service(self):
        """Create a test instance of ImageQueueService"""
        with patch('python_backend.services.image_queue_service.get_image_generation_service'), \
             patch('python_backend.services.image_queue_service.get_websocket_manager'):
            service = ImageQueueService()
            return service
    
    @pytest.fixture
    def sample_request(self):
        """Sample image generation request for testing"""
        return ImageGenerationRequest(
            id=str(uuid.uuid4()),
            agent_id="test_agent_123",
            prompt="portrait photo of a woman",
            negative_prompt="low quality, blurry",
            width=768,
            height=1024,
            steps=50,
            guidance_scale=7.5,
            seed=12345,
            nsfw=False,
            style="realistic",
            quality="standard",
            use_character_consistency=True,
            priority=QueuePriority.NORMAL,
            created_at=datetime.now(),
            status=QueueStatus.QUEUED
        )
    
    def test_initialization(self, queue_service):
        """Test ImageQueueService initialization"""
        assert isinstance(queue_service.request_queue, asyncio.Queue)
        assert isinstance(queue_service.active_requests, dict)
        assert isinstance(queue_service.completed_requests, dict)
        assert isinstance(queue_service.failed_requests, dict)
        assert queue_service.max_concurrent_requests > 0
        assert queue_service.max_queue_size > 0
        assert queue_service.is_processing is False
    
    @pytest.mark.asyncio
    async def test_queue_image_generation_success(self, queue_service, sample_request):
        """Test successful image generation queueing"""
        request_id = await queue_service.queue_image_generation(sample_request)
        
        assert request_id == sample_request.id
        assert request_id in queue_service.active_requests
        assert queue_service.active_requests[request_id].status == QueueStatus.QUEUED
    
    @pytest.mark.asyncio
    async def test_queue_image_generation_duplicate_request(self, queue_service, sample_request):
        """Test queueing duplicate request"""
        # Queue first request
        request_id1 = await queue_service.queue_image_generation(sample_request)
        
        # Try to queue same request again
        request_id2 = await queue_service.queue_image_generation(sample_request)
        
        # Should return same request ID
        assert request_id1 == request_id2
    
    @pytest.mark.asyncio
    async def test_queue_image_generation_queue_full(self, queue_service, sample_request):
        """Test queueing when queue is full"""
        # Fill up the queue
        queue_service.max_queue_size = 2
        
        # Add requests to fill queue
        await queue_service.queue_image_generation(sample_request)
        
        sample_request2 = sample_request
        sample_request2.id = str(uuid.uuid4())
        await queue_service.queue_image_generation(sample_request2)
        
        # Try to add one more (should fail)
        sample_request3 = sample_request
        sample_request3.id = str(uuid.uuid4())
        
        with pytest.raises(Exception):  # Should raise queue full exception
            await queue_service.queue_image_generation(sample_request3)
    
    def test_get_queue_status_existing_request(self, queue_service, sample_request):
        """Test getting queue status for existing request"""
        # Add request to active requests
        queue_service.active_requests[sample_request.id] = sample_request
        
        status = queue_service.get_queue_status(sample_request.id)
        
        assert status is not None
        assert status['request_id'] == sample_request.id
        assert status['status'] == QueueStatus.QUEUED.value
        assert status['agent_id'] == sample_request.agent_id
        assert 'created_at' in status
        assert 'queue_position' in status
    
    def test_get_queue_status_completed_request(self, queue_service, sample_request):
        """Test getting queue status for completed request"""
        # Add request to completed requests
        result = ImageGenerationResult(
            request_id=sample_request.id,
            success=True,
            image_id="img_123",
            image_path="/path/to/image.png",
            image_base64="base64data",
            metadata={"test": "data"},
            error_message=None,
            processing_time=5.2,
            completed_at=datetime.now()
        )
        queue_service.completed_requests[sample_request.id] = result
        
        status = queue_service.get_queue_status(sample_request.id)
        
        assert status is not None
        assert status['status'] == QueueStatus.COMPLETED.value
        assert status['success'] is True
        assert status['image_id'] == "img_123"
        assert 'processing_time' in status
    
    def test_get_queue_status_nonexistent_request(self, queue_service):
        """Test getting queue status for nonexistent request"""
        status = queue_service.get_queue_status("nonexistent_id")
        assert status is None
    
    @pytest.mark.asyncio
    async def test_cancel_request_queued(self, queue_service, sample_request):
        """Test cancelling a queued request"""
        # Queue the request
        await queue_service.queue_image_generation(sample_request)
        
        # Cancel it
        success = await queue_service.cancel_request(sample_request.id)
        
        assert success is True
        assert queue_service.active_requests[sample_request.id].status == QueueStatus.CANCELLED
    
    @pytest.mark.asyncio
    async def test_cancel_request_processing(self, queue_service, sample_request):
        """Test cancelling a processing request"""
        # Add request as processing
        sample_request.status = QueueStatus.PROCESSING
        queue_service.active_requests[sample_request.id] = sample_request
        
        # Try to cancel (should fail for processing requests)
        success = await queue_service.cancel_request(sample_request.id)
        
        assert success is False
        assert queue_service.active_requests[sample_request.id].status == QueueStatus.PROCESSING
    
    @pytest.mark.asyncio
    async def test_cancel_request_nonexistent(self, queue_service):
        """Test cancelling nonexistent request"""
        success = await queue_service.cancel_request("nonexistent_id")
        assert success is False
    
    @pytest.mark.asyncio
    async def test_process_queue_single_request(self, queue_service, sample_request):
        """Test processing a single request from queue"""
        # Mock image generation service
        mock_result = ImageGenerationResult(
            request_id=sample_request.id,
            success=True,
            image_id="img_123",
            image_path="/path/to/image.png",
            image_base64="base64data",
            metadata={"test": "data"},
            error_message=None,
            processing_time=5.2,
            completed_at=datetime.now()
        )
        
        with patch.object(queue_service.image_service, 'generate_image', return_value=mock_result):
            # Queue the request
            await queue_service.queue_image_generation(sample_request)
            
            # Start processing
            queue_service.start_processing()
            
            # Wait a bit for processing
            await asyncio.sleep(0.1)
            
            # Stop processing
            queue_service.stop_processing()
            
            # Check result
            assert sample_request.id in queue_service.completed_requests
            assert queue_service.completed_requests[sample_request.id].success is True
    
    @pytest.mark.asyncio
    async def test_process_queue_failed_request(self, queue_service, sample_request):
        """Test processing a request that fails"""
        # Mock image generation service to fail
        mock_result = ImageGenerationResult(
            request_id=sample_request.id,
            success=False,
            image_id=None,
            image_path=None,
            image_base64=None,
            metadata=None,
            error_message="Generation failed",
            processing_time=2.1,
            completed_at=datetime.now()
        )
        
        with patch.object(queue_service.image_service, 'generate_image', return_value=mock_result):
            # Queue the request
            await queue_service.queue_image_generation(sample_request)
            
            # Start processing
            queue_service.start_processing()
            
            # Wait a bit for processing
            await asyncio.sleep(0.1)
            
            # Stop processing
            queue_service.stop_processing()
            
            # Check result
            assert sample_request.id in queue_service.failed_requests
            assert queue_service.failed_requests[sample_request.id].success is False
            assert "Generation failed" in queue_service.failed_requests[sample_request.id].error_message
    
    @pytest.mark.asyncio
    async def test_priority_queue_ordering(self, queue_service):
        """Test that requests are processed in priority order"""
        # Create requests with different priorities
        low_priority_request = ImageGenerationRequest(
            id="low_priority",
            agent_id="test_agent",
            prompt="test",
            priority=QueuePriority.LOW,
            created_at=datetime.now(),
            status=QueueStatus.QUEUED
        )
        
        high_priority_request = ImageGenerationRequest(
            id="high_priority",
            agent_id="test_agent",
            prompt="test",
            priority=QueuePriority.HIGH,
            created_at=datetime.now(),
            status=QueueStatus.QUEUED
        )
        
        urgent_priority_request = ImageGenerationRequest(
            id="urgent_priority",
            agent_id="test_agent",
            prompt="test",
            priority=QueuePriority.URGENT,
            created_at=datetime.now(),
            status=QueueStatus.QUEUED
        )
        
        # Queue in reverse priority order
        await queue_service.queue_image_generation(low_priority_request)
        await queue_service.queue_image_generation(high_priority_request)
        await queue_service.queue_image_generation(urgent_priority_request)
        
        # Get next request (should be urgent priority)
        next_request = await queue_service._get_next_request()
        assert next_request.id == "urgent_priority"
        
        # Get next request (should be high priority)
        next_request = await queue_service._get_next_request()
        assert next_request.id == "high_priority"
        
        # Get next request (should be low priority)
        next_request = await queue_service._get_next_request()
        assert next_request.id == "low_priority"
    
    def test_get_queue_statistics(self, queue_service, sample_request):
        """Test getting queue statistics"""
        # Add some requests in different states
        queue_service.active_requests["queued1"] = sample_request
        queue_service.active_requests["processing1"] = sample_request
        queue_service.active_requests["processing1"].status = QueueStatus.PROCESSING
        
        completed_result = ImageGenerationResult(
            request_id="completed1",
            success=True,
            image_id="img_123",
            image_path="/path/to/image.png",
            image_base64="base64data",
            metadata={},
            error_message=None,
            processing_time=5.2,
            completed_at=datetime.now()
        )
        queue_service.completed_requests["completed1"] = completed_result
        
        failed_result = ImageGenerationResult(
            request_id="failed1",
            success=False,
            image_id=None,
            image_path=None,
            image_base64=None,
            metadata=None,
            error_message="Failed",
            processing_time=2.1,
            completed_at=datetime.now()
        )
        queue_service.failed_requests["failed1"] = failed_result
        
        stats = queue_service.get_queue_statistics()
        
        assert stats['queued_count'] == 1
        assert stats['processing_count'] == 1
        assert stats['completed_count'] == 1
        assert stats['failed_count'] == 1
        assert stats['total_requests'] == 4
        assert 'average_processing_time' in stats
        assert 'success_rate' in stats
    
    def test_cleanup_old_requests(self, queue_service):
        """Test cleanup of old completed/failed requests"""
        # Add old completed request
        old_time = datetime.now() - timedelta(hours=25)  # Older than 24 hours
        old_result = ImageGenerationResult(
            request_id="old_request",
            success=True,
            image_id="img_old",
            image_path="/path/old.png",
            image_base64="old_data",
            metadata={},
            error_message=None,
            processing_time=5.0,
            completed_at=old_time
        )
        queue_service.completed_requests["old_request"] = old_result
        
        # Add recent completed request
        recent_result = ImageGenerationResult(
            request_id="recent_request",
            success=True,
            image_id="img_recent",
            image_path="/path/recent.png",
            image_base64="recent_data",
            metadata={},
            error_message=None,
            processing_time=4.0,
            completed_at=datetime.now()
        )
        queue_service.completed_requests["recent_request"] = recent_result
        
        # Cleanup old requests
        cleaned_count = queue_service._cleanup_old_requests(max_age_hours=24)
        
        assert cleaned_count == 1
        assert "old_request" not in queue_service.completed_requests
        assert "recent_request" in queue_service.completed_requests
    
    def test_websocket_notification_callback(self, queue_service):
        """Test WebSocket notification callback registration"""
        callback_called = False
        callback_data = None
        
        def test_callback(data):
            nonlocal callback_called, callback_data
            callback_called = True
            callback_data = data
        
        # Register callback
        queue_service.on_image_complete(test_callback)
        
        # Simulate completion notification
        result = ImageGenerationResult(
            request_id="test_request",
            success=True,
            image_id="img_123",
            image_path="/path/to/image.png",
            image_base64="base64data",
            metadata={},
            error_message=None,
            processing_time=5.0,
            completed_at=datetime.now()
        )
        
        # Trigger notification
        queue_service._notify_completion(result)
        
        assert callback_called is True
        assert callback_data is not None
        assert callback_data['request_id'] == "test_request"
        assert callback_data['success'] is True
    
    @pytest.mark.asyncio
    async def test_concurrent_request_limit(self, queue_service):
        """Test concurrent request processing limit"""
        queue_service.max_concurrent_requests = 2
        
        # Create multiple requests
        requests = []
        for i in range(5):
            request = ImageGenerationRequest(
                id=f"request_{i}",
                agent_id="test_agent",
                prompt="test",
                priority=QueuePriority.NORMAL,
                created_at=datetime.now(),
                status=QueueStatus.QUEUED
            )
            requests.append(request)
            await queue_service.queue_image_generation(request)
        
        # Mock slow image generation
        async def slow_generation(*args, **kwargs):
            await asyncio.sleep(0.1)
            return ImageGenerationResult(
                request_id=args[0] if args else "test",
                success=True,
                image_id="img_123",
                image_path="/path/to/image.png",
                image_base64="base64data",
                metadata={},
                error_message=None,
                processing_time=0.1,
                completed_at=datetime.now()
            )
        
        with patch.object(queue_service.image_service, 'generate_image', side_effect=slow_generation):
            # Start processing
            queue_service.start_processing()
            
            # Wait a bit
            await asyncio.sleep(0.05)
            
            # Check that only max_concurrent_requests are processing
            processing_count = sum(
                1 for req in queue_service.active_requests.values()
                if req.status == QueueStatus.PROCESSING
            )
            assert processing_count <= queue_service.max_concurrent_requests
            
            # Stop processing
            queue_service.stop_processing()
    
    def test_request_serialization(self, sample_request):
        """Test ImageGenerationRequest serialization"""
        # Test conversion to dict
        data = sample_request.to_dict()
        
        assert data['id'] == sample_request.id
        assert data['agent_id'] == sample_request.agent_id
        assert data['prompt'] == sample_request.prompt
        assert data['status'] == sample_request.status.value
        assert data['priority'] == sample_request.priority.value
        
        # Test JSON serialization
        json_str = json.dumps(data, default=str)
        assert sample_request.id in json_str
    
    def test_result_serialization(self):
        """Test ImageGenerationResult serialization"""
        result = ImageGenerationResult(
            request_id="test_request",
            success=True,
            image_id="img_123",
            image_path="/path/to/image.png",
            image_base64="base64data",
            metadata={"test": "data"},
            error_message=None,
            processing_time=5.2,
            completed_at=datetime.now()
        )
        
        # Test conversion to dict
        data = result.to_dict()
        
        assert data['request_id'] == "test_request"
        assert data['success'] is True
        assert data['image_id'] == "img_123"
        assert data['processing_time'] == 5.2
        
        # Test JSON serialization
        json_str = json.dumps(data, default=str)
        assert "test_request" in json_str
    
    @pytest.mark.asyncio
    async def test_queue_persistence(self, queue_service, sample_request):
        """Test queue state persistence across restarts"""
        # Queue a request
        await queue_service.queue_image_generation(sample_request)
        
        # Save queue state
        queue_service._save_queue_state()
        
        # Create new service instance
        with patch('python_backend.services.image_queue_service.get_image_generation_service'), \
             patch('python_backend.services.image_queue_service.get_websocket_manager'):
            new_service = ImageQueueService()
            
            # Load queue state
            new_service._load_queue_state()
            
            # Check that request was restored
            assert sample_request.id in new_service.active_requests
    
    def test_error_handling_invalid_request(self, queue_service):
        """Test error handling for invalid requests"""
        # Create invalid request (missing required fields)
        invalid_request = ImageGenerationRequest(
            id="",  # Empty ID
            agent_id="",  # Empty agent ID
            prompt="",  # Empty prompt
            priority=QueuePriority.NORMAL,
            created_at=datetime.now(),
            status=QueueStatus.QUEUED
        )
        
        # Should raise validation error
        with pytest.raises(ValueError):
            asyncio.run(queue_service.queue_image_generation(invalid_request))

if __name__ == "__main__":
    pytest.main([__file__])