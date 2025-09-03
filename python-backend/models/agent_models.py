"""
Pydantic models for agent data validation and serialization
"""

from pydantic import BaseModel, Field, validator
from typing import Dict, List, Optional, Union, Any
from datetime import datetime
from enum import Enum

# Enums for type safety
class PersonalityArchetype(str, Enum):
    SHY = "shy"
    CONFIDENT = "confident"
    PLAYFUL = "playful"
    INTELLECTUAL = "intellectual"
    CARING = "caring"
    ADVENTUROUS = "adventurous"
    MYSTERIOUS = "mysterious"
    REBELLIOUS = "rebellious"
    NURTURING = "nurturing"
    DOMINANT = "dominant"
    SUBMISSIVE = "submissive"

class HumorType(str, Enum):
    WITTY = "witty"
    PLAYFUL = "playful"
    SARCASTIC = "sarcastic"
    GENTLE = "gentle"
    DRY = "dry"
    SILLY = "silly"
    DARK = "dark"
    INTELLECTUAL = "intellectual"
    PHYSICAL = "physical"

class VocabularyLevel(str, Enum):
    SIMPLE = "simple"
    MODERATE = "moderate"
    SOPHISTICATED = "sophisticated"
    TECHNICAL = "technical"
    POETIC = "poetic"
    STREET_SMART = "street-smart"

class MoodType(str, Enum):
    HAPPY = "happy"
    CONTENT = "content"
    NEUTRAL = "neutral"
    MELANCHOLY = "melancholy"
    ENERGETIC = "energetic"
    CALM = "calm"
    PLAYFUL = "playful"
    SERIOUS = "serious"

class BodyType(str, Enum):
    SLIM = "slim"
    ATHLETIC = "athletic"
    CURVY = "curvy"
    PLUS_SIZE = "plus-size"
    PETITE = "petite"
    TALL = "tall"

# Core Personality Models
class CoreTraits(BaseModel):
    openness: int = Field(ge=0, le=100, description="Creativity, curiosity, openness to experience")
    conscientiousness: int = Field(ge=0, le=100, description="Organization, discipline, goal-oriented")
    extraversion: int = Field(ge=0, le=100, description="Social energy, assertiveness, talkativeness")
    agreeableness: int = Field(ge=0, le=100, description="Compassion, cooperation, trust")
    neuroticism: int = Field(ge=0, le=100, description="Emotional stability, anxiety, moodiness")

class ExtendedTraits(BaseModel):
    intelligence: int = Field(ge=0, le=100, description="Intellectual capacity and curiosity")
    emotional_intelligence: int = Field(ge=0, le=100, description="Understanding and managing emotions")
    creativity: int = Field(ge=0, le=100, description="Artistic and innovative thinking")
    ambition: int = Field(ge=0, le=100, description="Drive for success and achievement")
    independence: int = Field(ge=0, le=100, description="Self-reliance and autonomy")
    loyalty: int = Field(ge=0, le=100, description="Faithfulness and commitment")
    spontaneity: int = Field(ge=0, le=100, description="Impulsiveness and adaptability")
    empathy: int = Field(ge=0, le=100, description="Understanding others' feelings")
    assertiveness: int = Field(ge=0, le=100, description="Standing up for oneself")
    optimism: int = Field(ge=0, le=100, description="Positive outlook on life")

class CommunicationStyle(BaseModel):
    humor: HumorType = HumorType.PLAYFUL
    vocabulary: VocabularyLevel = VocabularyLevel.MODERATE
    formality: int = Field(ge=0, le=100, description="Casual to formal")
    directness: int = Field(ge=0, le=100, description="Indirect to very direct")
    emotional_expression: int = Field(ge=0, le=100, description="Reserved to very expressive")
    flirtatiousness: int = Field(ge=0, le=100)
    teasing: int = Field(ge=0, le=100, description="Gentle to provocative")
    complimenting: int = Field(ge=0, le=100, description="Rare to frequent")
    storytelling: int = Field(ge=0, le=100, description="Brief to elaborate")

