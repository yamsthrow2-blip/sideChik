"""
Integration tests for Character Consistency Engine with Image Generation Service
"""

import pytest
import asyncio
import json
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime

# Import modules to test
from python_backend.services.character_consistency_engine import CharacterConsistencyEngine
from python_backend.services.image_generation_service import ImageGenerationService

class TestCharacterConsistencyIntegration:
    """Integration tests for character consistency with image generation"""
    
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
        }
    
    @pytest.mark.asyncio
    async def test_image_generation_with_character_consistency(self, sample_agent_data):
        """Test image generation with character consistency enabled"""
        
        # Mock database and model dependencies
        with patch('python_backend.services.character_consistency_engine.get_db_manager'), \
             patch('python_backend.services.image_generation_service.get_local_model_manager'), \
             patch('python_backend.services.image_generation_service.DIFFUSERS_AVAILABLE', True):
            
            # Create services
            character_engine = CharacterConsistencyEngine()
            image_service = ImageGenerationService()
            
            # Mock agent data retrieval
            with patch('python_backend.models.database.agent_dao.get_agent', return_value=sample_agent_data):
                
                # Mock image generation pipeline
                mock_pipeline = Mock()
                mock_pipeline.return_value.images = [Mock()]  # Mock generated image
                
                image_service.pipelines['test_pipeline'] = {
                    'pipeline': mock_pipeline,
                    'model_path': 'test/path',
                    'loaded_at': datetime.now(),
                    'config': {'nsfw_capable': False}
                }
                image_service.current_pipeline = 'test_pipeline'
                
                # Mock image processing methods
                with patch.object(image_service, '_post_process_image', return_value=Mock()), \
                     patch.object(image_service, '_image_to_base64', return_value='base64_data'), \
                     patch.object(image_service, '_save_image', return_value='test/path.png'), \
                     patch.object(image_service, '_store_generated_image'):
                    
                    # Generate image with character consistency
                    result = await image_service.generate_image(
                        agent_id=sample_agent_data['id'],
                        prompt='portrait photo',
                        use_character_consistency=True
                    )
                    
                    # Verify result
                    assert result['success'] is True
                    assert result['image_id'] is not None
                    assert result['metadata']['settings']['use_character_consistency'] is True
                    
                    # Verify character seed was used
                    seed = result['metadata']['settings']['seed']
                    assert isinstance(seed, int)
                    
                    # Verify consistency on second generation
                    result2 = await image_service.generate_image(
                        agent_id=sample_agent_data['id'],
                        prompt='full body photo',
                        use_character_consistency=True
                    )
                    
                    # Should use same character seed
                    seed2 = result2['metadata']['settings']['seed']
                    assert seed == seed2
    
    @pytest.mark.asyncio
    async def test_prompt_enhancement_integration(self, sample_agent_data):
        """Test prompt enhancement integration between services"""
        
        with patch('python_backend.services.character_consistency_engine.get_db_manager'), \
             patch('python_backend.models.database.agent_dao.get_agent', return_value=sample_agent_data):
            
            character_engine = CharacterConsistencyEngine()
            
            # Test prompt enhancement
            base_prompt = "portrait photo"
            enhanced_prompt = await character_engine.enhance_prompt(
                sample_agent_data['id'], 
                base_prompt
            )
            
            # Verify enhancement includes appearance details
            assert base_prompt in enhanced_prompt
            assert "25 year old" in enhanced_prompt
            assert "Mixed woman" in enhanced_prompt
            assert "oval face" in enhanced_prompt
            assert "long wavy" in enhanced_prompt
            assert "curvy body" in enhanced_prompt
            assert "highly detailed" in enhanced_prompt
    
    @pytest.mark.asyncio
    async def test_character_consistency_across_multiple_generations(self, sample_agent_data):
        """Test character consistency across multiple image generations"""
        
        with patch('python_backend.services.character_consistency_engine.get_db_manager'), \
             patch('python_backend.services.image_generation_service.get_local_model_manager'), \
             patch('python_backend.services.image_generation_service.DIFFUSERS_AVAILABLE', True), \
             patch('python_backend.models.database.agent_dao.get_agent', return_value=sample_agent_data):
            
            character_engine = CharacterConsistencyEngine()
            image_service = ImageGenerationService()
            
            # Mock pipeline
            mock_pipeline = Mock()
            mock_pipeline.return_value.images = [Mock()]
            
            image_service.pipelines['test_pipeline'] = {
                'pipeline': mock_pipeline,
                'model_path': 'test/path',
                'loaded_at': datetime.now(),
                'config': {'nsfw_capable': False}
            }
            image_service.current_pipeline = 'test_pipeline'
            
            # Mock image processing
            with patch.object(image_service, '_post_process_image', return_value=Mock()), \
                 patch.object(image_service, '_image_to_base64', return_value='base64_data'), \
                 patch.object(image_service, '_save_image', return_value='test/path.png'), \
                 patch.object(image_service, '_store_generated_image'):
                
                # Generate multiple images
                prompts = ['portrait', 'full body', 'casual pose', 'smiling']
                results = []
                
                for prompt in prompts:
                    result = await image_service.generate_image(
                        agent_id=sample_agent_data['id'],
                        prompt=prompt,
                        use_character_consistency=True
                    )
                    results.append(result)
                
                # Verify all generations used same character seed
                seeds = [r['metadata']['settings']['seed'] for r in results]
                assert len(set(seeds)) == 1, "All generations should use the same character seed"
                
                # Verify all were successful
                assert all(r['success'] for r in results)
    
    @pytest.mark.asyncio
    async def test_character_appearance_update_integration(self, sample_agent_data):
        """Test character appearance update integration"""
        
        with patch('python_backend.services.character_consistency_engine.get_db_manager'), \
             patch('python_backend.services.image_generation_service.get_local_model_manager'), \
             patch('python_backend.models.database.agent_dao.get_agent', return_value=sample_agent_data):
            
            character_engine = CharacterConsistencyEngine()
            image_service = ImageGenerationService()
            
            agent_id = sample_agent_data['id']
            
            # Get initial character seed
            initial_seed = character_engine.get_character_seed(agent_id)
            
            # Update appearance with major changes
            appearance_updates = {
                'face': {'eye_color': '#0000FF'},
                'hair': {'color': '#FF0000', 'length': 'short'}
            }
            
            # Update through image service
            success = await image_service.update_character_appearance(agent_id, appearance_updates)
            assert success is True
            
            # Verify seed was updated for major changes
            new_seed = character_engine.get_character_seed(agent_id)
            assert new_seed != initial_seed
            
            # Verify cache was cleared
            assert agent_id not in character_engine.appearance_cache
            assert agent_id not in character_engine.character_embeddings
    
    @pytest.mark.asyncio
    async def test_character_consistency_info_retrieval(self, sample_agent_data):
        """Test character consistency info retrieval"""
        
        with patch('python_backend.services.character_consistency_engine.get_db_manager'), \
             patch('python_backend.services.image_generation_service.get_local_model_manager'):
            
            character_engine = CharacterConsistencyEngine()
            image_service = ImageGenerationService()
            
            agent_id = sample_agent_data['id']
            
            # Get consistency info
            info = await image_service.get_character_consistency_info(agent_id)
            
            # Verify info structure
            assert 'agent_id' in info
            assert info['agent_id'] == agent_id
            assert 'has_character_seed' in info
            assert 'character_seed' in info
            assert 'has_character_embedding' in info
            assert 'consistency_settings' in info
    
    @pytest.mark.asyncio
    async def test_nsfw_character_consistency(self, sample_agent_data):
        """Test character consistency with NSFW content"""
        
        # Enable NSFW in sample data
        nsfw_agent_data = sample_agent_data.copy()
        nsfw_agent_data['appearance']['customization']['allow_nsfw'] = True
        nsfw_agent_data['appearance']['intimate'] = {
            'nipple_color': '#CD5C5C',
            'intimate_area_style': 'natural'
        }
        
        with patch('python_backend.services.character_consistency_engine.get_db_manager'), \
             patch('python_backend.services.image_generation_service.get_local_model_manager'), \
             patch('python_backend.services.image_generation_service.DIFFUSERS_AVAILABLE', True), \
             patch('python_backend.models.database.agent_dao.get_agent', return_value=nsfw_agent_data):
            
            character_engine = CharacterConsistencyEngine()
            image_service = ImageGenerationService()
            
            # Mock NSFW-capable pipeline
            mock_pipeline = Mock()
            mock_pipeline.return_value.images = [Mock()]
            
            image_service.pipelines['nsfw_pipeline'] = {
                'pipeline': mock_pipeline,
                'model_path': 'test/nsfw_path',
                'loaded_at': datetime.now(),
                'config': {'nsfw_capable': True}
            }
            image_service.current_pipeline = 'nsfw_pipeline'
            
            # Mock image processing
            with patch.object(image_service, '_post_process_image', return_value=Mock()), \
                 patch.object(image_service, '_image_to_base64', return_value='base64_data'), \
                 patch.object(image_service, '_save_image', return_value='test/path.png'), \
                 patch.object(image_service, '_store_generated_image'):
                
                # Generate NSFW image with character consistency
                result = await image_service.generate_image(
                    agent_id=nsfw_agent_data['id'],
                    prompt='intimate portrait',
                    nsfw=True,
                    use_character_consistency=True
                )
                
                # Verify result
                assert result['success'] is True
                assert result['metadata']['settings']['nsfw'] is True
                assert result['metadata']['settings']['use_character_consistency'] is True
    
    @pytest.mark.asyncio
    async def test_negative_prompt_consistency_integration(self, sample_agent_data):
        """Test negative prompt consistency integration"""
        
        with patch('python_backend.services.character_consistency_engine.get_db_manager'), \
             patch('python_backend.models.database.agent_dao.get_agent', return_value=sample_agent_data):
            
            character_engine = CharacterConsistencyEngine()
            
            agent_id = sample_agent_data['id']
            
            # Get negative prompt additions
            negative_additions = character_engine.get_negative_prompt_additions(agent_id)
            
            # Verify consistency-related negative prompts
            assert "inconsistent character" in negative_additions
            assert "multiple people" in negative_additions
            assert "different person" in negative_additions
            assert "low quality" in negative_additions
    
    @pytest.mark.asyncio
    async def test_embedding_storage_and_retrieval_integration(self, sample_agent_data):
        """Test character embedding storage and retrieval integration"""
        
        with patch('python_backend.services.character_consistency_engine.get_db_manager') as mock_db:
            # Mock database operations
            mock_conn = Mock()
            mock_conn.__enter__.return_value.execute = Mock()
            mock_conn.__enter__.return_value.commit = Mock()
            mock_db.return_value.get_connection.return_value = mock_conn
            
            character_engine = CharacterConsistencyEngine()
            
            agent_id = sample_agent_data['id']
            
            # Create test embedding
            import numpy as np
            test_embedding = np.random.rand(512).astype(np.float32)
            
            # Store embedding
            success = await character_engine.store_character_embedding(agent_id, test_embedding)
            assert success is True
            
            # Verify embedding is in memory cache
            assert agent_id in character_engine.character_embeddings
            np.testing.assert_array_equal(
                character_engine.character_embeddings[agent_id], 
                test_embedding
            )
            
            # Test retrieval from memory
            retrieved_embedding = await character_engine.get_character_embedding(agent_id)
            np.testing.assert_array_equal(retrieved_embedding, test_embedding)
    
    @pytest.mark.asyncio
    async def test_consistency_settings_integration(self, sample_agent_data):
        """Test consistency settings integration"""
        
        with patch('python_backend.services.character_consistency_engine.get_db_manager'):
            character_engine = CharacterConsistencyEngine()
            
            agent_id = sample_agent_data['id']
            
            # Get consistency settings
            settings = character_engine.get_consistency_settings(agent_id)
            
            # Verify settings structure and values
            assert isinstance(settings, dict)
            assert 'seed' in settings
            assert 'use_character_embedding' in settings
            assert 'consistency_strength' in settings
            assert 'variation_allowed' in settings
            assert 'style_consistency' in settings
            assert 'pose_variation' in settings
            assert 'expression_variation' in settings
            assert 'clothing_variation' in settings
            assert 'background_variation' in settings
            
            # Verify reasonable default values
            assert 0 <= settings['consistency_strength'] <= 1
            assert 0 <= settings['variation_allowed'] <= 1
            assert isinstance(settings['style_consistency'], bool)

if __name__ == "__main__":
    pytest.main([__file__])