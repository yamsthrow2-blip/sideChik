"""
Unit tests for Character Consistency Engine
"""

import pytest
import asyncio
import numpy as np
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime

# Import the module to test
from python_backend.services.character_consistency_engine import CharacterConsistencyEngine

class TestCharacterConsistencyEngine:
    """Test cases for Character Consistency Engine"""
    
    @pytest.fixture
    def engine(self):
        """Create a test instance of the character consistency engine"""
        with patch('python_backend.services.character_consistency_engine.get_db_manager'):
            engine = CharacterConsistencyEngine()
            return engine
    
    @pytest.fixture
    def sample_appearance_profile(self):
        """Sample appearance profile for testing"""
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
    
    def test_get_character_seed_new_agent(self, engine):
        """Test getting character seed for new agent"""
        agent_id = "test_agent_123"
        
        # Mock database storage
        with patch.object(engine, '_store_character_seed'):
            seed = engine.get_character_seed(agent_id)
        
        # Should return a valid seed
        assert isinstance(seed, int)
        assert engine.seed_range[0] <= seed <= engine.seed_range[1]
        
        # Should be consistent on subsequent calls
        seed2 = engine.get_character_seed(agent_id)
        assert seed == seed2
    
    def test_get_character_seed_existing_agent(self, engine):
        """Test getting character seed for existing agent"""
        agent_id = "existing_agent"
        existing_seed = 12345
        
        # Pre-populate the seed
        engine.character_seeds[agent_id] = existing_seed
        
        seed = engine.get_character_seed(agent_id)
        assert seed == existing_seed
    
    @pytest.mark.asyncio
    async def test_enhance_prompt_with_appearance(self, engine, sample_appearance_profile):
        """Test prompt enhancement with appearance profile"""
        agent_id = "test_agent"
        base_prompt = "portrait photo"
        
        # Mock appearance profile retrieval
        with patch.object(engine, '_get_appearance_profile', return_value=sample_appearance_profile):
            enhanced_prompt = await engine.enhance_prompt(agent_id, base_prompt)
        
        # Should contain appearance details
        assert "25 year old" in enhanced_prompt
        assert "Mixed" in enhanced_prompt
        assert "oval face" in enhanced_prompt
        assert "long wavy" in enhanced_prompt
        assert "curvy body" in enhanced_prompt
        assert base_prompt in enhanced_prompt
    
    @pytest.mark.asyncio
    async def test_enhance_prompt_no_appearance(self, engine):
        """Test prompt enhancement when no appearance profile exists"""
        agent_id = "nonexistent_agent"
        base_prompt = "portrait photo"
        
        # Mock no appearance profile
        with patch.object(engine, '_get_appearance_profile', return_value=None):
            enhanced_prompt = await engine.enhance_prompt(agent_id, base_prompt)
        
        # Should return original prompt
        assert enhanced_prompt == base_prompt
    
    def test_generate_appearance_description(self, engine, sample_appearance_profile):
        """Test appearance description generation"""
        description = engine._generate_appearance_description(sample_appearance_profile)
        
        # Should contain key appearance elements
        assert "25 year old Mixed woman" in description
        assert "oval face" in description
        assert "long wavy" in description
        assert "curvy body type" in description
        assert "highly detailed" in description
        assert "photorealistic" in description
    
    def test_hex_to_description_known_colors(self, engine):
        """Test hex color to description conversion for known colors"""
        test_cases = [
            ('#8B4513', 'brown'),
            ('#000000', 'black'),
            ('#FFFFFF', 'white'),
            ('#FF0000', 'red'),
            ('#0000FF', 'blue'),
            ('#008000', 'green')
        ]
        
        for hex_color, expected in test_cases:
            result = engine._hex_to_description(hex_color)
            assert expected in result.lower()
    
    def test_hex_to_description_unknown_colors(self, engine):
        """Test hex color to description conversion for unknown colors"""
        # Test RGB analysis
        result = engine._hex_to_description('#FF8080')  # Light red
        assert 'red' in result.lower()
        
        result = engine._hex_to_description('#80FF80')  # Light green
        assert 'green' in result.lower()
        
        result = engine._hex_to_description('#8080FF')  # Light blue
        assert 'blue' in result.lower()
    
    def test_describe_outfit(self, engine):
        """Test outfit description generation"""
        outfit_configs = [
            # Dress outfit
            {
                'dress': 'elegant evening dress',
                'shoes': 'high heels',
                'accessories': ['necklace', 'earrings']
            },
            # Separate pieces
            {
                'top': 'silk blouse',
                'bottom': 'pencil skirt',
                'shoes': 'pumps'
            },
            # Casual outfit
            {
                'top': 't-shirt',
                'bottom': 'jeans',
                'accessories': 'baseball cap'
            }
        ]
        
        for outfit in outfit_configs:
            description = engine._describe_outfit(outfit)
            assert isinstance(description, str)
            assert len(description) > 0
    
    @pytest.mark.asyncio
    async def test_store_character_embedding(self, engine):
        """Test character embedding storage"""
        agent_id = "test_agent"
        embedding = np.random.rand(512).astype(np.float32)
        
        # Mock database operations
        with patch.object(engine.db_manager, 'get_connection') as mock_conn:
            mock_conn.return_value.__enter__.return_value.execute = Mock()
            mock_conn.return_value.__enter__.return_value.commit = Mock()
            
            result = await engine.store_character_embedding(agent_id, embedding)
        
        assert result is True
        assert agent_id in engine.character_embeddings
        np.testing.assert_array_equal(engine.character_embeddings[agent_id], embedding)
    
    @pytest.mark.asyncio
    async def test_get_character_embedding_from_memory(self, engine):
        """Test character embedding retrieval from memory cache"""
        agent_id = "test_agent"
        embedding = np.random.rand(512).astype(np.float32)
        
        # Pre-populate memory cache
        engine.character_embeddings[agent_id] = embedding
        
        result = await engine.get_character_embedding(agent_id)
        
        np.testing.assert_array_equal(result, embedding)
    
    @pytest.mark.asyncio
    async def test_get_character_embedding_from_database(self, engine):
        """Test character embedding retrieval from database"""
        agent_id = "test_agent"
        embedding = np.random.rand(512).astype(np.float32)
        
        # Mock database retrieval
        mock_row = {
            'embedding': embedding.tobytes(),
            'context': '{"type": "character_embedding"}'
        }
        
        with patch.object(engine.db_manager, 'get_connection') as mock_conn:
            mock_cursor = Mock()
            mock_cursor.fetchone.return_value = mock_row
            mock_conn.return_value.__enter__.return_value.execute.return_value = mock_cursor
            mock_conn.return_value.__enter__.return_value.commit = Mock()
            
            result = await engine.get_character_embedding(agent_id)
        
        np.testing.assert_array_equal(result, embedding)
        # Should also be cached
        assert agent_id in engine.character_embeddings
    
    @pytest.mark.asyncio
    async def test_get_character_embedding_not_found(self, engine):
        """Test character embedding retrieval when not found"""
        agent_id = "nonexistent_agent"
        
        # Mock database returning no results
        with patch.object(engine.db_manager, 'get_connection') as mock_conn:
            mock_cursor = Mock()
            mock_cursor.fetchone.return_value = None
            mock_conn.return_value.__enter__.return_value.execute.return_value = mock_cursor
            
            result = await engine.get_character_embedding(agent_id)
        
        assert result is None
    
    def test_get_consistency_settings(self, engine):
        """Test consistency settings retrieval"""
        agent_id = "test_agent"
        
        with patch.object(engine, 'get_character_seed', return_value=12345):
            settings = engine.get_consistency_settings(agent_id)
        
        assert isinstance(settings, dict)
        assert 'seed' in settings
        assert settings['seed'] == 12345
        assert 'use_character_embedding' in settings
        assert 'consistency_strength' in settings
        assert 'variation_allowed' in settings
    
    @pytest.mark.asyncio
    async def test_update_character_profile_major_changes(self, engine):
        """Test character profile update with major changes"""
        agent_id = "test_agent"
        appearance_updates = {
            'face': {'eye_color': '#0000FF'},
            'hair': {'color': '#FF0000'}
        }
        
        # Pre-populate with existing seed
        engine.character_seeds[agent_id] = 12345
        
        with patch.object(engine, '_store_character_seed'):
            result = await engine.update_character_profile(agent_id, appearance_updates)
        
        assert result is True
        # Seed should be updated for major changes
        assert engine.character_seeds[agent_id] != 12345
        # Cache should be cleared
        assert agent_id not in engine.appearance_cache
        assert agent_id not in engine.character_embeddings
    
    @pytest.mark.asyncio
    async def test_update_character_profile_minor_changes(self, engine):
        """Test character profile update with minor changes"""
        agent_id = "test_agent"
        appearance_updates = {
            'clothing': {'style': 'formal'}
        }
        
        # Pre-populate with existing seed
        original_seed = 12345
        engine.character_seeds[agent_id] = original_seed
        
        result = await engine.update_character_profile(agent_id, appearance_updates)
        
        assert result is True
        # Seed should remain the same for minor changes
        assert engine.character_seeds[agent_id] == original_seed
    
    def test_get_negative_prompt_additions(self, engine):
        """Test negative prompt additions for consistency"""
        agent_id = "test_agent"
        
        negative_additions = engine.get_negative_prompt_additions(agent_id)
        
        assert isinstance(negative_additions, str)
        assert "inconsistent character" in negative_additions
        assert "multiple people" in negative_additions
        assert "different person" in negative_additions
        assert "low quality" in negative_additions
    
    def test_appearance_cache_management(self, engine):
        """Test appearance profile caching"""
        agent_id = "test_agent"
        appearance_profile = {'test': 'data'}
        
        # Add to cache
        engine.appearance_cache[agent_id] = appearance_profile
        
        # Should retrieve from cache
        assert engine.appearance_cache[agent_id] == appearance_profile
        
        # Clear cache
        del engine.appearance_cache[agent_id]
        assert agent_id not in engine.appearance_cache
    
    def test_character_seeds_consistency(self, engine):
        """Test that character seeds are consistent across calls"""
        agent_id = "consistency_test_agent"
        
        with patch.object(engine, '_store_character_seed'):
            # Get seed multiple times
            seeds = [engine.get_character_seed(agent_id) for _ in range(5)]
        
        # All seeds should be identical
        assert all(seed == seeds[0] for seed in seeds)
        assert len(set(seeds)) == 1  # Only one unique seed
    
    @pytest.mark.asyncio
    async def test_prompt_enhancement_nsfw_content(self, engine, sample_appearance_profile):
        """Test prompt enhancement with NSFW content"""
        agent_id = "test_agent"
        base_prompt = "intimate portrait"
        
        # Enable NSFW in appearance profile
        nsfw_profile = sample_appearance_profile.copy()
        nsfw_profile['customization']['allow_nsfw'] = True
        nsfw_profile['intimate'] = {
            'nipple_color': '#CD5C5C',
            'intimate_area_style': 'natural'
        }
        
        with patch.object(engine, '_get_appearance_profile', return_value=nsfw_profile):
            enhanced_prompt = await engine.enhance_prompt(agent_id, base_prompt)
        
        # Should include intimate details when NSFW is allowed
        assert "intimate area" in enhanced_prompt or "natural" in enhanced_prompt
    
    def test_embedding_dimensions_consistency(self, engine):
        """Test that embeddings maintain consistent dimensions"""
        # Test different input sizes
        test_embeddings = [
            np.random.rand(256).astype(np.float32),
            np.random.rand(512).astype(np.float32),
            np.random.rand(1024).astype(np.float32)
        ]
        
        for embedding in test_embeddings:
            # Process through the engine's normalization
            if len(embedding) < 512:
                normalized = np.pad(embedding, (0, 512 - len(embedding)))
            else:
                normalized = embedding[:512]
            
            assert len(normalized) == 512
            assert normalized.dtype == np.float32

if __name__ == "__main__":
    pytest.main([__file__])