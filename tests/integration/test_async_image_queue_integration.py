"""
Integration tests for Asynchronous Image Queue with Chat Interface
"""

import pytest
import asyncio
import json
import uuid
from datetime import datetime
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from concurrent.futures import ThreadPoolExecutor

# Import modules to test
from python_backend.services.image_queue_service import (
    ImageQueueService,
    ImageGenerationRequest,
    QueueStatus,
    QueuePriority,
    ImageGenerationResult
)
from python_backend.services.websocket_integration_service import WebSocketIntegrationService
from python_backend.services.image_generation_service import ImageGenerationService

class TestAsyncImageQueueIntegration:
    """Integration tests for async image queue with chat interface"""
    
    @pytest.fixture
    def sample_agent_data(self):
        """Sample agent data for testing"""
        return {
            'id': 'test_agent_123',
            'name': 'Test Agent',
            'appearance': {
                'physical': {'age': 25, 'ethnicity': 'Mixed'},
                'face': {'shape': 'oval', 'eye_color': '#8B4513'},
                'hair': {'color': '#8B4513', 'style': 'long wavy'},
                'customization': {'allow_nsfw': False}
            }
        }
    
    @pytest.fixture
    def mock_websocket_manager(self):
        """Mock WebSocket manager for testing"""
        manager = Mock()
        manager.send_to_user = AsyncMock()
        manager.broadcast_to_room = AsyncMock()
        return manager
    
    @pytest.fixture
    def mock_image_service(self):
        """Mock image generation service for testing"""
        service = Mock()
        service.generate_image = AsyncMock()
        return service
    
    @pytest.mark.asyncio
    async def test_queue_and_websocket_integration(self, sample_agent_data, mock_websocket_manager, mock_image_service):
        """Test image queue integration with WebSocket notifications"""
        
        with patch('python_backend.services.image_queue_service.get_image_generation_service', return_value=mock_image_service), \
             patch('python_backend.services.image_queue_service.get_websocket_manager', return_value=mock_websocket_manager):
            
            # Create queue service
            queue_service = ImageQueueService()
            
            # Mock successful image generation
            mock_result = ImageGenerationResult(
                request_id="test_request_123",
                success=True,
                image_id="img_456",
                image_path="/path/to/image.png",
                image_base64="base64_image_data",
                metadata={"test": "data"},
                error_message=None,
                processing_time=5.2,
                completed_at=datetime.now()
            )
            mock_image_service.generate_image.return_value = mock_result
            
            # Create image generation request
            request = ImageGenerationRequest(
                id="test_request_123",
                agent_id=sample_agent_data['id'],
                prompt="portrait photo of a woman",
                width=768,
                height=1024,
                steps=50,
                guidance_scale=7.5,
                nsfw=False,
                use_character_consistency=True,
                priority=QueuePriority.NORMAL,
                created_at=datetime.now(),
                status=QueueStatus.QUEUED
            )
            
            # Queue the request
            request_id = await queue_service.queue_image_generation(request)
            assert request_id == "test_request_123"
            
            # Start processing
            queue_service.start_processing()
            
            # Wait for processing to complete
            await asyncio.sleep(0.1)
            
            # Stop processing
            queue_service.stop_processing()
            
            # Verify image generation was called
            mock_image_service.generate_image.assert_called_once()
            
            # Verify WebSocket notification was sent
            mock_websocket_manager.send_to_user.assert_called()
            
            # Check notification content
            call_args = mock_websocket_manager.send_to_user.call_args
            user_id = call_args[0][0]
            message = call_args[0][1]
            
            assert user_id == sample_agent_data['id']
            assert message['type'] == 'image_generation_complete'
            assert message['data']['request_id'] == "test_request_123"
            assert message['data']['success'] is True
            assert message['data']['image_id'] == "img_456"
    
    @pytest.mark.asyncio
    async def test_chat_interface_image_request_flow(self, sample_agent_data, mock_websocket_manager, mock_image_service):
        """Test complete flow from chat interface image request to completion"""
        
        with patch('python_backend.services.image_queue_service.get_image_generation_service', return_value=mock_image_service), \
             patch('python_backend.services.image_queue_service.get_websocket_manager', return_value=mock_websocket_manager), \
             patch('python_backend.models.database.agent_dao.get_agent', return_value=sample_agent_data):
            
            # Create services
            queue_service = ImageQueueService()
            websocket_service = WebSocketIntegrationService()
            
            # Mock successful image generation
            mock_result = ImageGenerationResult(
                request_id="chat_request_789",
                success=True,
                image_id="img_789",
                image_path="/path/to/chat_image.png",
                image_base64="chat_base64_data",
                metadata={
                    "prompt": "selfie in casual clothes",
                    "agent_id": sample_agent_data['id'],
                    "generated_for_chat": True
                },
                error_message=None,
                processing_time=4.8,
                completed_at=datetime.now()
            )
            mock_image_service.generate_image.return_value = mock_result
            
            # Simulate chat interface requesting image generation
            chat_request_data = {
                "agent_id": sample_agent_data['id'],
                "prompt": "selfie in casual clothes",
                "context": "chat_message",
                "message_id": "msg_123",
                "user_id": "user_456"
            }
            
            # Process chat image request
            request_id = await websocket_service.handle_chat_image_request(chat_request_data)
            
            # Start queue processing
            queue_service.start_processing()
            
            # Wait for processing
            await asyncio.sleep(0.1)
            
            # Stop processing
            queue_service.stop_processing()
            
            # Verify completion notification includes chat context
            mock_websocket_manager.send_to_user.assert_called()
            call_args = mock_websocket_manager.send_to_user.call_args
            message = call_args[0][1]
            
            assert message['type'] == 'chat_image_complete'
            assert message['data']['message_id'] == "msg_123"
            assert message['data']['image_base64'] == "chat_base64_data"
    
    @pytest.mark.asyncio
    async def test_multiple_concurrent_requests(self, sample_agent_data, mock_websocket_manager, mock_image_service):
        """Test handling multiple concurrent image requests"""
        
        with patch('python_backend.services.image_queue_service.get_image_generation_service', return_value=mock_image_service), \
             patch('python_backend.services.image_queue_service.get_websocket_manager', return_value=mock_websocket_manager):
            
            # Create queue service with higher concurrency
            queue_service = ImageQueueService()
            queue_service.max_concurrent_requests = 3
            
            # Mock image generation with delay
            async def mock_generate_with_delay(*args, **kwargs):
                await asyncio.sleep(0.05)  # Simulate processing time
                request_id = kwargs.get('request_id', 'unknown')
                return ImageGenerationResult(
                    request_id=request_id,
                    success=True,
                    image_id=f"img_{request_id}",
                    image_path=f"/path/to/{request_id}.png",
                    image_base64=f"base64_data_{request_id}",
                    metadata={"concurrent_test": True},
                    error_message=None,
                    processing_time=0.05,
                    completed_at=datetime.now()
                )
            
            mock_image_service.generate_image.side_effect = mock_generate_with_delay
            
            # Create multiple requests
            requests = []
            for i in range(5):
                request = ImageGenerationRequest(
                    id=f"concurrent_request_{i}",
                    agent_id=sample_agent_data['id'],
                    prompt=f"test image {i}",
                    priority=QueuePriority.NORMAL,
                    created_at=datetime.now(),
                    status=QueueStatus.QUEUED
                )
                requests.append(request)
                await queue_service.queue_image_generation(request)
            
            # Start processing
            queue_service.start_processing()
            
            # Wait for all to complete
            await asyncio.sleep(0.2)
            
            # Stop processing
            queue_service.stop_processing()
            
            # Verify all requests were processed
            assert len(queue_service.completed_requests) == 5
            
            # Verify WebSocket notifications were sent for all
            assert mock_websocket_manager.send_to_user.call_count == 5
    
    @pytest.mark.asyncio
    async def test_priority_queue_with_chat_integration(self, sample_agent_data, mock_websocket_manager, mock_image_service):
        """Test priority queue handling with chat integration"""
        
        with patch('python_backend.services.image_queue_service.get_image_generation_service', return_value=mock_image_service), \
             patch('python_backend.services.image_queue_service.get_websocket_manager', return_value=mock_websocket_manager):
            
            queue_service = ImageQueueService()
            
            # Mock image generation
            processed_order = []
            
            async def mock_generate_track_order(*args, **kwargs):
                request_id = kwargs.get('request_id', args[0] if args else 'unknown')
                processed_order.append(request_id)
                return ImageGenerationResult(
                    request_id=request_id,
                    success=True,
                    image_id=f"img_{request_id}",
                    image_path=f"/path/{request_id}.png",
                    image_base64=f"data_{request_id}",
                    metadata={},
                    error_message=None,
                    processing_time=0.01,
                    completed_at=datetime.now()
                )
            
            mock_image_service.generate_image.side_effect = mock_generate_track_order
            
            # Create requests with different priorities
            low_request = ImageGenerationRequest(
                id="low_priority",
                agent_id=sample_agent_data['id'],
                prompt="low priority image",
                priority=QueuePriority.LOW,
                created_at=datetime.now(),
                status=QueueStatus.QUEUED
            )
            
            urgent_request = ImageGenerationRequest(
                id="urgent_priority",
                agent_id=sample_agent_data['id'],
                prompt="urgent image",
                priority=QueuePriority.URGENT,
                created_at=datetime.now(),
                status=QueueStatus.QUEUED
            )
            
            normal_request = ImageGenerationRequest(
                id="normal_priority",
                agent_id=sample_agent_data['id'],
                prompt="normal image",
                priority=QueuePriority.NORMAL,
                created_at=datetime.now(),
                status=QueueStatus.QUEUED
            )
            
            # Queue in reverse priority order
            await queue_service.queue_image_generation(low_request)
            await queue_service.queue_image_generation(normal_request)
            await queue_service.queue_image_generation(urgent_request)
            
            # Process queue
            queue_service.start_processing()
            await asyncio.sleep(0.1)
            queue_service.stop_processing()
            
            # Verify processing order (urgent first, then normal, then low)
            assert processed_order[0] == "urgent_priority"
            assert processed_order[1] == "normal_priority"
            assert processed_order[2] == "low_priority"
    
    @pytest.mark.asyncio
    async def test_error_handling_with_websocket_notification(self, sample_agent_data, mock_websocket_manager, mock_image_service):
        """Test error handling with WebSocket error notifications"""
        
        with patch('python_backend.services.image_queue_service.get_image_generation_service', return_value=mock_image_service), \
             patch('python_backend.services.image_queue_service.get_websocket_manager', return_value=mock_websocket_manager):
            
            queue_service = ImageQueueService()
            
            # Mock failed image generation
            mock_result = ImageGenerationResult(
                request_id="failed_request",
                success=False,
                image_id=None,
                image_path=None,
                image_base64=None,
                metadata=None,
                error_message="Model loading failed",
                processing_time=1.0,
                completed_at=datetime.now()
            )
            mock_image_service.generate_image.return_value = mock_result
            
            # Create request
            request = ImageGenerationRequest(
                id="failed_request",
                agent_id=sample_agent_data['id'],
                prompt="test image",
                priority=QueuePriority.NORMAL,
                created_at=datetime.now(),
                status=QueueStatus.QUEUED
            )
            
            # Queue and process
            await queue_service.queue_image_generation(request)
            queue_service.start_processing()
            await asyncio.sleep(0.1)
            queue_service.stop_processing()
            
            # Verify error notification was sent
            mock_websocket_manager.send_to_user.assert_called()
            call_args = mock_websocket_manager.send_to_user.call_args
            message = call_args[0][1]
            
            assert message['type'] == 'image_generation_error'
            assert message['data']['request_id'] == "failed_request"
            assert message['data']['success'] is False
            assert "Model loading failed" in message['data']['error_message']
    
    @pytest.mark.asyncio
    async def test_queue_status_updates_via_websocket(self, sample_agent_data, mock_websocket_manager, mock_image_service):
        """Test queue status updates sent via WebSocket"""
        
        with patch('python_backend.services.image_queue_service.get_image_generation_service', return_value=mock_image_service), \
             patch('python_backend.services.image_queue_service.get_websocket_manager', return_value=mock_websocket_manager):
            
            queue_service = ImageQueueService()
            
            # Mock slow image generation to capture status updates
            async def slow_generation(*args, **kwargs):
                # Send processing status update
                await queue_service._send_status_update("test_request", QueueStatus.PROCESSING)
                await asyncio.sleep(0.05)
                
                return ImageGenerationResult(
                    request_id="test_request",
                    success=True,
                    image_id="img_test",
                    image_path="/path/test.png",
                    image_base64="test_data",
                    metadata={},
                    error_message=None,
                    processing_time=0.05,
                    completed_at=datetime.now()
                )
            
            mock_image_service.generate_image.side_effect = slow_generation
            
            # Create request
            request = ImageGenerationRequest(
                id="test_request",
                agent_id=sample_agent_data['id'],
                prompt="test image",
                priority=QueuePriority.NORMAL,
                created_at=datetime.now(),
                status=QueueStatus.QUEUED
            )
            
            # Queue and process
            await queue_service.queue_image_generation(request)
            queue_service.start_processing()
            await asyncio.sleep(0.1)
            queue_service.stop_processing()
            
            # Verify multiple status updates were sent
            assert mock_websocket_manager.send_to_user.call_count >= 2
            
            # Check for processing status update
            calls = mock_websocket_manager.send_to_user.call_args_list
            processing_call = next(
                (call for call in calls 
                 if call[0][1]['type'] == 'image_generation_status' 
                 and call[0][1]['data']['status'] == 'processing'), 
                None
            )
            assert processing_call is not None
    
    @pytest.mark.asyncio
    async def test_chat_responsiveness_during_image_generation(self, sample_agent_data, mock_websocket_manager, mock_image_service):
        """Test that chat remains responsive during image generation"""
        
        with patch('python_backend.services.image_queue_service.get_image_generation_service', return_value=mock_image_service), \
             patch('python_backend.services.image_queue_service.get_websocket_manager', return_value=mock_websocket_manager):
            
            queue_service = ImageQueueService()
            
            # Mock very slow image generation
            async def very_slow_generation(*args, **kwargs):
                await asyncio.sleep(0.2)  # Simulate long processing
                return ImageGenerationResult(
                    request_id="slow_request",
                    success=True,
                    image_id="img_slow",
                    image_path="/path/slow.png",
                    image_base64="slow_data",
                    metadata={},
                    error_message=None,
                    processing_time=0.2,
                    completed_at=datetime.now()
                )
            
            mock_image_service.generate_image.side_effect = very_slow_generation
            
            # Create and queue image request
            request = ImageGenerationRequest(
                id="slow_request",
                agent_id=sample_agent_data['id'],
                prompt="slow image",
                priority=QueuePriority.NORMAL,
                created_at=datetime.now(),
                status=QueueStatus.QUEUED
            )
            
            await queue_service.queue_image_generation(request)
            queue_service.start_processing()
            
            # Simulate chat operations during image generation
            chat_operations_completed = 0
            
            async def simulate_chat_operations():
                nonlocal chat_operations_completed
                for i in range(10):
                    await asyncio.sleep(0.01)  # Simulate chat message processing
                    chat_operations_completed += 1
            
            # Run chat operations concurrently with image generation
            await asyncio.gather(
                simulate_chat_operations(),
                asyncio.sleep(0.25)  # Wait for image generation to complete
            )
            
            queue_service.stop_processing()
            
            # Verify chat operations completed (proving non-blocking behavior)
            assert chat_operations_completed == 10
            
            # Verify image generation also completed
            assert "slow_request" in queue_service.completed_requests
    
    @pytest.mark.asyncio
    async def test_queue_persistence_across_restarts(self, sample_agent_data, mock_websocket_manager, mock_image_service):
        """Test queue persistence across service restarts"""
        
        with patch('python_backend.services.image_queue_service.get_image_generation_service', return_value=mock_image_service), \
             patch('python_backend.services.image_queue_service.get_websocket_manager', return_value=mock_websocket_manager):
            
            # Create first queue service instance
            queue_service1 = ImageQueueService()
            
            # Add requests
            request1 = ImageGenerationRequest(
                id="persistent_request_1",
                agent_id=sample_agent_data['id'],
                prompt="persistent image 1",
                priority=QueuePriority.NORMAL,
                created_at=datetime.now(),
                status=QueueStatus.QUEUED
            )
            
            request2 = ImageGenerationRequest(
                id="persistent_request_2",
                agent_id=sample_agent_data['id'],
                prompt="persistent image 2",
                priority=QueuePriority.HIGH,
                created_at=datetime.now(),
                status=QueueStatus.QUEUED
            )
            
            await queue_service1.queue_image_generation(request1)
            await queue_service1.queue_image_generation(request2)
            
            # Save state
            queue_service1._save_queue_state()
            
            # Create new queue service instance (simulating restart)
            queue_service2 = ImageQueueService()
            
            # Load state
            queue_service2._load_queue_state()
            
            # Verify requests were restored
            assert "persistent_request_1" in queue_service2.active_requests
            assert "persistent_request_2" in queue_service2.active_requests
            
            # Verify priority is maintained
            status1 = queue_service2.get_queue_status("persistent_request_1")
            status2 = queue_service2.get_queue_status("persistent_request_2")
            
            assert status1 is not None
            assert status2 is not None
            assert status2['priority'] == QueuePriority.HIGH.value

if __name__ == "__main__":
    pytest.main([__file__])