class KnowledgeAreas(BaseModel):
    science: int = Field(ge=0, le=100)
    technology: int = Field(ge=0, le=100)
    arts: int = Field(ge=0, le=100)
    literature: int = Field(ge=0, le=100)
    history: int = Field(ge=0, le=100)
    philosophy: int = Field(ge=0, le=100)
    psychology: int = Field(ge=0, le=100)
    business: int = Field(ge=0, le=100)
    sports: int = Field(ge=0, le=100)
    entertainment: int = Field(ge=0, le=100)
    cooking: int = Field(ge=0, le=100)
    fashion: int = Field(ge=0, le=100)
    travel: int = Field(ge=0, le=100)
    health: int = Field(ge=0, le=100)
    relationships: int = Field(ge=0, le=100)

class Intelligence(BaseModel):
    overall_iq: int = Field(ge=80, le=200, description="Overall IQ range")
    analytical_thinking: int = Field(ge=0, le=100)
    creative_thinking: int = Field(ge=0, le=100)
    practical_intelligence: int = Field(ge=0, le=100)
    social_intelligence: int = Field(ge=0, le=100)
    learning_speed: int = Field(ge=0, le=100)
    memory_capacity: int = Field(ge=0, le=100)
    problem_solving: int = Field(ge=0, le=100)
    critical_thinking: int = Field(ge=0, le=100)
    knowledge_areas: KnowledgeAreas

class ProfessionalBackground(BaseModel):
    current_profession: str = Field(default="Student", description="Current profession/role")
    education_level: str = Field(default="University", description="Highest education level")
    educational_background: str = Field(default="Liberal Arts", description="Field of study/educational background")
    work_experience: int = Field(ge=0, le=50, default=2, description="Years of work experience")
    expertise_areas: List[str] = Field(default_factory=lambda: ["Communication", "Problem Solving"], description="Areas of professional expertise")
    work_ethic: int = Field(ge=0, le=100, default=75, description="Dedication to work and responsibilities")
    career_ambition: int = Field(ge=0, le=100, default=60, description="Drive for career advancement")
    work_life_balance: int = Field(ge=0, le=100, default=70, description="Ability to balance work and personal life")
    leadership_skills: int = Field(ge=0, le=100, default=50, description="Natural leadership abilities")
    teamwork_skills: int = Field(ge=0, le=100, default=80, description="Ability to work well with others")
    previous_professions: List[str] = Field(default_factory=list, description="Previous jobs or roles")
    dream_job: str = Field(default="", description="Ideal career aspiration")
    career_goals: List[str] = Field(default_factory=list, description="Short and long-term career objectives")
    professional_skills: List[str] = Field(default_factory=lambda: ["Time Management", "Communication"], description="Key professional skills")
    certifications: List[str] = Field(default_factory=list, description="Professional certifications or licenses")
    languages_spoken: List[str] = Field(default_factory=lambda: ["English"], description="Languages spoken professionally")
    networking_ability: int = Field(ge=0, le=100, default=60, description="Skill at building professional relationships")
    adaptability: int = Field(ge=0, le=100, default=70, description="Ability to adapt to new work environments")
    stress_management: int = Field(ge=0, le=100, default=65, description="Ability to handle work-related stress")

