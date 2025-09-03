"""
Unit tests for agent models and validation
"""

import pytest
import sys
from pathlib import Path
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from python_backend.models.agent_models import (
    AgentProfile, PersonalityProfile, AppearanceProfile, VoiceProfile,
    CreateAgentRequest, UpdateAgentRequest, MessageType, MessageSender,
    RelationshipStage, MoodType, MemoryType
)

class TestPersonalityProfile:
    """Test PersonalityProfile model"""
    
    def test_default_personality_creation(self):
        """Test creating personality with default values"""
        personality = PersonalityProfile()
        
        assert personality.openness == 0.5
        assert personality.conscientiousness == 0.5
        assert personality.extraversion == 0.5
        assert personality.agreeableness == 0.5
        assert personality.neuroticism == 0.5
        assert personality.dominance == 0.5
        assert personality.submissiveness == 0.5
        assert personality.playfulness == 0.5
        assert personality.seriousness == 0.5
        assert personality.affection == 0.5
        assert personality.independence == 0.5
        assert personality.formality == 0.5
        assert personality.directness == 0.5
        assert personality.emotiveness == 0.5
        assert personality.humor == 0.5
        assert personality.intimacy_comfort == 0.5
        assert personality.jealousy_tendency == 0.3
        assert personality.loyalty == 0.8
        assert personality.trust_level == 0.5
        assert isinstance(personality.custom_traits, list)
        assert isinstance(personality.response_patterns, dict)
        assert isinstance(personality.conversation_style, dict)
    
    def test_personality_validation(self):
        """Test personality trait validation"""
        # Valid values should work
        personality = PersonalityProfile(
            openness=0.8,
            conscientiousness=0.2,
            extraversion=1.0,
            agreeableness=0.0
        )
        assert personality.openness == 0.8
        assert personality.conscientiousness == 0.2
        assert personality.extraversion == 1.0
        assert personality.agreeableness == 0.0
        
        # Invalid values should raise validation error
        with pytest.raises(ValueError):
            PersonalityProfile(openness=1.5)  # > 1.0
        
        with pytest.raises(ValueError):
            PersonalityProfile(conscientiousness=-0.1)  # < 0.0

class TestAppearanceProfile:
    """Test AppearanceProfile model"""
    
    def test_default_appearance_creation(self):
        """Test creating appearance with default values"""
        appearance = AppearanceProfile()
        
        # Check physical characteristics
        assert appearance.physical.height == 165.0
        assert appearance.physical.weight == 60.0
        assert appearance.physical.age == 25
        assert appearance.physical.ethnicity == "mixed"
        assert appearance.physical.skin_tone == "medium"
        assert appearance.physical.body_type == "average"
        
        # Check facial features
        assert appearance.facial.face_shape == "oval"
        assert appearance.facial.eye_color == "brown"
        assert appearance.facial.eye_shape == "almond"
        
        # Check hair
        assert appearance.hair.length == "medium"
        assert appearance.hair.color == "brown"
        assert appearance.hair.style == "wavy"
        
        # Check measurements
        assert appearance.measurements.bust == 86.0
        assert appearance.measurements.waist == 66.0
        assert appearance.measurements.hips == 92.0
    
    def test_appearance_validation(self):
        """Test appearance validation"""
        appearance = AppearanceProfile()
        
        # Valid height range
        appearance.physical.height = 150.0
        assert appearance.physical.height == 150.0
        
        appearance.physical.height = 180.0
        assert appearance.physical.height == 180.0
        
        # Invalid height should raise error
        with pytest.raises(ValueError):
            appearance.physical.height = 100.0  # Too short
        
        with pytest.raises(ValueError):
            appearance.physical.height = 250.0  # Too tall

