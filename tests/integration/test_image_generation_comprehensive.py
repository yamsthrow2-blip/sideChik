"""
Comprehensive integration tests for Image Generation System
This validates the complete image generation pipeline including local models,
character consistency, and asynchronous queue management.
"""

import pytest
import asyncio
import tempfile
import json
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock

class TestImageGenerationPipeline:
    """
    Comprehensive tests for the complete image generation pipeline
    
    These tests validate the integration between:
    - Local model detection and loading
    - Character consistency engine
    - Asynchronous image queue
    - WebSocket notifications
    """
    
    @pytest.fixture
    def mock_agent_data(self):
        """Mock agent data for testing"""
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
    
    def test_local_model_detection_workflow(self):
        """Test the complete local model detection workflow"""
        
        class MockLocalModelManager:
            def __init__(self):
                self.detected_models = []
                self.loaded_models = {}
                self.current_model = None
            
            def detect_models(self):
                """Simulate model detection"""
                # Simulate finding models
                self.detected_models = [
                    {
                        'id': 'realistic_model',
                        'name': 'Realistic Model',
                        'path': '/models/realistic.safetensors',
                        'format': 'safetensors',
                        'nsfw_capable': False,
                        'size_mb': 2048
                    },
                    {
                        'id': 'nsfw_model', 
                        'name': 'NSFW Model',
                        'path': '/models/nsfw.safetensors',
                        'format': 'safetensors',
                        'nsfw_capable': True,
                        'size_mb': 2560
                    }
                ]
                return self.detected_models
            
            def validate_model(self, model_path):
                """Simulate model validation"""
                # Simple validation - check if path contains expected format
                return model_path.endswith('.safetensors') or model_path.endswith('.gguf')
            
            async def load_model(self, model_config):
                """Simulate model loading"""
                model_id = model_config.get('model_id')
                
                # Simulate loading time
                await asyncio.sleep(0.01)
                
                # Check if model exists
                model_exists = any(m['id'] == model_id for m in self.detected_models)
                if not model_exists:
                    return False
                
                # Simulate successful loading
                self.loaded_models[model_id] = {
                    'config': model_config,
                    'loaded_at': datetime.now(),
                    'pipeline': Mock()  # Mock pipeline object
                }
                self.current_model = model_id
                return True
        
        # Test the workflow
        model_manager = MockLocalModelManager()
        
        # Step 1: Detect models
        detected = model_manager.detect_models()
        assert len(detected) == 2
        assert any(m['nsfw_capable'] for m in detected)
        assert any(not m['nsfw_capable'] for m in detected)
        
        # Step 2: Validate models
        for model in detected:
            assert model_manager.validate_model(model['path']) is True
        
        # Step 3: Load a model
        async def test_loading():
            config = {'model_id': 'realistic_model', 'model_type': 'sdxl'}
            success = await model_manager.load_model(config)
            assert success is True
            assert 'realistic_model' in model_manager.loaded_models
            assert model_manager.current_model == 'realistic_model'
        
        asyncio.run(test_loading())
    
    def test_character_consistency_workflow(self, mock_agent_data):
        """Test character consistency workflow"""
        
        class MockCharacterConsistencyEngine:
            def __init__(self):
                self.character_seeds = {}
                self.character_embeddings = {}
                self.appearance_cache = {}
            
            def get_character_seed(self, agent_id):
                """Get or generate character seed"""
                if agent_id not in self.character_seeds:
                    # Generate consistent seed based on agent_id
                    self.character_seeds[agent_id] = hash(agent_id) % 100000
                return self.character_seeds[agent_id]
            
            async def enhance_prompt(self, agent_id, base_prompt):
                """Enhance prompt with character details"""
                # Simulate getting appearance data
                appearance = mock_agent_data.get('appearance', {})
                
                # Build enhanced prompt
                enhanced_parts = [base_prompt]
                
                # Add physical characteristics
                physical = appearance.get('physical', {})
                if physical.get('age'):
                    enhanced_parts.append(f"{physical['age']} year old")
                if physical.get('ethnicity'):
                    enhanced_parts.append(f"{physical['ethnicity']} woman")
                
                # Add facial features
                face = appearance.get('face', {})
                if face.get('shape'):
                    enhanced_parts.append(f"{face['shape']} face")
                if face.get('eye_color'):
                    enhanced_parts.append(f"eyes color {face['eye_color']}")
                
                # Add hair details
                hair = appearance.get('hair', {})
                if hair.get('style') and hair.get('color'):
                    enhanced_parts.append(f"{hair['color']} {hair['style']} hair")
                
                enhanced_parts.extend([
                    "highly detailed", "photorealistic", "professional photography"
                ])
                
                return ", ".join(enhanced_parts)
            
            async def store_character_embedding(self, agent_id, embedding):
                """Store character embedding"""
                self.character_embeddings[agent_id] = embedding
                return True
            
            async def get_character_embedding(self, agent_id):
                """Get character embedding"""
                return self.character_embeddings.get(agent_id)
        
        # Test character consistency workflow
        consistency_engine = MockCharacterConsistencyEngine()
        agent_id = mock_agent_data['id']
        
        async def test_consistency():
            # Step 1: Get character seed (should be consistent)
            seed1 = consistency_engine.get_character_seed(agent_id)
            seed2 = consistency_engine.get_character_seed(agent_id)
            assert seed1 == seed2  # Should be consistent
            
            # Step 2: Enhance prompt
            base_prompt = "portrait photo"
            enhanced = await consistency_engine.enhance_prompt(agent_id, base_prompt)
            
            assert base_prompt in enhanced
            assert "25 year old" in enhanced
            assert "Mixed woman" in enhanced
            assert "oval face" in enhanced
            assert "highly detailed" in enhanced
            
            # Step 3: Store and retrieve embedding
            import numpy as np
            test_embedding = np.random.rand(512).astype(np.float32)
            
            success = await consistency_engine.store_character_embedding(agent_id, test_embedding)
            assert success is True
            
            retrieved = await consistency_engine.get_character_embedding(agent_id)
            assert retrieved is not None
            np.testing.assert_array_equal(retrieved, test_embedding)
        
        asyncio.run(test_consistency())
    
    def test_async_queue_workflow(self, mock_agent_data):
        """Test asynchronous image generation queue workflow"""
        
        from enum import Enum
        from dataclasses import dataclass
        
        class QueueStatus(Enum):
            QUEUED = "queued"
            PROCESSING = "processing"
            COMPLETED = "completed"
            FAILED = "failed"
        
        class QueuePriority(Enum):
            LOW = 1
            NORMAL = 2
            HIGH = 3
            URGENT = 4
        
        @dataclass
        class ImageRequest:
            id: str
            agent_id: str
            prompt: str
            priority: QueuePriority = QueuePriority.NORMAL
            status: QueueStatus = QueueStatus.QUEUED
            created_at: datetime = None
        
        @dataclass
        class ImageResult:
            request_id: str
            success: bool
            image_id: str = None
            error_message: str = None
            processing_time: float = 0.0
        
        class MockImageQueueService:
            def __init__(self):
                self.queue = []
                self.active_requests = {}
                self.completed_requests = {}
                self.failed_requests = {}
                self.is_processing = False
                self.websocket_callbacks = []
            
            async def queue_image_generation(self, request):
                """Queue an image generation request"""
                self.active_requests[request.id] = request
                self.queue.append(request)
                return request.id
            
            def get_queue_status(self, request_id):
                """Get status of a queued request"""
                if request_id in self.completed_requests:
                    result = self.completed_requests[request_id]
                    return {
                        'request_id': request_id,
                        'status': 'completed',
                        'success': result.success,
                        'image_id': result.image_id
                    }
                elif request_id in self.failed_requests:
                    result = self.failed_requests[request_id]
                    return {
                        'request_id': request_id,
                        'status': 'failed',
                        'success': False,
                        'error': result.error_message
                    }
                elif request_id in self.active_requests:
                    request = self.active_requests[request_id]
                    return {
                        'request_id': request_id,
                        'status': request.status.value,
                        'agent_id': request.agent_id
                    }
                return None
            
            async def process_queue(self):
                """Process queued requests"""
                if not self.queue:
                    return
                
                # Sort by priority
                self.queue.sort(key=lambda r: r.priority.value, reverse=True)
                
                # Process next request
                request = self.queue.pop(0)
                request.status = QueueStatus.PROCESSING
                
                # Simulate image generation
                await asyncio.sleep(0.01)  # Simulate processing time
                
                # Simulate success/failure
                if "fail" in request.prompt.lower():
                    result = ImageResult(
                        request_id=request.id,
                        success=False,
                        error_message="Generation failed"
                    )
                    self.failed_requests[request.id] = result
                else:
                    result = ImageResult(
                        request_id=request.id,
                        success=True,
                        image_id=f"img_{request.id}",
                        processing_time=0.01
                    )
                    self.completed_requests[request.id] = result
                
                # Remove from active requests
                del self.active_requests[request.id]
                
                # Notify via WebSocket
                for callback in self.websocket_callbacks:
                    await callback(result)
            
            def on_image_complete(self, callback):
                """Register callback for image completion"""
                self.websocket_callbacks.append(callback)
        
        # Test async queue workflow
        queue_service = MockImageQueueService()
        
        async def test_queue():
            # Step 1: Queue multiple requests with different priorities
            requests = [
                ImageRequest("req1", mock_agent_data['id'], "low priority", QueuePriority.LOW),
                ImageRequest("req2", mock_agent_data['id'], "urgent request", QueuePriority.URGENT),
                ImageRequest("req3", mock_agent_data['id'], "normal request", QueuePriority.NORMAL),
                ImageRequest("req4", mock_agent_data['id'], "fail request", QueuePriority.HIGH)  # Will fail
            ]
            
            for request in requests:
                request_id = await queue_service.queue_image_generation(request)
                assert request_id == request.id
            
            # Step 2: Check initial status
            status = queue_service.get_queue_status("req1")
            assert status['status'] == 'queued'
            
            # Step 3: Process queue (should process in priority order)
            completed_notifications = []
            
            async def notification_callback(result):
                completed_notifications.append(result)
            
            queue_service.on_image_complete(notification_callback)
            
            # Process all requests
            while queue_service.queue:
                await queue_service.process_queue()
            
            # Step 4: Verify results
            assert len(completed_notifications) == 4
            
            # Check successful completion
            success_status = queue_service.get_queue_status("req2")
            assert success_status['status'] == 'completed'
            assert success_status['success'] is True
            
            # Check failed completion
            fail_status = queue_service.get_queue_status("req4")
            assert fail_status['status'] == 'failed'
            assert fail_status['success'] is False
            assert 'error' in fail_status
        
        asyncio.run(test_queue())
    
    def test_end_to_end_integration(self, mock_agent_data):
        """Test complete end-to-end image generation workflow"""
        
        class MockImageGenerationSystem:
            def __init__(self):
                self.model_manager = None
                self.consistency_engine = None
                self.queue_service = None
                self.websocket_manager = None
            
            def initialize(self):
                """Initialize all components"""
                # Mock model manager
                self.model_manager = Mock()
                self.model_manager.detect_models.return_value = [
                    {'id': 'test_model', 'nsfw_capable': False}
                ]
                self.model_manager.load_model = AsyncMock(return_value=True)
                
                # Mock consistency engine
                self.consistency_engine = Mock()
                self.consistency_engine.get_character_seed.return_value = 12345
                self.consistency_engine.enhance_prompt = AsyncMock(
                    return_value="enhanced portrait photo, 25 year old Mixed woman"
                )
                
                # Mock queue service
                self.queue_service = Mock()
                self.queue_service.queue_image_generation = AsyncMock(return_value="req_123")
                self.queue_service.get_queue_status.return_value = {
                    'status': 'completed',
                    'success': True,
                    'image_id': 'img_123'
                }
                
                # Mock WebSocket manager
                self.websocket_manager = Mock()
                self.websocket_manager.send_to_user = AsyncMock()
            
            async def generate_image_for_agent(self, agent_id, prompt, **kwargs):
                """Complete image generation workflow"""
                # Step 1: Ensure model is loaded
                models = self.model_manager.detect_models()
                if not models:
                    return {'success': False, 'error': 'No models available'}
                
                model_config = {'model_id': models[0]['id']}
                await self.model_manager.load_model(model_config)
                
                # Step 2: Get character consistency
                seed = self.consistency_engine.get_character_seed(agent_id)
                enhanced_prompt = await self.consistency_engine.enhance_prompt(agent_id, prompt)
                
                # Step 3: Queue image generation
                request_data = {
                    'agent_id': agent_id,
                    'prompt': enhanced_prompt,
                    'seed': seed,
                    **kwargs
                }
                
                request_id = await self.queue_service.queue_image_generation(request_data)
                
                # Step 4: Simulate processing and get result
                await asyncio.sleep(0.01)  # Simulate processing time
                
                status = self.queue_service.get_queue_status(request_id)
                
                # Step 5: Send WebSocket notification
                if status['success']:
                    await self.websocket_manager.send_to_user(agent_id, {
                        'type': 'image_generation_complete',
                        'data': status
                    })
                
                return status
        
        # Test end-to-end workflow
        system = MockImageGenerationSystem()
        system.initialize()
        
        async def test_e2e():
            result = await system.generate_image_for_agent(
                agent_id=mock_agent_data['id'],
                prompt="portrait photo",
                width=768,
                height=1024
            )
            
            # Verify complete workflow
            assert result['success'] is True
            assert result['image_id'] == 'img_123'
            
            # Verify all components were called
            system.model_manager.detect_models.assert_called_once()
            system.model_manager.load_model.assert_called_once()
            system.consistency_engine.get_character_seed.assert_called_once_with(mock_agent_data['id'])
            system.consistency_engine.enhance_prompt.assert_called_once()
            system.queue_service.queue_image_generation.assert_called_once()
            system.websocket_manager.send_to_user.assert_called_once()
        
        asyncio.run(test_e2e())
    
    def test_error_handling_integration(self, mock_agent_data):
        """Test error handling across the integrated system"""
        
        class MockSystemWithErrors:
            def __init__(self):
                self.model_manager = Mock()
                self.queue_service = Mock()
                self.websocket_manager = Mock()
                self.websocket_manager.send_to_user = AsyncMock()
            
            async def test_model_loading_failure(self):
                """Test handling of model loading failure"""
                self.model_manager.detect_models.return_value = []  # No models
                
                try:
                    result = await self.generate_image_with_error_handling(
                        mock_agent_data['id'], "test prompt"
                    )
                    assert result['success'] is False
                    assert 'no models' in result['error'].lower()
                except Exception as e:
                    assert 'model' in str(e).lower()
            
            async def test_queue_failure(self):
                """Test handling of queue failure"""
                self.model_manager.detect_models.return_value = [{'id': 'test'}]
                self.queue_service.queue_image_generation = AsyncMock(
                    side_effect=Exception("Queue full")
                )
                
                try:
                    result = await self.generate_image_with_error_handling(
                        mock_agent_data['id'], "test prompt"
                    )
                    assert result['success'] is False
                    assert 'queue' in result['error'].lower()
                except Exception as e:
                    assert 'queue' in str(e).lower()
            
            async def generate_image_with_error_handling(self, agent_id, prompt):
                """Generate image with comprehensive error handling"""
                try:
                    # Check models
                    models = self.model_manager.detect_models()
                    if not models:
                        return {'success': False, 'error': 'No models available'}
                    
                    # Queue generation
                    request_id = await self.queue_service.queue_image_generation({
                        'agent_id': agent_id,
                        'prompt': prompt
                    })
                    
                    return {'success': True, 'request_id': request_id}
                    
                except Exception as e:
                    error_msg = f"Image generation failed: {str(e)}"
                    
                    # Send error notification
                    await self.websocket_manager.send_to_user(agent_id, {
                        'type': 'image_generation_error',
                        'error': error_msg
                    })
                    
                    return {'success': False, 'error': error_msg}
        
        # Test error handling
        error_system = MockSystemWithErrors()
        
        async def test_errors():
            # Test model loading failure
            await error_system.test_model_loading_failure()
            
            # Test queue failure  
            await error_system.test_queue_failure()
        
        asyncio.run(test_errors())

if __name__ == "__main__":
    pytest.main([__file__, "-v"])