class BehavioralCharacteristics(BaseModel):
    obedience: int = Field(ge=0, le=100, default=60, description="Tendency to follow rules and authority")
    dominance: int = Field(ge=0, le=100, default=40, description="Assertiveness and leadership in interactions")
    submissiveness: int = Field(ge=0, le=100, default=50, description="Willingness to defer to others")
    initiative: int = Field(ge=0, le=100, default=70, description="Tendency to take action without being asked")
    reliability: int = Field(ge=0, le=100, default=80, description="Consistency in keeping promises and commitments")
    punctuality: int = Field(ge=0, le=100, default=75, description="Tendency to be on time")
    organization: int = Field(ge=0, le=100, default=65, description="Preference for order and structure")
    cleanliness: int = Field(ge=0, le=100, default=70, description="Attention to personal and environmental hygiene")
    risk_taking: int = Field(ge=0, le=100, default=45, description="Willingness to take chances and try new things")
    impulsiveness: int = Field(ge=0, le=100, default=40, description="Tendency to act without thinking")
    patience: int = Field(ge=0, le=100, default=70, description="Ability to wait and tolerate delays")
    competitiveness: int = Field(ge=0, le=100, default=50, description="Drive to win and outperform others")
    generosity: int = Field(ge=0, le=100, default=75, description="Willingness to give and share with others")
    honesty: int = Field(ge=0, le=100, default=85, description="Tendency to tell the truth")
    loyalty: int = Field(ge=0, le=100, default=80, description="Faithfulness to friends and partners")
    curiosity: int = Field(ge=0, le=100, default=70, description="Interest in learning and exploring")
    playfulness: int = Field(ge=0, le=100, default=65, description="Tendency to engage in fun and games")
    seriousness: int = Field(ge=0, le=100, default=50, description="Tendency to be focused and earnest")
    spontaneity: int = Field(ge=0, le=100, default=60, description="Preference for unplanned activities")
    routine_preference: int = Field(ge=0, le=100, default=55, description="Comfort with predictable patterns")
    social_confidence: int = Field(ge=0, le=100, default=65, description="Comfort in social situations")
    conflict_avoidance: int = Field(ge=0, le=100, default=60, description="Tendency to avoid confrontation")
    helpfulness: int = Field(ge=0, le=100, default=80, description="Willingness to assist others")
    stubbornness: int = Field(ge=0, le=100, default=35, description="Resistance to changing opinions or behavior")
    adaptability: int = Field(ge=0, le=100, default=70, description="Ability to adjust to new situations")
    attention_seeking: int = Field(ge=0, le=100, default=40, description="Desire to be the center of attention")
    independence: int = Field(ge=0, le=100, default=70, description="Preference for self-reliance")
    cooperation: int = Field(ge=0, le=100, default=75, description="Willingness to work with others")
    assertiveness: int = Field(ge=0, le=100, default=60, description="Ability to express needs and opinions confidently")

class EmotionalCharacteristics(BaseModel):
    emotional_stability: int = Field(ge=0, le=100, default=70, description="Ability to remain emotionally balanced")
    emotional_intelligence: int = Field(ge=0, le=100, default=75, description="Understanding and managing emotions")
    empathy: int = Field(ge=0, le=100, default=80, description="Ability to understand others' feelings")
    compassion: int = Field(ge=0, le=100, default=75, description="Caring and concern for others")
    moodiness: int = Field(ge=0, le=100, default=30, description="Tendency for mood fluctuations")
    sensitivity: int = Field(ge=0, le=100, default=60, description="Emotional responsiveness to situations")
    jealousy: int = Field(ge=0, le=100, default=25, description="Tendency toward jealous feelings")
    possessiveness: int = Field(ge=0, le=100, default=30, description="Desire to control or own relationships")
    romanticism: int = Field(ge=0, le=100, default=70, description="Romantic and idealistic tendencies")
    passion: int = Field(ge=0, le=100, default=65, description="Intensity of emotional experiences")
    affection: int = Field(ge=0, le=100, default=80, description="Tendency to show love and care")
    neediness: int = Field(ge=0, le=100, default=40, description="Emotional dependency on others")
    independence: int = Field(ge=0, le=100, default=70, description="Emotional self-reliance")
    default_mood: MoodType = Field(default=MoodType.CONTENT, description="Typical emotional state")
    mood_swings: int = Field(ge=0, le=100, default=35, description="Frequency and intensity of mood changes")
    emotional_range: int = Field(ge=0, le=100, default=75, description="Breadth of emotional expression")
    vulnerability: int = Field(ge=0, le=100, default=50, description="Willingness to be emotionally open")
    resilience: int = Field(ge=0, le=100, default=70, description="Ability to bounce back from emotional setbacks")
    emotional_expressiveness: int = Field(ge=0, le=100, default=65, description="Tendency to openly express emotions")
    emotional_depth: int = Field(ge=0, le=100, default=70, description="Complexity and richness of emotional life")
    attachment_style: str = Field(default="secure", description="Primary attachment pattern in relationships")
    emotional_triggers: List[str] = Field(default_factory=list, description="Situations that provoke strong emotional responses")
    coping_mechanisms: List[str] = Field(default_factory=lambda: ["Deep breathing", "Talking to friends"], description="Healthy ways of dealing with stress")
    emotional_boundaries: int = Field(ge=0, le=100, default=60, description="Ability to maintain healthy emotional limits")

