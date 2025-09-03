"""
Pytest configuration and shared fixtures for Image Generation Fixes tests
"""

import pytest
import asyncio
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch
from datetime import datetime
import sys
import os

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Test markers
pytest_plugins = []

def pytest_configure(config):
    """Configure pytest with custom markers"""
    config.addinivalue_line(
        "markers", "unit: Unit tests for individual components"
    )
    config.addinivalue_line(
        "markers", "integration: Integration tests for component interactions"
    )
    config.addinivalue_line(
        "markers", "requires_models: Tests that require AI models to be loaded"
    )
    config.addinivalue_line(
        "markers", "requires_gpu: Tests that require GPU acceleration"
    )
    config.addinivalue_line(
        "markers", "slow: Tests that take a long time to run"
    )

@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture
def temp_directory():
    """Create a temporary directory for testing"""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    shutil.rmtree(temp_dir)

@pytest.fixture
def mock_database():
    """Mock database connection for testing"""
    with patch('python_backend.models.database.get_db_manager') as mock_db:
        mock_conn = Mock()
        mock_conn.__enter__.return_value.execute = Mock()
        mock_conn.__enter__.return_value.commit = Mock()
        mock_conn.__enter__.return_value.fetchone = Mock(return_value=None)
        mock_conn.__enter__.return_value.fetchall = Mock(return_value=[])
        mock_db.return_value.get_connection.return_value = mock_conn
        yield mock_db

@pytest.fixture
def sample_agent_appearance():
    """Sample agent appearance data for testing"""
    return {
        'physical': {
            'age': 25,
            'ethnicity': 'Mixed',
            'height': 165
        },
        'face': {
            'shape': 'oval',
            'skin_tone': '#F5DEB3',
            'eye_color': '#8B4513',
            'eye_shape': 'almond',
            'nose_shape': 'straight',
            'lip_color': '#CD5C5C',
            'lip_shape': 'full'
        },
        'hair': {
            'color': '#8B4513',
            'style': 'long wavy',
            'length': 'long',
            'texture': 'wavy'
        },
        'body': {
            'bust_size': 'C',
            'body_type': 'curvy'
        },
        'clothing': {
            'style': 'casual chic',
            'current_outfit': {
                'top': 'blouse',
                'bottom': 'jeans'
            }
        },
        'customization': {
            'allow_nsfw': False,
            'clothing_visible': True
        }
    }

@pytest.fixture
def sample_agent_data(sample_agent_appearance):
    """Complete sample agent data for testing"""
    return {
        'id': 'test_agent_123',
        'name': 'Test Agent',
        'appearance': sample_agent_appearance,
        'personality': {
            'openness': 0.8,
            'conscientiousness': 0.7,
            'extraversion': 0.6,
            'agreeableness': 0.9,
            'neuroticism': 0.3
        },
        'created_at': datetime.now(),
        'updated_at': datetime.now()
    }

@pytest.fixture
def mock_safetensors_file(temp_directory):
    """Create a mock .safetensors file for testing"""
    file_path = temp_directory / "test_model.safetensors"
    
    # Create a minimal safetensors file structure
    with open(file_path, 'wb') as f:
        # Write minimal safetensors header
        header = b'{"test_tensor": {"dtype": "F32", "shape": [1], "data_offsets": [0, 4]}}'
        header_size = len(header)
        f.write(header_size.to_bytes(8, 'little'))
        f.write(header)
        f.write(b'\x00\x00\x00\x00')  # 4 bytes of data
    
    return file_path

@pytest.fixture
def mock_gguf_file(temp_directory):
    """Create a mock .gguf file for testing"""
    file_path = temp_directory / "test_model.gguf"
    
    # Create a minimal GGUF file structure
    with open(file_path, 'wb') as f:
        f.write(b'GGUF')  # Magic number
        f.write(b'\x03\x00\x00\x00')  # Version
        f.write(b'\x00\x00\x00\x00\x00\x00\x00\x00')  # Tensor count
        f.write(b'\x00\x00\x00\x00\x00\x00\x00\x00')  # KV count
    
    return file_path

@pytest.fixture
def mock_image_generation_service():
    """Mock image generation service for testing"""
    with patch('python_backend.services.image_generation_service.ImageGenerationService') as mock_service:
        mock_instance = Mock()
        mock_instance.generate_image = Mock()
        mock_instance.load_local_model = Mock()
        mock_instance.get_available_models = Mock(return_value=[])
        mock_service.return_value = mock_instance
        yield mock_instance

@pytest.fixture
def mock_websocket_manager():
    """Mock WebSocket manager for testing"""
    with patch('python_backend.services.websocket_integration_service.WebSocketManager') as mock_manager:
        mock_instance = Mock()
        mock_instance.send_to_user = Mock()
        mock_instance.broadcast_to_room = Mock()
        mock_instance.emit = Mock()
        mock_manager.return_value = mock_instance
        yield mock_instance