class TestVoiceProfile:
    """Test VoiceProfile model"""
    
    def test_default_voice_creation(self):
        """Test creating voice with default values"""
        voice = VoiceProfile()
        
        assert voice.voice_id == "default_female"
        assert voice.language == "en-US"
        assert voice.accent == "american"
        assert voice.pitch == 1.0
        assert voice.speed == 1.0
        assert voice.emotion == "neutral"
        assert voice.style == "conversational"
        assert voice.tone == "warm"
        assert voice.volume == 0.8
        assert voice.clarity == 0.9
        assert voice.breathing is True
        assert voice.pauses is True
        assert voice.emphasis is True
    
    def test_voice_validation(self):
        """Test voice parameter validation"""
        voice = VoiceProfile()
        
        # Valid pitch range
        voice.pitch = 0.5
        assert voice.pitch == 0.5
        
        voice.pitch = 2.0
        assert voice.pitch == 2.0
        
        # Invalid pitch should raise error
        with pytest.raises(ValueError):
            voice.pitch = 0.3  # Too low
        
        with pytest.raises(ValueError):
            voice.pitch = 2.5  # Too high

class TestAgentProfile:
    """Test AgentProfile model"""
    
    def test_agent_creation(self):
        """Test creating agent profile"""
        agent = AgentProfile(name="Test Agent")
        
        assert agent.name == "Test Agent"
        assert isinstance(agent.id, str)
        assert len(agent.id) > 0
        assert isinstance(agent.personality, PersonalityProfile)
        assert isinstance(agent.appearance, AppearanceProfile)
        assert isinstance(agent.voice, VoiceProfile)
        assert isinstance(agent.created_at, datetime)
        assert isinstance(agent.updated_at, datetime)
        assert agent.is_active is False
        assert agent.nsfw_enabled is False
        assert isinstance(agent.relationship_boundaries, dict)
        assert isinstance(agent.conversation_style, dict)
        assert isinstance(agent.memory_settings, dict)
    
    def test_agent_validation(self):
        """Test agent validation"""
        # Valid name
        agent = AgentProfile(name="Valid Name")
        assert agent.name == "Valid Name"
        
        # Empty name should raise error
        with pytest.raises(ValueError):
            AgentProfile(name="")
        
        # Name too long should raise error
        with pytest.raises(ValueError):
            AgentProfile(name="x" * 101)  # > 100 characters
    
    def test_agent_with_custom_profiles(self):
        """Test agent with custom personality, appearance, and voice"""
        personality = PersonalityProfile(
            openness=0.8,
            extraversion=0.9,
            humor=0.7
        )
        
        appearance = AppearanceProfile()
        appearance.physical.height = 170.0
        appearance.hair.color = "blonde"
        
        voice = VoiceProfile(
            voice_id="custom_voice",
            pitch=1.2,
            speed=0.9
        )
        
        agent = AgentProfile(
            name="Custom Agent",
            personality=personality,
            appearance=appearance,
            voice=voice,
            nsfw_enabled=True
        )
        
        assert agent.name == "Custom Agent"
        assert agent.personality.openness == 0.8
        assert agent.personality.extraversion == 0.9
        assert agent.personality.humor == 0.7
        assert agent.appearance.physical.height == 170.0
        assert agent.appearance.hair.color == "blonde"
        assert agent.voice.voice_id == "custom_voice"
        assert agent.voice.pitch == 1.2
        assert agent.voice.speed == 0.9
        assert agent.nsfw_enabled is True

class TestRequestModels:
    """Test request/response models"""
    
    def test_create_agent_request(self):
        """Test CreateAgentRequest model"""
        request = CreateAgentRequest(
            name="New Agent",
            nsfw_enabled=True
        )
        
        assert request.name == "New Agent"
        assert request.personality is None
        assert request.appearance is None
        assert request.voice is None
        assert request.nsfw_enabled is True
    
    def test_create_agent_request_with_profiles(self):
        """Test CreateAgentRequest with custom profiles"""
        personality = PersonalityProfile(openness=0.9)
        
        request = CreateAgentRequest(
            name="Agent with Personality",
            personality=personality
        )
        
        assert request.name == "Agent with Personality"
        assert request.personality.openness == 0.9
        assert request.nsfw_enabled is False
    
    def test_update_agent_request(self):
        """Test UpdateAgentRequest model"""
        request = UpdateAgentRequest(
            name="Updated Name",
            nsfw_enabled=True
        )
        
        assert request.name == "Updated Name"
        assert request.personality is None
        assert request.appearance is None
        assert request.voice is None
        assert request.nsfw_enabled is True
    
    def test_update_agent_request_partial(self):
        """Test partial UpdateAgentRequest"""
        request = UpdateAgentRequest(name="Only Name")
        
        assert request.name == "Only Name"
        assert request.personality is None
        assert request.appearance is None
        assert request.voice is None
        assert request.nsfw_enabled is None