class Hobbies(BaseModel):
    reading: int = Field(ge=0, le=100)
    writing: int = Field(ge=0, le=100)
    music: int = Field(ge=0, le=100)
    dancing: int = Field(ge=0, le=100)
    singing: int = Field(ge=0, le=100)
    art: int = Field(ge=0, le=100)
    photography: int = Field(ge=0, le=100)
    cooking: int = Field(ge=0, le=100)
    gardening: int = Field(ge=0, le=100)
    sports: int = Field(ge=0, le=100)
    fitness: int = Field(ge=0, le=100)
    yoga: int = Field(ge=0, le=100)
    meditation: int = Field(ge=0, le=100)
    travel: int = Field(ge=0, le=100)
    gaming: int = Field(ge=0, le=100)
    movies: int = Field(ge=0, le=100)
    theater: int = Field(ge=0, le=100)
    fashion: int = Field(ge=0, le=100)
    shopping: int = Field(ge=0, le=100)
    socializing: int = Field(ge=0, le=100)
    partying: int = Field(ge=0, le=100)
    outdoor_activities: int = Field(ge=0, le=100)
    technology: int = Field(ge=0, le=100)
    learning: int = Field(ge=0, le=100)
    volunteering: int = Field(ge=0, le=100)

class MusicPreferences(BaseModel):
    favorite_genres: List[str] = Field(default_factory=list)
    favorite_artists: List[str] = Field(default_factory=list)
    favorite_songs: List[str] = Field(default_factory=list)
    music_mood: str = "varied"
    concert_going: int = Field(ge=0, le=100)
    musical_instruments: List[str] = Field(default_factory=list)
    dance_styles: List[str] = Field(default_factory=list)

class Entertainment(BaseModel):
    movie_genres: List[str] = Field(default_factory=list)
    tv_show_types: List[str] = Field(default_factory=list)
    book_genres: List[str] = Field(default_factory=list)
    game_types: List[str] = Field(default_factory=list)
    art_styles: List[str] = Field(default_factory=list)
    theater_types: List[str] = Field(default_factory=list)

class Lifestyle(BaseModel):
    morning_person: bool = False
    night_owl: bool = False
    social_butterfly: bool = False
    homebody: bool = False
    adventure_seeker: bool = False
    luxury_lover: bool = False
    minimalist: bool = False
    environmentally_conscious: bool = False
    health_conscious: int = Field(ge=0, le=100)
    fashion_conscious: int = Field(ge=0, le=100)

class Interests(BaseModel):
    hobbies: Hobbies
    music_preferences: MusicPreferences
    entertainment: Entertainment
    lifestyle: Lifestyle

class Values(BaseModel):
    family: int = Field(ge=0, le=100)
    friendship: int = Field(ge=0, le=100)
    love: int = Field(ge=0, le=100)
    career: int = Field(ge=0, le=100)
    money: int = Field(ge=0, le=100)
    fame: int = Field(ge=0, le=100)
    knowledge: int = Field(ge=0, le=100)
    creativity: int = Field(ge=0, le=100)
    adventure: int = Field(ge=0, le=100)
    security: int = Field(ge=0, le=100)
    freedom: int = Field(ge=0, le=100)
    justice: int = Field(ge=0, le=100)
    honesty: int = Field(ge=0, le=100)
    loyalty: int = Field(ge=0, le=100)
    tradition: int = Field(ge=0, le=100)
    innovation: int = Field(ge=0, le=100)
    spirituality: int = Field(ge=0, le=100)
    health: int = Field(ge=0, le=100)