@pytest.fixture
def mock_character_consistency_engine():
    """Mock character consistency engine for testing"""
    with patch('python_backend.services.character_consistency_engine.CharacterConsistencyEngine') as mock_engine:
        mock_instance = Mock()
        mock_instance.get_character_seed = Mock(return_value=12345)
        mock_instance.enhance_prompt = Mock()
        mock_instance.store_character_embedding = Mock()
        mock_instance.get_character_embedding = Mock(return_value=None)
        mock_engine.return_value = mock_instance
        yield mock_instance

@pytest.fixture
def mock_local_model_manager():
    """Mock local model manager for testing"""
    with patch('python_backend.services.local_model_manager.LocalModelManager') as mock_manager:
        mock_instance = Mock()
        mock_instance.detect_models = Mock(return_value=[])
        mock_instance.load_model = Mock()
        mock_instance.unload_model = Mock()
        mock_instance.get_loaded_models = Mock(return_value=[])
        mock_instance.validate_model = Mock(return_value=True)
        mock_manager.return_value = mock_instance
        yield mock_instance

@pytest.fixture(autouse=True)
def mock_external_dependencies():
    """Automatically mock external dependencies that might not be available"""
    # Only mock dependencies that are actually available
    patches = []
    
    try:
        import torch
        patches.append(patch('torch.cuda.is_available', return_value=False))
    except ImportError:
        pass
    
    try:
        import psutil
        mock_memory = Mock()
        mock_memory.available = 16 * 1024 * 1024 * 1024  # 16GB
        mock_memory.total = 32 * 1024 * 1024 * 1024  # 32GB
        patches.append(patch('psutil.virtual_memory', return_value=mock_memory))
    except ImportError:
        pass
    
    # Start all patches
    started_patches = []
    for p in patches:
        started_patches.append(p.start())
    
    yield
    
    # Stop all patches
    for p in patches:
        p.stop()

@pytest.fixture
def disable_logging():
    """Disable logging during tests to reduce noise"""
    import logging
    logging.disable(logging.CRITICAL)
    yield
    logging.disable(logging.NOTSET)

# Test data fixtures
@pytest.fixture
def sample_image_generation_request():
    """Sample image generation request for testing"""
    from python_backend.services.image_queue_service import ImageGenerationRequest, QueuePriority, QueueStatus
    from datetime import datetime
    import uuid
    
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

@pytest.fixture
def sample_image_generation_result():
    """Sample image generation result for testing"""
    from python_backend.services.image_queue_service import ImageGenerationResult
    from datetime import datetime
    
    return ImageGenerationResult(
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

# Async test helpers
@pytest.fixture
def async_mock():
    """Create an async mock for testing"""
    from unittest.mock import AsyncMock
    return AsyncMock()

# Performance testing fixtures
@pytest.fixture
def performance_timer():
    """Timer fixture for performance testing"""
    import time
    
    class Timer:
        def __init__(self):
            self.start_time = None
            self.end_time = None
        
        def start(self):
            self.start_time = time.time()
        
        def stop(self):
            self.end_time = time.time()
        
        @property
        def elapsed(self):
            if self.start_time and self.end_time:
                return self.end_time - self.start_time
            return None
    
    return Timer()

# Cleanup fixtures
@pytest.fixture(autouse=True)
def cleanup_test_files():
    """Automatically cleanup test files after each test"""
    yield
    
    # Clean up any test files that might have been created
    test_patterns = [
        "test_*.png",
        "test_*.jpg", 
        "test_*.safetensors",
        "test_*.gguf",
        "*.tmp"
    ]
    
    import glob
    for pattern in test_patterns:
        for file_path in glob.glob(pattern):
            try:
                os.remove(file_path)
            except (OSError, FileNotFoundError):
                pass  # Ignore cleanup errors

# Skip conditions
def pytest_runtest_setup(item):
    """Setup function to handle test skipping based on markers"""
    
    # Skip GPU tests if no GPU available
    if item.get_closest_marker("requires_gpu"):
        try:
            import torch
            if not torch.cuda.is_available():
                pytest.skip("GPU not available")
        except ImportError:
            pytest.skip("PyTorch not available")
    
    # Skip model tests if models not available
    if item.get_closest_marker("requires_models"):
        models_dir = Path("models/imgModel")
        if not models_dir.exists() or not any(models_dir.glob("*.safetensors")):
            pytest.skip("Local models not available")

# Custom assertions
def assert_valid_image_result(result):
    """Custom assertion for validating image generation results"""
    assert isinstance(result, dict)
    assert 'success' in result
    assert 'image_id' in result
    assert 'metadata' in result
    
    if result['success']:
        assert result['image_id'] is not None
        assert 'image_base64' in result or 'image_path' in result
    else:
        assert 'error' in result

def assert_valid_queue_status(status):
    """Custom assertion for validating queue status"""
    assert isinstance(status, dict)
    assert 'request_id' in status
    assert 'status' in status
    assert 'created_at' in status
    
    valid_statuses = ['queued', 'processing', 'completed', 'failed', 'cancelled']
    assert status['status'] in valid_statuses

# Add custom assertions to pytest namespace
pytest.assert_valid_image_result = assert_valid_image_result
pytest.assert_valid_queue_status = assert_valid_queue_status