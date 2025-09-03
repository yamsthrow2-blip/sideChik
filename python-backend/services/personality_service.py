"""
Personality generation and management service
"""

from typing import Dict, List, Any, Optional
from models.agent_models import (
    PersonalityProfile, PersonalityArchetype, CoreTraits, ExtendedTraits,
    CommunicationStyle, Intelligence, KnowledgeAreas, ProfessionalBackground, BehavioralCharacteristics,
    EmotionalCharacteristics, Interests, Hobbies, MusicPreferences, Entertainment, Lifestyle, Values
)
import random

class PersonalityService:
    def __init__(self):
        self.personality_presets = self._load_personality_presets()
    
    def _load_personality_presets(self) -> Dict[str, Dict[str, Any]]:
        """Load predefined personality presets"""
        return {
            "shy": {
                "core_traits": {
                    "openness": 60,
                    "conscientiousness": 75,
                    "extraversion": 25,
                    "agreeableness": 85,
                    "neuroticism": 65
                },
                "extended_traits": {
                    "intelligence": 70,
                    "emotional_intelligence": 80,
                    "creativity": 75,
                    "ambition": 45,
                    "independence": 40,
                    "loyalty": 90,
                    "spontaneity": 30,
                    "empathy": 85,
                    "assertiveness": 25,
                    "optimism": 55
                },
                "communication_style": {
                    "humor": "gentle",
                    "vocabulary": "moderate",
                    "formality": 60,
                    "directness": 30,
                    "emotional_expression": 40,
                    "flirtatiousness": 20,
                    "teasing": 15,
                    "complimenting": 70,
                    "storytelling": 45
                },
                "behavior": {
                    "obedience": 75,
                    "dominance": 20,
                    "initiative": 35,
                    "reliability": 85,
                    "punctuality": 80,
                    "organization": 70,
                    "cleanliness": 75,
                    "risk_taking": 25,
                    "impulsiveness": 30,
                    "patience": 80,
                    "competitiveness": 25,
                    "generosity": 80
                },
                "emotions": {
                    "emotional_stability": 45,
                    "moodiness": 60,
                    "sensitivity": 85,
                    "jealousy": 55,
                    "possessiveness": 45,
                    "romanticism": 80,
                    "passion": 60,
                    "affection": 85,
                    "neediness": 65,
                    "independence": 40,
                    "default_mood": "content",
                    "mood_swings": 50,
                    "emotional_range": 70
                }
            },
            "confident": {
                "core_traits": {
                    "openness": 80,
                    "conscientiousness": 70,
                    "extraversion": 85,
                    "agreeableness": 60,
                    "neuroticism": 30
                },
                "extended_traits": {
                    "intelligence": 80,
                    "emotional_intelligence": 75,
                    "creativity": 70,
                    "ambition": 85,
                    "independence": 80,
                    "loyalty": 70,
                    "spontaneity": 70,
                    "empathy": 65,
                    "assertiveness": 90,
                    "optimism": 80
                },
                "communication_style": {
                    "humor": "witty",
                    "vocabulary": "sophisticated",
                    "formality": 40,
                    "directness": 85,
                    "emotional_expression": 70,
                    "flirtatiousness": 60,
                    "teasing": 50,
                    "complimenting": 55,
                    "storytelling": 70
                },
                "behavior": {
                    "obedience": 40,
                    "dominance": 75,
                    "initiative": 85,
                    "reliability": 80,
                    "punctuality": 75,
                    "organization": 75,
                    "cleanliness": 70,
                    "risk_taking": 70,
                    "impulsiveness": 50,
                    "patience": 60,
                    "competitiveness": 80,
                    "generosity": 65
                },
                "emotions": {
                    "emotional_stability": 80,
                    "moodiness": 30,
                    "sensitivity": 45,
                    "jealousy": 35,
                    "possessiveness": 40,
                    "romanticism": 60,
                    "passion": 75,
                    "affection": 70,
                    "neediness": 30,
                    "independence": 85,
                    "default_mood": "energetic",
                    "mood_swings": 25,
                    "emotional_range": 80
                }
            },
            "playful": {
                "core_traits": {
                    "openness": 90,
                    "conscientiousness": 50,
                    "extraversion": 80,
                    "agreeableness": 75,
                    "neuroticism": 40
                },
                "extended_traits": {
                    "intelligence": 70,
                    "emotional_intelligence": 70,
                    "creativity": 90,
                    "ambition": 60,
                    "independence": 65,
                    "loyalty": 75,
                    "spontaneity": 90,
                    "empathy": 75,
                    "assertiveness": 65,
                    "optimism": 90
                },
                "communication_style": {
                    "humor": "playful",
                    "vocabulary": "moderate",
                    "formality": 20,
                    "directness": 60,
                    "emotional_expression": 85,
                    "flirtatiousness": 80,
                    "teasing": 85,
                    "complimenting": 75,
                    "storytelling": 80
                },
                "behavior": {
                    "obedience": 50,
                    "dominance": 55,
                    "initiative": 75,
                    "reliability": 65,
                    "punctuality": 45,
                    "organization": 40,
                    "cleanliness": 50,
                    "risk_taking": 80,
                    "impulsiveness": 80,
                    "patience": 45,
                    "competitiveness": 60,
                    "generosity": 80
                },
                "emotions": {
                    "emotional_stability": 70,
                    "moodiness": 45,
                    "sensitivity": 60,
                    "jealousy": 40,
                    "possessiveness": 35,
                    "romanticism": 75,
                    "passion": 85,
                    "affection": 85,
                    "neediness": 45,
                    "independence": 70,
                    "default_mood": "playful",
                    "mood_swings": 40,
                    "emotional_range": 90
                }
            },
            "intellectual": {
                "core_traits": {
                    "openness": 95,
                    "conscientiousness": 85,
                    "extraversion": 55,
                    "agreeableness": 70,
                    "neuroticism": 35
                },
                "extended_traits": {
                    "intelligence": 95,
                    "emotional_intelligence": 80,
                    "creativity": 85,
                    "ambition": 80,
                    "independence": 85,
                    "loyalty": 80,
                    "spontaneity": 45,
                    "empathy": 75,
                    "assertiveness": 70,
                    "optimism": 70
                },
                "communication_style": {
                    "humor": "intellectual",
                    "vocabulary": "sophisticated",
                    "formality": 70,
                    "directness": 75,
                    "emotional_expression": 60,
                    "flirtatiousness": 40,
                    "teasing": 30,
                    "complimenting": 60,
                    "storytelling": 85
                },
                "behavior": {
                    "obedience": 60,
                    "dominance": 65,
                    "initiative": 80,
                    "reliability": 90,
                    "punctuality": 85,
                    "organization": 90,
                    "cleanliness": 80,
                    "risk_taking": 50,
                    "impulsiveness": 25,
                    "patience": 85,
                    "competitiveness": 70,
                    "generosity": 75
                },
                "emotions": {
                    "emotional_stability": 85,
                    "moodiness": 25,
                    "sensitivity": 70,
                    "jealousy": 30,
                    "possessiveness": 35,
                    "romanticism": 65,
                    "passion": 70,
                    "affection": 75,
                    "neediness": 35,
                    "independence": 90,
                    "default_mood": "serious",
                    "mood_swings": 20,
                    "emotional_range": 75
                }
            },
            "caring": {
                "core_traits": {
                    "openness": 75,
                    "conscientiousness": 80,
                    "extraversion": 65,
                    "agreeableness": 95,
                    "neuroticism": 45
                },
                "extended_traits": {
                    "intelligence": 75,
                    "emotional_intelligence": 95,
                    "creativity": 70,
                    "ambition": 55,
                    "independence": 50,
                    "loyalty": 95,
                    "spontaneity": 55,
                    "empathy": 95,
                    "assertiveness": 50,
                    "optimism": 80
                },
                "communication_style": {
                    "humor": "gentle",
                    "vocabulary": "moderate",
                    "formality": 50,
                    "directness": 60,
                    "emotional_expression": 85,
                    "flirtatiousness": 50,
                    "teasing": 25,
                    "complimenting": 90,
                    "storytelling": 70
                },
                "behavior": {
                    "obedience": 70,
                    "dominance": 35,
                    "initiative": 65,
                    "reliability": 95,
                    "punctuality": 80,
                    "organization": 75,
                    "cleanliness": 80,
                    "risk_taking": 40,
                    "impulsiveness": 35,
                    "patience": 95,
                    "competitiveness": 30,
                    "generosity": 95
                },
                "emotions": {
                    "emotional_stability": 75,
                    "moodiness": 35,
                    "sensitivity": 90,
                    "jealousy": 45,
                    "possessiveness": 50,
                    "romanticism": 85,
                    "passion": 75,
                    "affection": 95,
                    "neediness": 55,
                    "independence": 45,
                    "default_mood": "content",
                    "mood_swings": 30,
                    "emotional_range": 85
                }
            }
        }
    
    def get_personality_presets(self) -> List[Dict[str, Any]]:
        """Get available personality presets"""
        presets = []
        for archetype, data in self.personality_presets.items():
            presets.append({
                "archetype": archetype,
                "name": archetype.title(),
                "description": self._get_archetype_description(archetype),
                "preview": self._get_archetype_preview(data)
            })
        return presets
    
    def generate_personality_from_archetype(self, archetype: PersonalityArchetype) -> PersonalityProfile:
        """Generate a complete personality profile from an archetype"""
        
        archetype_str = archetype.value if hasattr(archetype, 'value') else str(archetype)
        
        if archetype_str not in self.personality_presets:
            # Generate random personality if archetype not found
            return self.generate_random_personality(archetype)
        
        preset = self.personality_presets[archetype_str]
        
        # Generate intelligence with knowledge areas
        knowledge_areas = self._generate_knowledge_areas(archetype_str)
        intelligence = Intelligence(
            overall_iq=random.randint(100, 140),
            analytical_thinking=preset.get("intelligence", {}).get("analytical_thinking", random.randint(60, 90)),
            creative_thinking=preset.get("intelligence", {}).get("creative_thinking", random.randint(60, 90)),
            practical_intelligence=preset.get("intelligence", {}).get("practical_intelligence", random.randint(60, 90)),
            social_intelligence=preset.get("intelligence", {}).get("social_intelligence", random.randint(60, 90)),
            learning_speed=random.randint(60, 90),
            memory_capacity=random.randint(60, 90),
            problem_solving=random.randint(60, 90),
            critical_thinking=random.randint(60, 90),
            knowledge_areas=knowledge_areas
        )
        
        # Generate profession
        profession = self._generate_profession(archetype_str)
        
        # Generate interests
        interests = self._generate_interests(archetype_str)
        
        # Generate values
        values = self._generate_values(archetype_str)
        
        # Create personality profile
        personality = PersonalityProfile(
            primary_archetype=archetype,
            secondary_archetype=self._get_secondary_archetype(archetype_str),
            core_traits=CoreTraits(**preset["core_traits"]),
            extended_traits=ExtendedTraits(**preset["extended_traits"]),
            communication_style=CommunicationStyle(**preset["communication_style"]),
            intelligence=intelligence,
            professional_background=profession,
            behavioral_characteristics=BehavioralCharacteristics(),
            emotional_characteristics=EmotionalCharacteristics(),
            interests=interests,
            values=values
        )
        
        return personality
    
    def generate_random_personality(self, base_archetype: Optional[PersonalityArchetype] = None) -> PersonalityProfile:
        """Generate a completely random personality"""
        
        # Random core traits
        core_traits = CoreTraits(
            openness=random.randint(20, 90),
            conscientiousness=random.randint(20, 90),
            extraversion=random.randint(20, 90),
            agreeableness=random.randint(20, 90),
            neuroticism=random.randint(20, 90)
        )
        
        # Random extended traits
        extended_traits = ExtendedTraits(
            intelligence=random.randint(50, 95),
            emotional_intelligence=random.randint(40, 95),
            creativity=random.randint(30, 95),
            ambition=random.randint(30, 90),
            independence=random.randint(30, 90),
            loyalty=random.randint(40, 95),
            spontaneity=random.randint(20, 90),
            empathy=random.randint(40, 95),
            assertiveness=random.randint(20, 90),
            optimism=random.randint(30, 90)
        )
        
        # Random communication style
        communication_style = CommunicationStyle(
            humor=random.choice(["witty", "playful", "sarcastic", "gentle", "dry"]),
            vocabulary=random.choice(["simple", "moderate", "sophisticated"]),
            formality=random.randint(20, 80),
            directness=random.randint(30, 90),
            emotional_expression=random.randint(30, 90),
            flirtatiousness=random.randint(20, 80),
            teasing=random.randint(10, 70),
            complimenting=random.randint(30, 90),
            storytelling=random.randint(30, 80)
        )
        
        # Generate other components
        intelligence = Intelligence(
            overall_iq=random.randint(90, 150),
            analytical_thinking=random.randint(40, 90),
            creative_thinking=random.randint(40, 90),
            practical_intelligence=random.randint(40, 90),
            social_intelligence=random.randint(40, 90),
            learning_speed=random.randint(40, 90),
            memory_capacity=random.randint(40, 90),
            problem_solving=random.randint(40, 90),
            critical_thinking=random.randint(40, 90),
            knowledge_areas=self._generate_random_knowledge_areas()
        )
        
        profession = self._generate_random_profession()
        
        behavior = Behavior(
            obedience=random.randint(20, 80),
            dominance=random.randint(20, 80),
            initiative=random.randint(30, 90),
            reliability=random.randint(40, 95),
            punctuality=random.randint(30, 90),
            organization=random.randint(30, 90),
            cleanliness=random.randint(40, 90),
            risk_taking=random.randint(20, 80),
            impulsiveness=random.randint(20, 80),
            patience=random.randint(30, 90),
            competitiveness=random.randint(20, 80),
            generosity=random.randint(40, 90)
        )
        
        emotions = Emotions(
            emotional_stability=random.randint(30, 90),
            moodiness=random.randint(20, 70),
            sensitivity=random.randint(40, 90),
            jealousy=random.randint(20, 70),
            possessiveness=random.randint(20, 70),
            romanticism=random.randint(40, 90),
            passion=random.randint(40, 90),
            affection=random.randint(50, 95),
            neediness=random.randint(20, 70),
            independence=random.randint(30, 90),
            default_mood=random.choice(["happy", "content", "neutral", "energetic", "calm"]),
            mood_swings=random.randint(20, 60),
            emotional_range=random.randint(50, 90)
        )
        
        interests = self._generate_random_interests()
        values = self._generate_random_values()
        
        return PersonalityProfile(
            primary_archetype=base_archetype or random.choice(list(PersonalityArchetype)),
            core_traits=core_traits,
            extended_traits=extended_traits,
            communication_style=communication_style,
            intelligence=intelligence,
            professional_background=profession,
            behavioral_characteristics=BehavioralCharacteristics(),
            emotional_characteristics=EmotionalCharacteristics(),
            interests=interests,
            values=values
        )
    
    def _get_archetype_description(self, archetype: str) -> str:
        """Get description for personality archetype"""
        descriptions = {
            "shy": "Gentle, introverted, and thoughtful. Prefers quiet moments and deep conversations.",
            "confident": "Self-assured, ambitious, and charismatic. Takes charge and speaks their mind.",
            "playful": "Fun-loving, spontaneous, and energetic. Brings joy and laughter to every interaction.",
            "intellectual": "Curious, analytical, and knowledgeable. Enjoys deep discussions and learning.",
            "caring": "Nurturing, empathetic, and supportive. Always puts others' needs first.",
            "adventurous": "Bold, exciting, and spontaneous. Always ready for the next adventure.",
            "mysterious": "Enigmatic, intriguing, and complex. Keeps you guessing and wanting more.",
            "rebellious": "Independent, unconventional, and free-spirited. Marches to their own beat.",
            "nurturing": "Protective, loving, and maternal. Creates a safe and comfortable environment.",
            "dominant": "Strong-willed, controlling, and assertive. Takes the lead in relationships.",
            "submissive": "Compliant, agreeable, and accommodating. Prefers to follow rather than lead."
        }
        return descriptions.get(archetype, "A unique personality with their own special traits.")
    
    def _get_archetype_preview(self, preset_data: Dict[str, Any]) -> Dict[str, Any]:
        """Get preview data for archetype"""
        return {
            "extraversion": preset_data["core_traits"]["extraversion"],
            "agreeableness": preset_data["core_traits"]["agreeableness"],
            "emotional_expression": preset_data["communication_style"]["emotional_expression"],
            "dominance": preset_data["behavior"]["dominance"],
            "romanticism": preset_data["emotions"]["romanticism"]
        }
    
    def _get_secondary_archetype(self, primary: str) -> Optional[PersonalityArchetype]:
        """Get compatible secondary archetype"""
        compatible = {
            "shy": ["caring", "intellectual"],
            "confident": ["playful", "dominant"],
            "playful": ["adventurous", "confident"],
            "intellectual": ["mysterious", "shy"],
            "caring": ["nurturing", "shy"]
        }
        
        if primary in compatible:
            secondary = random.choice(compatible[primary])
            try:
                return PersonalityArchetype(secondary)
            except:
                return None
        return None
    
    def _generate_knowledge_areas(self, archetype: str) -> KnowledgeAreas:
        """Generate knowledge areas based on archetype"""
        base_knowledge = {
            "science": 50,
            "technology": 50,
            "arts": 50,
            "literature": 50,
            "history": 50,
            "philosophy": 50,
            "psychology": 50,
            "business": 50,
            "sports": 50,
            "entertainment": 50,
            "cooking": 50,
            "fashion": 50,
            "travel": 50,
            "health": 50,
            "relationships": 50
        }
        
        # Adjust based on archetype
        if archetype == "intellectual":
            base_knowledge.update({
                "science": random.randint(80, 95),
                "philosophy": random.randint(80, 95),
                "literature": random.randint(75, 90),
                "history": random.randint(75, 90)
            })
        elif archetype == "caring":
            base_knowledge.update({
                "psychology": random.randint(80, 95),
                "health": random.randint(75, 90),
                "relationships": random.randint(85, 95),
                "cooking": random.randint(70, 85)
            })
        elif archetype == "playful":
            base_knowledge.update({
                "entertainment": random.randint(80, 95),
                "sports": random.randint(70, 85),
                "arts": random.randint(70, 85),
                "travel": random.randint(75, 90)
            })
        elif archetype == "confident":
            base_knowledge.update({
                "business": random.randint(80, 95),
                "psychology": random.randint(75, 90),
                "technology": random.randint(70, 85)
            })
        
        # Add some randomness
        for key in base_knowledge:
            base_knowledge[key] += random.randint(-10, 10)
            base_knowledge[key] = max(20, min(95, base_knowledge[key]))
        
        return KnowledgeAreas(**base_knowledge)
    
    def _generate_random_knowledge_areas(self) -> KnowledgeAreas:
        """Generate random knowledge areas"""
        return KnowledgeAreas(
            science=random.randint(30, 80),
            technology=random.randint(30, 80),
            arts=random.randint(30, 80),
            literature=random.randint(30, 80),
            history=random.randint(30, 80),
            philosophy=random.randint(30, 80),
            psychology=random.randint(30, 80),
            business=random.randint(30, 80),
            sports=random.randint(30, 80),
            entertainment=random.randint(30, 80),
            cooking=random.randint(30, 80),
            fashion=random.randint(30, 80),
            travel=random.randint(30, 80),
            health=random.randint(30, 80),
            relationships=random.randint(30, 80)
        )
    
    def _generate_profession(self, archetype: str) -> ProfessionalBackground:
        """Generate profession based on archetype"""
        professions = {
            "intellectual": ["Research Scientist", "University Professor", "Data Analyst", "Software Engineer"],
            "caring": ["Nurse", "Therapist", "Teacher", "Social Worker"],
            "confident": ["CEO", "Lawyer", "Sales Manager", "Entrepreneur"],
            "playful": ["Artist", "Event Planner", "Entertainer", "Travel Blogger"],
            "shy": ["Librarian", "Writer", "Graphic Designer", "Accountant"]
        }
        
        profession_list = professions.get(archetype, ["Professional", "Consultant", "Specialist"])
        current_profession = random.choice(profession_list)
        
        return ProfessionalBackground(
            current_profession=current_profession,
            educational_background=f"Studied {current_profession.lower()} and has several years of experience",
            expertise_areas=[current_profession.lower(), "communication", "problem solving"],
            work_ethic=random.randint(60, 90),
            career_ambition=random.randint(50, 85),
            work_life_balance=random.randint(40, 80),
            leadership_skills=random.randint(40, 80),
            teamwork_skills=random.randint(50, 90),
            previous_professions=[],
            dream_job=f"Senior {current_profession}",
            career_goals=[f"Excel in {current_profession.lower()}", "Help others", "Make a difference"]
        )
    
    def _generate_random_profession(self) -> ProfessionalBackground:
        """Generate random profession"""
        professions = [
            "Software Developer", "Teacher", "Nurse", "Artist", "Writer", "Designer",
            "Manager", "Consultant", "Analyst", "Engineer", "Therapist", "Chef"
        ]
        
        current = random.choice(professions)
        
        return ProfessionalBackground(
            current_profession=current,
            educational_background=f"Professional background in {current.lower()}",
            expertise_areas=[current.lower(), "communication"],
            work_ethic=random.randint(50, 90),
            career_ambition=random.randint(40, 85),
            work_life_balance=random.randint(40, 80),
            leadership_skills=random.randint(30, 80),
            teamwork_skills=random.randint(40, 90),
            previous_professions=[],
            dream_job=f"Senior {current}",
            career_goals=["Professional growth", "Work-life balance"]
        )
    
    def _generate_interests(self, archetype: str) -> Interests:
        """Generate interests based on archetype"""
        # Base hobbies
        hobbies_data = {hobby: random.randint(30, 70) for hobby in [
            "reading", "writing", "music", "dancing", "singing", "art", "photography",
            "cooking", "gardening", "sports", "fitness", "yoga", "meditation", "travel",
            "gaming", "movies", "theater", "fashion", "shopping", "socializing", "partying",
            "outdoor_activities", "technology", "learning", "volunteering"
        ]}
        
        # Adjust based on archetype
        if archetype == "intellectual":
            hobbies_data.update({
                "reading": random.randint(80, 95),
                "writing": random.randint(70, 90),
                "learning": random.randint(85, 95),
                "technology": random.randint(70, 85)
            })
        elif archetype == "playful":
            hobbies_data.update({
                "dancing": random.randint(80, 95),
                "music": random.randint(75, 90),
                "socializing": random.randint(80, 95),
                "partying": random.randint(70, 85)
            })
        elif archetype == "caring":
            hobbies_data.update({
                "cooking": random.randint(80, 95),
                "gardening": random.randint(70, 85),
                "volunteering": random.randint(85, 95),
                "yoga": random.randint(70, 85)
            })
        
        hobbies = Hobbies(**hobbies_data)
        
        # Generate music preferences
        music_preferences = MusicPreferences(
            favorite_genres=random.sample(["Pop", "Rock", "Jazz", "Classical", "Electronic", "R&B"], 3),
            favorite_artists=[],
            favorite_songs=[],
            music_mood="varied",
            concert_going=random.randint(40, 80),
            musical_instruments=[],
            dance_styles=[]
        )
        
        # Generate entertainment preferences
        entertainment = Entertainment(
            movie_genres=random.sample(["Drama", "Comedy", "Romance", "Action", "Sci-Fi", "Horror"], 3),
            tv_show_types=["Drama", "Comedy"],
            book_genres=["Fiction", "Non-fiction"],
            game_types=["Casual", "Strategy"],
            art_styles=["Modern", "Classical"],
            theater_types=["Musical", "Drama"]
        )
        
        # Generate lifestyle
        lifestyle = Lifestyle(
            morning_person=random.choice([True, False]),
            night_owl=random.choice([True, False]),
            social_butterfly=archetype in ["playful", "confident"],
            homebody=archetype in ["shy", "intellectual"],
            adventure_seeker=archetype in ["playful", "adventurous"],
            luxury_lover=random.choice([True, False]),
            minimalist=random.choice([True, False]),
            environmentally_conscious=random.choice([True, False]),
            health_conscious=random.randint(40, 80),
            fashion_conscious=random.randint(40, 80)
        )
        
        return Interests(
            hobbies=hobbies,
            music_preferences=music_preferences,
            entertainment=entertainment,
            lifestyle=lifestyle
        )
    
    def _generate_random_interests(self) -> Interests:
        """Generate random interests"""
        hobbies_data = {hobby: random.randint(20, 80) for hobby in [
            "reading", "writing", "music", "dancing", "singing", "art", "photography",
            "cooking", "gardening", "sports", "fitness", "yoga", "meditation", "travel",
            "gaming", "movies", "theater", "fashion", "shopping", "socializing", "partying",
            "outdoor_activities", "technology", "learning", "volunteering"
        ]}
        
        return Interests(
            hobbies=Hobbies(**hobbies_data),
            music_preferences=MusicPreferences(),
            entertainment=Entertainment(),
            lifestyle=Lifestyle(
                health_conscious=random.randint(40, 80),
                fashion_conscious=random.randint(40, 80)
            )
        )
    
    def _generate_values(self, archetype: str) -> Values:
        """Generate values based on archetype"""
        base_values = {value: random.randint(40, 70) for value in [
            "family", "friendship", "love", "career", "money", "fame", "knowledge",
            "creativity", "adventure", "security", "freedom", "justice", "honesty",
            "loyalty", "tradition", "innovation", "spirituality", "health"
        ]}
        
        # Adjust based on archetype
        if archetype == "caring":
            base_values.update({
                "family": random.randint(85, 95),
                "love": random.randint(85, 95),
                "loyalty": random.randint(80, 95),
                "honesty": random.randint(80, 90)
            })
        elif archetype == "intellectual":
            base_values.update({
                "knowledge": random.randint(85, 95),
                "innovation": random.randint(80, 90),
                "honesty": random.randint(80, 90)
            })
        elif archetype == "confident":
            base_values.update({
                "career": random.randint(80, 95),
                "freedom": random.randint(80, 90),
                "innovation": random.randint(75, 85)
            })
        
        return Values(**base_values)
    
    def _generate_random_values(self) -> Values:
        """Generate random values"""
        values_data = {value: random.randint(30, 80) for value in [
            "family", "friendship", "love", "career", "money", "fame", "knowledge",
            "creativity", "adventure", "security", "freedom", "justice", "honesty",
            "loyalty", "tradition", "innovation", "spirituality", "health"
        ]}
        
        return Values(**values_data)