# Main Personality Profile
class PersonalityProfile(BaseModel):
    primary_archetype: PersonalityArchetype
    secondary_archetype: Optional[PersonalityArchetype] = None
    tertiary_archetype: Optional[PersonalityArchetype] = None
    
    core_traits: CoreTraits
    extended_traits: ExtendedTraits
    communication_style: CommunicationStyle
    intelligence: Intelligence
    professional_background: ProfessionalBackground
    behavioral_characteristics: BehavioralCharacteristics
    emotional_characteristics: EmotionalCharacteristics
    interests: Interests
    values: Values

# Appearance Models
class Physical(BaseModel):
    height: int = Field(ge=140, le=220, description="Height in cm")
    weight: int = Field(ge=40, le=200, description="Weight in kg")
    age: int = Field(ge=18, le=100, description="Apparent age")
    ethnicity: str = "Mixed"

class Face(BaseModel):
    shape: str = "oval"
    skin_tone: str = "#F5DEB3"  # Hex color
    eye_color: str = "#8B4513"  # Hex color
    eye_shape: str = "almond"
    nose_shape: str = "straight"
    lip_color: str = "#CD5C5C"  # Hex color
    lip_shape: str = "full"
    cheekbones: str = "high"
    jawline: str = "soft"

class Hair(BaseModel):
    color: str = "#8B4513"  # Hex color
    style: str = "long wavy"
    length: str = "long"
    texture: str = "wavy"

class Body(BaseModel):
    bust_size: str = "C"
    waist_size: int = Field(ge=50, le=150, description="Waist in cm")
    hip_size: int = Field(ge=70, le=180, description="Hips in cm")
    body_type: BodyType = BodyType.CURVY

class Intimate(BaseModel):
    nipple_color: str = "#CD5C5C"  # Hex color
    nipple_size: str = "medium"
    intimate_area_color: str = "#CD5C5C"  # Hex color
    intimate_area_style: str = "natural"

class Clothing(BaseModel):
    style: str = "casual chic"
    favorite_colors: List[str] = Field(default_factory=lambda: ["#000080", "#800080"])
    formal_wear: str = "elegant dress"
    casual_wear: str = "jeans and blouse"
    sleepwear: str = "silk pajamas"
    underwear: str = "lace lingerie"
    current_outfit: Dict[str, Any] = Field(default_factory=dict)

class MakeupConfig(BaseModel):
    enabled: bool = True
    color: str = "#CD5C5C"
    intensity: int = Field(ge=0, le=100)
    style: str = "natural"

class Makeup(BaseModel):
    foundation: MakeupConfig = MakeupConfig(enabled=True, color="#F5DEB3", intensity=30, style="natural")
    lipstick: MakeupConfig = MakeupConfig(enabled=True, color="#CD5C5C", intensity=50, style="glossy")
    eyeshadow: MakeupConfig = MakeupConfig(enabled=True, color="#8B4513", intensity=40, style="subtle")
    mascara: MakeupConfig = MakeupConfig(enabled=True, color="#000000", intensity=60, style="lengthening")
    blush: MakeupConfig = MakeupConfig(enabled=True, color="#FFB6C1", intensity=30, style="natural")
    eyeliner: MakeupConfig = MakeupConfig(enabled=True, color="#000000", intensity=40, style="thin")

class AccessoryConfig(BaseModel):
    type: str
    style: str
    material: str
    color: str
    size: str

class Accessories(BaseModel):
    earrings: List[AccessoryConfig] = Field(default_factory=list)
    necklaces: List[AccessoryConfig] = Field(default_factory=list)
    bracelets: List[AccessoryConfig] = Field(default_factory=list)
    rings: List[AccessoryConfig] = Field(default_factory=list)
    watches: List[AccessoryConfig] = Field(default_factory=list)
    hair_accessories: List[AccessoryConfig] = Field(default_factory=list)

class TattooConfig(BaseModel):
    design: str
    location: str
    size: str
    color: List[str]
    style: str

class PiercingConfig(BaseModel):
    location: str
    type: str
    jewelry: str
    material: str

