"""
Unit tests for Local Model Manager
"""

import pytest
import os
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

# Add python-backend to path
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "python-backend"))

# Import the module to test
try:
    from services.local_model_manager import LocalModelManager
    from services.image_generation_service import ImageGenerationService
except ImportError:
    # Fallback for different import structure
    import services.local_model_manager as lmm
    LocalModelManager = lmm.LocalModelManager

class TestLocalModelManager:
    """Test cases for Local Model Manager"""
    
    @pytest.fixture
    def temp_models_dir(self):
        """Create a temporary models directory for testing"""
        temp_dir = tempfile.mkdtemp()
        models_dir = Path(temp_dir) / "models" / "imgModel"
        models_dir.mkdir(parents=True, exist_ok=True)
        
        yield models_dir
        
        # Cleanup
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def manager(self, temp_models_dir):
        """Create a test instance of LocalModelManager"""
        with patch('python_backend.services.local_model_manager.Path') as mock_path:
            mock_path.return_value = temp_models_dir
            manager = LocalModelManager(models_directory=str(temp_models_dir))
            return manager
    
    @pytest.fixture
    def sample_safetensors_file(self, temp_models_dir):
        """Create a sample .safetensors file for testing"""
        file_path = temp_models_dir / "test_model.safetensors"
        
        # Create a minimal safetensors file structure
        with open(file_path, 'wb') as f:
            # Write minimal safetensors header
            header = b'{"test": {"dtype": "F32", "shape": [1], "data_offsets": [0, 4]}}'
            header_size = len(header)
            f.write(header_size.to_bytes(8, 'little'))
            f.write(header)
            f.write(b'\x00\x00\x00\x00')  # 4 bytes of data
        
        return file_path
    
    @pytest.fixture
    def sample_gguf_file(self, temp_models_dir):
        """Create a sample .gguf file for testing"""
        file_path = temp_models_dir / "test_model.gguf"
        
        # Create a minimal GGUF file structure
        with open(file_path, 'wb') as f:
            f.write(b'GGUF')  # Magic number
            f.write(b'\x03\x00\x00\x00')  # Version
            f.write(b'\x00\x00\x00\x00\x00\x00\x00\x00')  # Tensor count
            f.write(b'\x00\x00\x00\x00\x00\x00\x00\x00')  # KV count
        
        return file_path
    
    def test_initialization(self, temp_models_dir):
        """Test LocalModelManager initialization"""
        manager = LocalModelManager(models_directory=str(temp_models_dir))
        
        assert manager.models_directory == Path(temp_models_dir)
        assert isinstance(manager.detected_models, dict)
        assert isinstance(manager.loaded_models, dict)
        assert manager.current_model is None
    
    def test_detect_models_empty_directory(self, manager):
        """Test model detection in empty directory"""
        models = manager.detect_models()
        
        assert isinstance(models, list)
        assert len(models) == 0
    
    def test_detect_models_with_safetensors(self, manager, sample_safetensors_file):
        """Test model detection with .safetensors files"""
        models = manager.detect_models()
        
        assert len(models) == 1
        model = models[0]
        assert isinstance(model, ModelInfo)
        assert model.name == "test_model"
        assert model.format == "safetensors"
        assert model.file_path == str(sample_safetensors_file)
    
    def test_detect_models_with_gguf(self, manager, sample_gguf_file):
        """Test model detection with .gguf files"""
        models = manager.detect_models()
        
        assert len(models) == 1
        model = models[0]
        assert isinstance(model, ModelInfo)
        assert model.name == "test_model"
        assert model.format == "gguf"
        assert model.file_path == str(sample_gguf_file)
    
    def test_detect_models_mixed_formats(self, manager, sample_safetensors_file, sample_gguf_file):
        """Test model detection with mixed file formats"""
        models = manager.detect_models()
        
        assert len(models) == 2
        formats = [model.format for model in models]
        assert "safetensors" in formats
        assert "gguf" in formats
    
    def test_validate_model_safetensors_valid(self, manager, sample_safetensors_file):
        """Test validation of valid .safetensors file"""
        with patch('python_backend.services.local_model_manager.SAFETENSORS_AVAILABLE', True):
            is_valid = manager.validate_model(str(sample_safetensors_file))
            assert is_valid is True
    
    def test_validate_model_safetensors_invalid(self, manager, temp_models_dir):
        """Test validation of invalid .safetensors file"""
        invalid_file = temp_models_dir / "invalid.safetensors"
        with open(invalid_file, 'wb') as f:
            f.write(b'invalid content')
        
        with patch('python_backend.services.local_model_manager.SAFETENSORS_AVAILABLE', True):
            is_valid = manager.validate_model(str(invalid_file))
            assert is_valid is False
    
    def test_validate_model_gguf_valid(self, manager, sample_gguf_file):
        """Test validation of valid .gguf file"""
        is_valid = manager.validate_model(str(sample_gguf_file))
        assert is_valid is True
    
    def test_validate_model_gguf_invalid(self, manager, temp_models_dir):
        """Test validation of invalid .gguf file"""
        invalid_file = temp_models_dir / "invalid.gguf"
        with open(invalid_file, 'wb') as f:
            f.write(b'invalid content')
        
        is_valid = manager.validate_model(str(invalid_file))
        assert is_valid is False
    
    def test_validate_model_nonexistent_file(self, manager):
        """Test validation of nonexistent file"""
        is_valid = manager.validate_model("nonexistent.safetensors")
        assert is_valid is False
    
    @pytest.mark.asyncio
    async def test_load_model_safetensors_success(self, manager, sample_safetensors_file):
        """Test successful loading of .safetensors model"""
        with patch('python_backend.services.local_model_manager.DIFFUSERS_AVAILABLE', True), \
             patch('python_backend.services.local_model_manager.StableDiffusionXLPipeline') as mock_pipeline:
            
            mock_pipeline.from_single_file.return_value = Mock()
            
            config = ModelConfig(
                model_id="test_model",
                model_path=str(sample_safetensors_file),
                model_type="sdxl",
                nsfw_capable=False,
                style="realistic"
            )
            
            success = await manager.load_model(config)
            
            assert success is True
            assert "test_model" in manager.loaded_models
            assert manager.current_model == "test_model"
    
    @pytest.mark.asyncio
    async def test_load_model_safetensors_failure(self, manager, sample_safetensors_file):
        """Test failed loading of .safetensors model"""
        with patch('python_backend.services.local_model_manager.DIFFUSERS_AVAILABLE', True), \
             patch('python_backend.services.local_model_manager.StableDiffusionXLPipeline') as mock_pipeline:
            
            mock_pipeline.from_single_file.side_effect = Exception("Loading failed")
            
            config = ModelConfig(
                model_id="test_model",
                model_path=str(sample_safetensors_file),
                model_type="sdxl",
                nsfw_capable=False,
                style="realistic"
            )
            
            success = await manager.load_model(config)
            
            assert success is False
            assert "test_model" not in manager.loaded_models
    
    @pytest.mark.asyncio
    async def test_load_model_gguf_success(self, manager, sample_gguf_file):
        """Test successful loading of .gguf model"""
        with patch('python_backend.services.local_model_manager.DIFFUSERS_AVAILABLE', True):
            
            config = ModelConfig(
                model_id="test_model",
                model_path=str(sample_gguf_file),
                model_type="gguf",
                nsfw_capable=False,
                style="realistic"
            )
            
            # Mock GGUF loading (simplified for testing)
            with patch.object(manager, '_load_gguf_model', return_value=Mock()) as mock_load:
                success = await manager.load_model(config)
                
                assert success is True
                assert "test_model" in manager.loaded_models
                mock_load.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_unload_model_success(self, manager):
        """Test successful model unloading"""
        # Pre-populate with a loaded model
        mock_pipeline = Mock()
        manager.loaded_models["test_model"] = {
            'pipeline': mock_pipeline,
            'config': Mock(),
            'loaded_at': datetime.now()
        }
        manager.current_model = "test_model"
        
        success = await manager.unload_model("test_model")
        
        assert success is True
        assert "test_model" not in manager.loaded_models
        assert manager.current_model is None
    
    @pytest.mark.asyncio
    async def test_unload_model_nonexistent(self, manager):
        """Test unloading nonexistent model"""
        success = await manager.unload_model("nonexistent_model")
        assert success is False
    
    def test_get_loaded_models_empty(self, manager):
        """Test getting loaded models when none are loaded"""
        models = manager.get_loaded_models()
        assert isinstance(models, list)
        assert len(models) == 0
    
    def test_get_loaded_models_with_models(self, manager):
        """Test getting loaded models when models are loaded"""
        # Pre-populate with loaded models
        manager.loaded_models["model1"] = {
            'pipeline': Mock(),
            'config': ModelConfig("model1", "/path1", "sdxl", False, "realistic"),
            'loaded_at': datetime.now()
        }
        manager.loaded_models["model2"] = {
            'pipeline': Mock(),
            'config': ModelConfig("model2", "/path2", "sd15", True, "anime"),
            'loaded_at': datetime.now()
        }
        
        models = manager.get_loaded_models()
        
        assert len(models) == 2
        model_ids = [model.id for model in models]
        assert "model1" in model_ids
        assert "model2" in model_ids
    
    def test_get_model_info_existing(self, manager, sample_safetensors_file):
        """Test getting model info for existing model"""
        # Detect models first
        manager.detect_models()
        
        info = manager.get_model_info("test_model")
        
        assert info is not None
        assert info.name == "test_model"
        assert info.format == "safetensors"
    
    def test_get_model_info_nonexistent(self, manager):
        """Test getting model info for nonexistent model"""
        info = manager.get_model_info("nonexistent_model")
        assert info is None
    
    def test_get_model_config_default_safetensors(self, manager):
        """Test getting default model config for .safetensors"""
        config = manager._get_model_config("test_model.safetensors", "/path/test_model.safetensors")
        
        assert config.model_id == "test_model"
        assert config.model_type == "sdxl"
        assert config.nsfw_capable is False
        assert config.style == "realistic"
    
    def test_get_model_config_default_gguf(self, manager):
        """Test getting default model config for .gguf"""
        config = manager._get_model_config("test_model.gguf", "/path/test_model.gguf")
        
        assert config.model_id == "test_model"
        assert config.model_type == "gguf"
        assert config.nsfw_capable is False
        assert config.style == "realistic"
    
    def test_get_model_config_nsfw_detection(self, manager):
        """Test NSFW model detection from filename"""
        nsfw_names = [
            "nsfw_model.safetensors",
            "adult_model.safetensors", 
            "xxx_model.safetensors",
            "ArtfulNSFWV2Flux.safetensors"
        ]
        
        for name in nsfw_names:
            config = manager._get_model_config(name, f"/path/{name}")
            assert config.nsfw_capable is True, f"Failed to detect NSFW for {name}"
    
    def test_calculate_file_hash(self, manager, sample_safetensors_file):
        """Test file hash calculation"""
        hash1 = manager._calculate_file_hash(str(sample_safetensors_file))
        hash2 = manager._calculate_file_hash(str(sample_safetensors_file))
        
        assert hash1 == hash2
        assert isinstance(hash1, str)
        assert len(hash1) == 64  # SHA256 hex length
    
    def test_get_memory_requirements_safetensors(self, manager):
        """Test memory requirements calculation for .safetensors"""
        requirements = manager._get_memory_requirements("sdxl", "safetensors")
        
        assert isinstance(requirements, int)
        assert requirements > 0
        assert requirements >= 6 * 1024 * 1024 * 1024  # At least 6GB for SDXL
    
    def test_get_memory_requirements_gguf(self, manager):
        """Test memory requirements calculation for .gguf"""
        requirements = manager._get_memory_requirements("gguf", "gguf")
        
        assert isinstance(requirements, int)
        assert requirements > 0
        assert requirements >= 4 * 1024 * 1024 * 1024  # At least 4GB for GGUF
    
    def test_check_system_requirements_sufficient(self, manager):
        """Test system requirements check with sufficient resources"""
        with patch('psutil.virtual_memory') as mock_memory:
            mock_memory.return_value.available = 16 * 1024 * 1024 * 1024  # 16GB
            
            can_load = manager._check_system_requirements(8 * 1024 * 1024 * 1024)  # 8GB required
            assert can_load is True
    
    def test_check_system_requirements_insufficient(self, manager):
        """Test system requirements check with insufficient resources"""
        with patch('psutil.virtual_memory') as mock_memory:
            mock_memory.return_value.available = 4 * 1024 * 1024 * 1024  # 4GB
            
            can_load = manager._check_system_requirements(8 * 1024 * 1024 * 1024)  # 8GB required
            assert can_load is False
    
    def test_cleanup_old_models(self, manager):
        """Test cleanup of old loaded models"""
        from datetime import timedelta
        
        # Add old and new models
        old_time = datetime.now() - timedelta(hours=2)
        new_time = datetime.now()
        
        manager.loaded_models["old_model"] = {
            'pipeline': Mock(),
            'config': Mock(),
            'loaded_at': old_time
        }
        manager.loaded_models["new_model"] = {
            'pipeline': Mock(),
            'config': Mock(),
            'loaded_at': new_time
        }
        
        # Cleanup models older than 1 hour
        cleaned = manager._cleanup_old_models(max_age_hours=1)
        
        assert cleaned == 1
        assert "old_model" not in manager.loaded_models
        assert "new_model" in manager.loaded_models
    
    def test_model_info_serialization(self):
        """Test ModelInfo serialization"""
        model_info = ModelInfo(
            id="test_model",
            name="Test Model",
            file_path="/path/test.safetensors",
            format="safetensors",
            size_mb=1024,
            hash="abc123",
            nsfw_capable=True,
            style="anime",
            model_type="sdxl"
        )
        
        # Test conversion to dict
        data = asdict(model_info)
        assert data['id'] == "test_model"
        assert data['nsfw_capable'] is True
        
        # Test JSON serialization
        json_str = json.dumps(data)
        assert "test_model" in json_str
    
    def test_model_config_validation(self):
        """Test ModelConfig validation"""
        # Valid config
        config = ModelConfig(
            model_id="test",
            model_path="/path/test.safetensors",
            model_type="sdxl",
            nsfw_capable=False,
            style="realistic"
        )
        
        assert config.model_id == "test"
        assert config.model_type == "sdxl"
        
        # Test validation of model_type
        with pytest.raises(ValueError):
            ModelConfig(
                model_id="test",
                model_path="/path/test.safetensors",
                model_type="invalid_type",
                nsfw_capable=False,
                style="realistic"
            )

if __name__ == "__main__":
    pytest.main([__file__])