class TestEnums:
    """Test enum values"""
    
    def test_message_type_enum(self):
        """Test MessageType enum"""
        assert MessageType.TEXT == "text"
        assert MessageType.VOICE == "voice"
        assert MessageType.IMAGE == "image"
        assert MessageType.SYSTEM == "system"
    
    def test_message_sender_enum(self):
        """Test MessageSender enum"""
        assert MessageSender.USER == "user"
        assert MessageSender.AGENT == "agent"
        assert MessageSender.SYSTEM == "system"
    
    def test_relationship_stage_enum(self):
        """Test RelationshipStage enum"""
        assert RelationshipStage.STRANGER == "stranger"
        assert RelationshipStage.ACQUAINTANCE == "acquaintance"
        assert RelationshipStage.FRIEND == "friend"
        assert RelationshipStage.CLOSE_FRIEND == "close_friend"
        assert RelationshipStage.ROMANTIC_INTEREST == "romantic_interest"
        assert RelationshipStage.PARTNER == "partner"
        assert RelationshipStage.INTIMATE_PARTNER == "intimate_partner"
    
    def test_mood_type_enum(self):
        """Test MoodType enum"""
        assert MoodType.HAPPY == "happy"
        assert MoodType.SAD == "sad"
        assert MoodType.EXCITED == "excited"
        assert MoodType.CALM == "calm"
        assert MoodType.ANXIOUS == "anxious"
        assert MoodType.ANGRY == "angry"
        assert MoodType.LOVING == "loving"
        assert MoodType.PLAYFUL == "playful"
        assert MoodType.SERIOUS == "serious"
        assert MoodType.NEUTRAL == "neutral"
    
    def test_memory_type_enum(self):
        """Test MemoryType enum"""
        assert MemoryType.CONVERSATION == "conversation"
        assert MemoryType.PERSONALITY == "personality"
        assert MemoryType.RELATIONSHIP == "relationship"
        assert MemoryType.PREFERENCE == "preference"
        assert MemoryType.EVENT == "event"
        assert MemoryType.FACT == "fact"

class TestModelSerialization:
    """Test model serialization and deserialization"""
    
    def test_personality_dict_conversion(self):
        """Test personality to/from dict conversion"""
        personality = PersonalityProfile(
            openness=0.8,
            extraversion=0.9,
            humor=0.7
        )
        
        # Convert to dict
        personality_dict = personality.dict()
        
        assert personality_dict['openness'] == 0.8
        assert personality_dict['extraversion'] == 0.9
        assert personality_dict['humor'] == 0.7
        
        # Create from dict
        new_personality = PersonalityProfile(**personality_dict)
        
        assert new_personality.openness == 0.8
        assert new_personality.extraversion == 0.9
        assert new_personality.humor == 0.7
    
    def test_agent_dict_conversion(self):
        """Test agent to/from dict conversion"""
        agent = AgentProfile(
            name="Test Agent",
            nsfw_enabled=True
        )
        
        # Convert to dict
        agent_dict = agent.dict()
        
        assert agent_dict['name'] == "Test Agent"
        assert agent_dict['nsfw_enabled'] is True
        assert 'personality' in agent_dict
        assert 'appearance' in agent_dict
        assert 'voice' in agent_dict
        
        # Create from dict
        new_agent = AgentProfile(**agent_dict)
        
        assert new_agent.name == "Test Agent"
        assert new_agent.nsfw_enabled is True
        assert isinstance(new_agent.personality, PersonalityProfile)
        assert isinstance(new_agent.appearance, AppearanceProfile)
        assert isinstance(new_agent.voice, VoiceProfile)

if __name__ == '__main__':
    pytest.main([__file__, '-v'])