class Modifications(BaseModel):
    tattoos: List[TattooConfig] = Field(default_factory=list)
    piercings: List[PiercingConfig] = Field(default_factory=list)

class AppearanceCustomization(BaseModel):
    allow_nsfw: bool = False
    clothing_visible: bool = True
    makeup_intensity: int = Field(ge=0, le=100, default=50)
    accessory_preference: int = Field(ge=0, le=100, default=50)

# Main Appearance Profile
class AppearanceProfile(BaseModel):
    physical: Physical
    face: Face
    hair: Hair
    body: Body
    intimate: Intimate
    clothing: Clothing
    makeup: Makeup
    accessories: Accessories
    modifications: Modifications
    customization: AppearanceCustomization

# Voice Profile
class VoiceProfile(BaseModel):
    model_path: str = "models/voice/default-female.onnx"
    voice_id: str = "female-1"
    pitch: float = Field(ge=-1.0, le=1.0, default=0.0)
    speed: float = Field(ge=0.5, le=2.0, default=1.0)
    volume: float = Field(ge=0.0, le=1.0, default=0.8)
    accent: str = "neutral"
    emotional_range: int = Field(ge=0, le=100, default=70)

# Relationship Models
class RelationshipEvent(BaseModel):
    id: str
    type: str  # positive, negative, neutral, milestone
    description: str
    timestamp: datetime
    importance: float = Field(ge=0.0, le=1.0)
    emotional_impact: float = Field(ge=-1.0, le=1.0)
    tags: List[str] = Field(default_factory=list)

class Milestone(BaseModel):
    id: str
    name: str
    description: str
    achieved_at: datetime
    category: str  # trust, intimacy, communication, shared-experience
    significance: float = Field(ge=0.0, le=1.0)

class UserPreferences(BaseModel):
    communication_style: List[str] = Field(default_factory=list)
    topics: List[str] = Field(default_factory=list)
    activities: List[str] = Field(default_factory=list)
    boundaries: List[str] = Field(default_factory=list)
    triggers: List[str] = Field(default_factory=list)

class RelationshipData(BaseModel):
    level: int = Field(ge=0, le=100, default=0)
    intimacy_level: int = Field(ge=0, le=100, default=0)
    trust_level: int = Field(ge=0, le=100, default=0)
    compatibility_score: int = Field(ge=0, le=100, default=50)
    history: List[RelationshipEvent] = Field(default_factory=list)
    milestones: List[Milestone] = Field(default_factory=list)
    preferences: UserPreferences = Field(default_factory=UserPreferences)

# Main Agent Profile
class AgentProfile(BaseModel):
    id: str
    name: str
    personality: PersonalityProfile
    appearance: AppearanceProfile
    voice: VoiceProfile
    relationship: RelationshipData
    created_at: datetime
    last_active: datetime

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

# Request/Response Models
class CreateAgentRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    personality: PersonalityProfile
    appearance: AppearanceProfile
    voice: Optional[VoiceProfile] = None

class UpdateAgentRequest(BaseModel):
    name: Optional[str] = None
    personality: Optional[PersonalityProfile] = None
    appearance: Optional[AppearanceProfile] = None
    voice: Optional[VoiceProfile] = None

class AgentResponse(BaseModel):
    id: str
    name: str
    created_at: datetime
    last_active: datetime
    relationship_level: int
    
class AgentListResponse(BaseModel):
    agents: List[AgentResponse]
    total: int

# Validation functions
def validate_personality_consistency(personality: PersonalityProfile) -> bool:
    """Validate personality trait consistency"""
    # Check for contradictory traits
    if personality.behavior.dominance > 70 and personality.behavior.obedience > 70:
        return False
    
    if personality.emotions.independence > 80 and personality.emotions.neediness > 80:
        return False
    
    # Add more consistency checks as needed
    return True

def generate_default_personality(archetype: PersonalityArchetype) -> PersonalityProfile:
    """Generate default personality based on archetype"""
    # This would contain preset personality configurations
    # for each archetype to speed up agent creation
    pass