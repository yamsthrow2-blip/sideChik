"""
Integration tests for Local Model Manager with Image Generation Service
"""

import pytest
import asyncio
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime

# Import modules to test
from python_backend.services.local_model_manager import LocalModelManager, ModelConfig
from python_backend.services.image_generation_service import ImageGenerationService

class TestLocalModelIntegration:
    """Integration tests for local model loading and image generation"""
    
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
    def sample_safetensors_file(self, temp_models_dir):
        """Create a sample .safetensors file for testing"""
        file_path = temp_models_dir / "ArtfulNSFWV2Flux.safetensors"
        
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
    def sample_agent_data(self):
        """Sample agent data for testing"""
        return {
            'id': 'test_agent_123',
            'name': 'Test Agent',
            'appearance': {
                'physical': {
                    'age': 25,
                    'ethnicity': 'Mixed',
                    'height': 165
                },
                'face': {
                    'shape': 'oval',
                    'skin_tone': '#F5DEB3',
                    'eye_color': '#8B4513',
                    'eye_shape': 'almond'
                },
                'hair': {
                    'color': '#8B4513',
                    'style': 'long wavy',
                    'length': 'long'
                },
                'body': {
                    'bust_size': 'C',
                    'body_type': 'curvy'
                },
                'customization': {
                    'allow_nsfw': False,
                    'clothing_visible': True
                }
            }
        }
    
    @pytest.mark.asyncio
    async def test_model_detection_and_loading_integration(self, temp_models_dir, sample_safetensors_file):
        """Test complete model detection and loading workflow"""
        
        with patch('python_backend.services.local_model_manager.DIFFUSERS_AVAILABLE', True), \
             patch('python_backend.services.local_model_manager.StableDiffusionXLPipeline') as mock_pipeline_class:
            
            # Mock pipeline creation
            mock_pipeline = Mock()
            mock_pipeline_class.from_single_file.return_value = mock_pipeline
            
            # Create model manager
            model_manager = LocalModelManager(models_directory=str(temp_models_dir))
            
            # Detect models
            detected_models = model_manager.detect_models()
            
            assert len(detected_models) == 1
            model = detected_models[0]
            assert model.name == "ArtfulNSFWV2Flux"
            assert model.format == "safetensors"
            assert model.nsfw_capable is True  # Should detect NSFW from filename
            
            # Load the model
            config = ModelConfig(
                model_id=model.id,
                model_path=model.file_path,
                model_type="sdxl",
                nsfw_capable=model.nsfw_capable,
                style="realistic"
            )
            
            success = await model_manager.load_model(config)
            
            assert success is True
            assert model.id in model_manager.loaded_models
            assert model_manager.current_model == model.id
            
            # Verify pipeline was created correctly
            mock_pipeline_class.from_single_file.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_image_generation_with_local_model(self, temp_models_dir, sample_safetensors_file, sample_agent_data):
        """Test image generation using loaded local model"""
        
        with patch('python_backend.services.local_model_manager.DIFFUSERS_AVAILABLE', True), \
             patch('python_backend.services.local_model_manager.StableDiffusionXLPipeline') as mock_pipeline_class, \
             patch('python_backend.services.image_generation_service.get_local_model_manager') as mock_get_manager, \
             patch('python_backend.models.database.agent_dao.get_agent', return_value=sample_agent_data):
            
            # Setup mock pipeline
            mock_pipeline = Mock()
            mock_generated_image = Mock()
            mock_pipeline.return_value.images = [mock_generated_image]
            mock_pipeline_class.from_single_file.return_value = mock_pipeline
            
            # Create model manager and load model
            model_manager = LocalModelManager(models_directory=str(temp_models_dir))
            mock_get_manager.return_value = model_manager
            
            # Detect and load model
            detected_models = model_manager.detect_models()
            model = detected_models[0]
            
            config = ModelConfig(
                model_id=model.id,
                model_path=model.file_path,
                model_type="sdxl",
                nsfw_capable=model.nsfw_capable,
                style="realistic"
            )
            
            await model_manager.load_model(config)
            
            # Create image generation service
            image_service = ImageGenerationService()
            
            # Mock image processing methods
            with patch.object(image_service, '_post_process_image', return_value=mock_generated_image), \
                 patch.object(image_service, '_image_to_base64', return_value='base64_image_data'), \
                 patch.object(image_service, '_save_image', return_value='/path/to/saved/image.png'), \
                 patch.object(image_service, '_store_generated_image'):
                
                # Generate image
                result = await image_service.generate_image(
                    agent_id=sample_agent_data['id'],
                    prompt='portrait photo',
                    use_local_model=True
                )
                
                # Verify result
                assert result['success'] is True
                assert result['image_id'] is not None
                assert result['image_base64'] == 'base64_image_data'
                assert result['metadata']['model_used'] == model.id
                assert result['metadata']['model_type'] == 'local'
    
    @pytest.mark.asyncio
    async def test_model_switching_during_generation(self, temp_models_dir, sample_agent_data):
        """Test switching between different local models"""
        
        # Create multiple model files
        model1_path = temp_models_dir / "realistic_model.safetensors"
        model2_path = temp_models_dir / "anime_model.safetensors"
        
        for model_path in [model1_path, model2_path]:
            with open(model_path, 'wb') as f:
                header = b'{"test": {"dtype": "F32", "shape": [1], "data_offsets": [0, 4]}}'
                header_size = len(header)
                f.write(header_size.to_bytes(8, 'little'))
                f.write(header)
                f.write(b'\x00\x00\x00\x00')
        
        with patch('python_backend.services.local_model_manager.DIFFUSERS_AVAILABLE', True), \
             patch('python_backend.services.local_model_manager.StableDiffusionXLPipeline') as mock_pipeline_class, \
             patch('python_backend.services.image_generation_service.get_local_model_manager') as mock_get_manager, \
             patch('python_backend.models.database.agent_dao.get_agent', return_value=sample_agent_data):
            
            # Setup mock pipeline
            mock_pipeline = Mock()
            mock_generated_image = Mock()
            mock_pipeline.return_value.images = [mock_generated_image]
            mock_pipeline_class.from_single_file.return_value = mock_pipeline
            
            # Create model manager
            model_manager = LocalModelManager(models_directory=str(temp_models_dir))
            mock_get_manager.return_value = model_manager
            
            # Detect models
            detected_models = model_manager.detect_models()
            assert len(detected_models) == 2
            
            # Load first model
            model1 = next(m for m in detected_models if m.name == "realistic_model")
            config1 = ModelConfig(
                model_id=model1.id,
                model_path=model1.file_path,
                model_type="sdxl",
                nsfw_capable=False,
                style="realistic"
            )
            
            await model_manager.load_model(config1)
            assert model_manager.current_model == model1.id
            
            # Load second model (should unload first)
            model2 = next(m for m in detected_models if m.name == "anime_model")
            config2 = ModelConfig(
                model_id=model2.id,
                model_path=model2.file_path,
                model_type="sdxl",
                nsfw_capable=False,
                style="anime"
            )
            
            await model_manager.load_model(config2)
            assert model_manager.current_model == model2.id
            
            # Verify first model was unloaded
            assert model1.id not in model_manager.loaded_models
            assert model2.id in model_manager.loaded_models
    
    @pytest.mark.asyncio
    async def test_nsfw_model_detection_and_usage(self, temp_models_dir, sample_agent_data):
        """Test NSFW model detection and appropriate usage"""
        
        # Create NSFW model file
        nsfw_model_path = temp_models_dir / "nsfw_explicit_model.safetensors"
        with open(nsfw_model_path, 'wb') as f:
            header = b'{"test": {"dtype": "F32", "shape": [1], "data_offsets": [0, 4]}}'
            header_size = len(header)
            f.write(header_size.to_bytes(8, 'little'))
            f.write(header)
            f.write(b'\x00\x00\x00\x00')
        
        # Enable NSFW in agent data
        nsfw_agent_data = sample_agent_data.copy()
        nsfw_agent_data['appearance']['customization']['allow_nsfw'] = True
        
        with patch('python_backend.services.local_model_manager.DIFFUSERS_AVAILABLE', True), \
             patch('python_backend.services.local_model_manager.StableDiffusionXLPipeline') as mock_pipeline_class, \
             patch('python_backend.services.image_generation_service.get_local_model_manager') as mock_get_manager, \
             patch('python_backend.models.database.agent_dao.get_agent', return_value=nsfw_agent_data):
            
            # Setup mock pipeline
            mock_pipeline = Mock()
            mock_generated_image = Mock()
            mock_pipeline.return_value.images = [mock_generated_image]
            mock_pipeline_class.from_single_file.return_value = mock_pipeline
            
            # Create model manager
            model_manager = LocalModelManager(models_directory=str(temp_models_dir))
            mock_get_manager.return_value = model_manager
            
            # Detect models
            detected_models = model_manager.detect_models()
            nsfw_model = detected_models[0]
            
            # Verify NSFW detection
            assert nsfw_model.nsfw_capable is True
            
            # Load NSFW model
            config = ModelConfig(
                model_id=nsfw_model.id,
                model_path=nsfw_model.file_path,
                model_type="sdxl",
                nsfw_capable=True,
                style="realistic"
            )
            
            await model_manager.load_model(config)
            
            # Create image generation service
            image_service = ImageGenerationService()
            
            # Mock image processing
            with patch.object(image_service, '_post_process_image', return_value=mock_generated_image), \
                 patch.object(image_service, '_image_to_base64', return_value='base64_image_data'), \
                 patch.object(image_service, '_save_image', return_value='/path/to/saved/image.png'), \
                 patch.object(image_service, '_store_generated_image'):
                
                # Generate NSFW image
                result = await image_service.generate_image(
                    agent_id=nsfw_agent_data['id'],
                    prompt='intimate portrait',
                    nsfw=True,
                    use_local_model=True
                )
                
                # Verify result
                assert result['success'] is True
                assert result['metadata']['nsfw'] is True
                assert result['metadata']['model_nsfw_capable'] is True
    
    @pytest.mark.asyncio
    async def test_model_memory_management(self, temp_models_dir):
        """Test model memory management and cleanup"""
        
        # Create multiple model files
        for i in range(3):
            model_path = temp_models_dir / f"model_{i}.safetensors"
            with open(model_path, 'wb') as f:
                header = b'{"test": {"dtype": "F32", "shape": [1], "data_offsets": [0, 4]}}'
                header_size = len(header)
                f.write(header_size.to_bytes(8, 'little'))
                f.write(header)
                f.write(b'\x00\x00\x00\x00')
        
        with patch('python_backend.services.local_model_manager.DIFFUSERS_AVAILABLE', True), \
             patch('python_backend.services.local_model_manager.StableDiffusionXLPipeline') as mock_pipeline_class, \
             patch('psutil.virtual_memory') as mock_memory:
            
            # Mock limited memory
            mock_memory.return_value.available = 8 * 1024 * 1024 * 1024  # 8GB
            
            # Setup mock pipeline
            mock_pipeline = Mock()
            mock_pipeline_class.from_single_file.return_value = mock_pipeline
            
            # Create model manager with memory limits
            model_manager = LocalModelManager(
                models_directory=str(temp_models_dir),
                max_loaded_models=2
            )
            
            # Detect models
            detected_models = model_manager.detect_models()
            assert len(detected_models) == 3
            
            # Load models up to limit
            for i, model in enumerate(detected_models[:2]):
                config = ModelConfig(
                    model_id=model.id,
                    model_path=model.file_path,
                    model_type="sdxl",
                    nsfw_capable=False,
                    style="realistic"
                )
                
                success = await model_manager.load_model(config)
                assert success is True
            
            # Try to load third model (should unload oldest)
            third_model = detected_models[2]
            config = ModelConfig(
                model_id=third_model.id,
                model_path=third_model.file_path,
                model_type="sdxl",
                nsfw_capable=False,
                style="realistic"
            )
            
            success = await model_manager.load_model(config)
            assert success is True
            
            # Verify only 2 models are loaded
            assert len(model_manager.loaded_models) == 2
            assert third_model.id in model_manager.loaded_models
    
    @pytest.mark.asyncio
    async def test_model_validation_integration(self, temp_models_dir):
        """Test model validation during detection and loading"""
        
        # Create valid model file
        valid_model_path = temp_models_dir / "valid_model.safetensors"
        with open(valid_model_path, 'wb') as f:
            header = b'{"test": {"dtype": "F32", "shape": [1], "data_offsets": [0, 4]}}'
            header_size = len(header)
            f.write(header_size.to_bytes(8, 'little'))
            f.write(header)
            f.write(b'\x00\x00\x00\x00')
        
        # Create invalid model file
        invalid_model_path = temp_models_dir / "invalid_model.safetensors"
        with open(invalid_model_path, 'wb') as f:
            f.write(b'invalid content')
        
        with patch('python_backend.services.local_model_manager.SAFETENSORS_AVAILABLE', True):
            
            # Create model manager
            model_manager = LocalModelManager(models_directory=str(temp_models_dir))
            
            # Detect models (should only find valid ones)
            detected_models = model_manager.detect_models()
            
            # Should only detect the valid model
            assert len(detected_models) == 1
            assert detected_models[0].name == "valid_model"
            
            # Verify validation worked
            assert model_manager.validate_model(str(valid_model_path)) is True
            assert model_manager.validate_model(str(invalid_model_path)) is False
    
    @pytest.mark.asyncio
    async def test_error_handling_integration(self, temp_models_dir, sample_agent_data):
        """Test error handling in model loading and image generation"""
        
        # Create model file
        model_path = temp_models_dir / "test_model.safetensors"
        with open(model_path, 'wb') as f:
            header = b'{"test": {"dtype": "F32", "shape": [1], "data_offsets": [0, 4]}}'
            header_size = len(header)
            f.write(header_size.to_bytes(8, 'little'))
            f.write(header)
            f.write(b'\x00\x00\x00\x00')
        
        with patch('python_backend.services.local_model_manager.DIFFUSERS_AVAILABLE', True), \
             patch('python_backend.services.local_model_manager.StableDiffusionXLPipeline') as mock_pipeline_class, \
             patch('python_backend.services.image_generation_service.get_local_model_manager') as mock_get_manager, \
             patch('python_backend.models.database.agent_dao.get_agent', return_value=sample_agent_data):
            
            # Mock pipeline loading failure
            mock_pipeline_class.from_single_file.side_effect = Exception("Model loading failed")
            
            # Create model manager
            model_manager = LocalModelManager(models_directory=str(temp_models_dir))
            mock_get_manager.return_value = model_manager
            
            # Try to load model (should fail gracefully)
            detected_models = model_manager.detect_models()
            model = detected_models[0]
            
            config = ModelConfig(
                model_id=model.id,
                model_path=model.file_path,
                model_type="sdxl",
                nsfw_capable=False,
                style="realistic"
            )
            
            success = await model_manager.load_model(config)
            assert success is False
            assert model.id not in model_manager.loaded_models
            
            # Try to generate image without loaded model
            image_service = ImageGenerationService()
            
            result = await image_service.generate_image(
                agent_id=sample_agent_data['id'],
                prompt='portrait photo',
                use_local_model=True
            )
            
            # Should fail gracefully with error message
            assert result['success'] is False
            assert 'error' in result
            assert 'no local model' in result['error'].lower()

if __name__ == "__main__":
    pytest.main([__file__])