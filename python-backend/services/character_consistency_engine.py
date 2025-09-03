"""
Character Consistency Engine for maintaining consistent appearance across image generations
"""

import json
import hashlib
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from pathlib import Path
import numpy as np

from models.database import get_db_manager, agent_dao
from models.agent_models import AgentProfile, AppearanceProfile

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CharacterConsistencyEngine:
    """
    Manages character consistency across image generations by:
    1. Maintaining consistent seeds per agent
    2. Enhancing prompts with appearance profile data
    3. Storing and retrieving character embeddings
    """
    
    def __init__(self):
        self.db_manager = get_db_manager()
        self.character_seeds: Dict[str, int] = {}
        self.character_embeddings: Dict[str, Any] = {}
        self.appearance_cache: Dict[str, AppearanceProfile] = {}
        
        # Character consistency settings
        self.seed_range = (1000, 999999)  # Range for generating seeds
        self.embedding_dimensions = 512   # Standard embedding size
        
        # Prompt enhancement templates
        self.appearance_templates = {
            'physical': "{age} year old {ethnicity} woman, {height}cm tall",
            'face': "{face_shape} face, {skin_tone} skin, {eye_color} {eye_shape} eyes, {nose_shape} nose, {lip_shape} {lip_color} lips",
            'hair': "{hair_length} {hair_texture} {hair_color} hair styled as {hair_style}",
            'body': "{body_type} body type, {bust_size} cup size",
            'clothing': "wearing {current_outfit}, {clothing_style} style",
            'makeup': "natural makeup with {lipstick_color} lipstick",
            'intimate': "{nipple_color} nipples, {intimate_area_style} intimate area"
        }
        
        # Load existing character data
        self._load_character_data()
    
    def _load_character_data(self):
        """Load existing character seeds and embeddings from database"""
        try:
            conn = self.db_manager.get_connection()
            
            # Load character seeds from generated_content metadata
            cursor = conn.execute("""
                SELECT agent_id, metadata 
                FROM generated_content 
                WHERE type = 'image' AND metadata IS NOT NULL
            """)
            
            for row in cursor.fetchall():
                agent_id = row['agent_id']
                try:
                    metadata = json.loads(row['metadata'])
                    if 'character_seed' in metadata:
                        self.character_seeds[agent_id] = metadata['character_seed']
                except (json.JSONDecodeError, KeyError):
                    continue
            
            # Load character embeddings from memory_embeddings
            cursor = conn.execute("""
                SELECT agent_id, embedding, context 
                FROM memory_embeddings 
                WHERE context LIKE '%character_embedding%'
            """)
            
            for row in cursor.fetchall():
                agent_id = row['agent_id']
                try:
                    context = json.loads(row['context']) if row['context'] else {}
                    if context.get('type') == 'character_embedding':
                        # Convert blob back to numpy array
                        embedding_data = np.frombuffer(row['embedding'], dtype=np.float32)
                        self.character_embeddings[agent_id] = embedding_data
                except (json.JSONDecodeError, ValueError):
                    continue
            
            logger.info(f"Loaded character data for {len(self.character_seeds)} agents")
            
        except Exception as e:
            logger.error(f"Failed to load character data: {e}")
        finally:
            conn.close()
    
    def get_character_seed(self, agent_id: str) -> int:
        """
        Get consistent seed for character image generation
        Creates a new seed if one doesn't exist
        """
        try:
            if agent_id not in self.character_seeds:
                # Generate deterministic seed based on agent ID
                seed_hash = hashlib.md5(agent_id.encode()).hexdigest()
                seed = int(seed_hash[:8], 16) % (self.seed_range[1] - self.seed_range[0]) + self.seed_range[0]
                
                self.character_seeds[agent_id] = seed
                
                # Store seed in database for persistence
                self._store_character_seed(agent_id, seed)
                
                logger.info(f"Generated new character seed {seed} for agent {agent_id}")
            
            return self.character_seeds[agent_id]
            
        except Exception as e:
            logger.error(f"Failed to get character seed for {agent_id}: {e}")
            # Return a fallback seed
            return 42
    
    def _store_character_seed(self, agent_id: str, seed: int):
        """Store character seed in database"""
        try:
            conn = self.db_manager.get_connection()
            
            # Store as a special generated_content entry
            seed_data = {
                'id': f"seed_{agent_id}_{datetime.now().isoformat()}",
                'agent_id': agent_id,
                'type': 'character_data',
                'file_path': '',  # No actual file for seed data
                'prompt': 'Character consistency seed',
                'settings': json.dumps({'seed': seed}),
                'created_at': datetime.now().isoformat(),
                'file_size': 0,
                'metadata': json.dumps({
                    'character_seed': seed,
                    'type': 'character_consistency',
                    'purpose': 'seed_storage'
                }),
                'nsfw': False,
                'favorite': False,
                'tags': json.dumps(['character', 'seed', 'consistency'])
            }
            
            placeholders = ', '.join(['?' for _ in seed_data])
            columns = ', '.join(seed_data.keys())
            conn.execute(
                f"INSERT OR REPLACE INTO generated_content ({columns}) VALUES ({placeholders})",
                list(seed_data.values())
            )
            
            conn.commit()
            
        except Exception as e:
            logger.error(f"Failed to store character seed: {e}")
        finally:
            conn.close()
    
    async def enhance_prompt(self, agent_id: str, base_prompt: str) -> str:
        """
        Enhance prompt with agent appearance profile data for consistency
        """
        try:
            # Get agent appearance profile
            appearance_profile = await self._get_appearance_profile(agent_id)
            if not appearance_profile:
                logger.warning(f"No appearance profile found for agent {agent_id}")
                return base_prompt
            
            # Generate appearance description
            appearance_description = self._generate_appearance_description(appearance_profile)
            
            # Combine base prompt with appearance description
            if appearance_description:
                enhanced_prompt = f"{appearance_description}, {base_prompt}"
            else:
                enhanced_prompt = base_prompt
            
            logger.info(f"Enhanced prompt for agent {agent_id}: {len(enhanced_prompt)} characters")
            return enhanced_prompt
            
        except Exception as e:
            logger.error(f"Failed to enhance prompt for agent {agent_id}: {e}")
            return base_prompt
    
    async def _get_appearance_profile(self, agent_id: str) -> Optional[AppearanceProfile]:
        """Get appearance profile for agent, with caching"""
        try:
            # Check cache first
            if agent_id in self.appearance_cache:
                return self.appearance_cache[agent_id]
            
            # Get from database
            agent_data = agent_dao.get_agent(agent_id)
            if not agent_data:
                return None
            
            # Parse appearance profile
            appearance_data = agent_data.get('appearance', {})
            if not appearance_data:
                return None
            
            # Create AppearanceProfile object (simplified for prompt generation)
            appearance_profile = appearance_data
            
            # Cache the profile
            self.appearance_cache[agent_id] = appearance_profile
            
            return appearance_profile
            
        except Exception as e:
            logger.error(f"Failed to get appearance profile for {agent_id}: {e}")
            return None
    
    def _generate_appearance_description(self, appearance_profile: Dict[str, Any]) -> str:
        """Generate detailed appearance description from profile"""
        try:
            description_parts = []
            
            # Physical characteristics
            physical = appearance_profile.get('physical', {})
            if physical:
                age = physical.get('age', 25)
                ethnicity = physical.get('ethnicity', 'mixed')
                height = physical.get('height', 165)
                
                physical_desc = self.appearance_templates['physical'].format(
                    age=age,
                    ethnicity=ethnicity,
                    height=height
                )
                description_parts.append(physical_desc)
            
            # Facial features
            face = appearance_profile.get('face', {})
            if face:
                face_desc = self.appearance_templates['face'].format(
                    face_shape=face.get('shape', 'oval'),
                    skin_tone=self._hex_to_description(face.get('skin_tone', '#F5DEB3')),
                    eye_color=self._hex_to_description(face.get('eye_color', '#8B4513')),
                    eye_shape=face.get('eye_shape', 'almond'),
                    nose_shape=face.get('nose_shape', 'straight'),
                    lip_shape=face.get('lip_shape', 'full'),
                    lip_color=self._hex_to_description(face.get('lip_color', '#CD5C5C'))
                )
                description_parts.append(face_desc)
            
            # Hair
            hair = appearance_profile.get('hair', {})
            if hair:
                hair_desc = self.appearance_templates['hair'].format(
                    hair_length=hair.get('length', 'long'),
                    hair_texture=hair.get('texture', 'wavy'),
                    hair_color=self._hex_to_description(hair.get('color', '#8B4513')),
                    hair_style=hair.get('style', 'loose')
                )
                description_parts.append(hair_desc)
            
            # Body type
            body = appearance_profile.get('body', {})
            if body:
                body_desc = self.appearance_templates['body'].format(
                    body_type=body.get('body_type', 'curvy'),
                    bust_size=body.get('bust_size', 'C')
                )
                description_parts.append(body_desc)
            
            # Clothing (if visible)
            clothing = appearance_profile.get('clothing', {})
            customization = appearance_profile.get('customization', {})
            if clothing and customization.get('clothing_visible', True):
                current_outfit = clothing.get('current_outfit', {})
                if current_outfit:
                    outfit_desc = self._describe_outfit(current_outfit)
                    if outfit_desc:
                        description_parts.append(outfit_desc)
                else:
                    clothing_desc = self.appearance_templates['clothing'].format(
                        current_outfit=clothing.get('casual_wear', 'casual outfit'),
                        clothing_style=clothing.get('style', 'casual')
                    )
                    description_parts.append(clothing_desc)
            
            # Makeup (if enabled)
            makeup = appearance_profile.get('makeup', {})
            if makeup and any(config.get('enabled', False) for config in makeup.values() if isinstance(config, dict)):
                lipstick = makeup.get('lipstick', {})
                if lipstick.get('enabled', False):
                    makeup_desc = self.appearance_templates['makeup'].format(
                        lipstick_color=self._hex_to_description(lipstick.get('color', '#CD5C5C'))
                    )
                    description_parts.append(makeup_desc)
            
            # NSFW details (if allowed)
            intimate = appearance_profile.get('intimate', {})
            customization = appearance_profile.get('customization', {})
            if intimate and customization.get('allow_nsfw', False):
                intimate_desc = self.appearance_templates['intimate'].format(
                    nipple_color=self._hex_to_description(intimate.get('nipple_color', '#CD5C5C')),
                    intimate_area_style=intimate.get('intimate_area_style', 'natural')
                )
                description_parts.append(intimate_desc)
            
            # Join all parts
            full_description = ', '.join(description_parts)
            
            # Add quality and style modifiers
            quality_modifiers = [
                "highly detailed",
                "photorealistic",
                "professional photography",
                "8k resolution",
                "perfect anatomy"
            ]
            
            if full_description:
                full_description = f"{full_description}, {', '.join(quality_modifiers)}"
            
            return full_description
            
        except Exception as e:
            logger.error(f"Failed to generate appearance description: {e}")
            return ""
    
    def _hex_to_description(self, hex_color: str) -> str:
        """Convert hex color to descriptive color name"""
        color_map = {
            '#000000': 'black',
            '#8B4513': 'brown',
            '#654321': 'dark brown',
            '#D2691E': 'light brown',
            '#FFD700': 'blonde',
            '#FFA500': 'orange',
            '#FF0000': 'red',
            '#800080': 'purple',
            '#0000FF': 'blue',
            '#008000': 'green',
            '#808080': 'gray',
            '#C0C0C0': 'silver',
            '#FFFFFF': 'white',
            '#F5DEB3': 'fair',
            '#DEB887': 'light',
            '#D2B48C': 'tan',
            '#CD853F': 'medium',
            '#A0522D': 'olive',
            '#CD5C5C': 'pink',
            '#DC143C': 'red',
            '#B22222': 'deep red'
        }
        
        # Find closest color match
        hex_color = hex_color.upper()
        if hex_color in color_map:
            return color_map[hex_color]
        
        # Simple RGB analysis for basic color detection
        try:
            if hex_color.startswith('#') and len(hex_color) == 7:
                r = int(hex_color[1:3], 16)
                g = int(hex_color[3:5], 16)
                b = int(hex_color[5:7], 16)
                
                # Determine dominant color
                if r > g and r > b:
                    if r > 200:
                        return 'light red'
                    elif r > 100:
                        return 'red'
                    else:
                        return 'dark red'
                elif g > r and g > b:
                    if g > 200:
                        return 'light green'
                    elif g > 100:
                        return 'green'
                    else:
                        return 'dark green'
                elif b > r and b > g:
                    if b > 200:
                        return 'light blue'
                    elif b > 100:
                        return 'blue'
                    else:
                        return 'dark blue'
                else:
                    # Mixed colors
                    avg = (r + g + b) // 3
                    if avg > 200:
                        return 'light'
                    elif avg > 100:
                        return 'medium'
                    else:
                        return 'dark'
        except ValueError:
            pass
        
        return 'natural'
    
    def _describe_outfit(self, outfit: Dict[str, Any]) -> str:
        """Generate outfit description from outfit config"""
        try:
            outfit_parts = []
            
            if outfit.get('dress'):
                outfit_parts.append(outfit['dress'])
            else:
                if outfit.get('top'):
                    outfit_parts.append(outfit['top'])
                if outfit.get('bottom'):
                    outfit_parts.append(outfit['bottom'])
            
            if outfit.get('shoes'):
                outfit_parts.append(outfit['shoes'])
            
            if outfit.get('accessories'):
                accessories = outfit['accessories']
                if isinstance(accessories, list):
                    outfit_parts.extend(accessories)
                elif isinstance(accessories, str):
                    outfit_parts.append(accessories)
            
            return ', '.join(outfit_parts) if outfit_parts else ""
            
        except Exception as e:
            logger.error(f"Failed to describe outfit: {e}")
            return ""
    
    async def store_character_embedding(self, agent_id: str, embedding: np.ndarray) -> bool:
        """
        Store character embedding for consistency
        """
        try:
            if not isinstance(embedding, np.ndarray):
                embedding = np.array(embedding, dtype=np.float32)
            
            # Store in memory
            self.character_embeddings[agent_id] = embedding
            
            # Store in database
            conn = self.db_manager.get_connection()
            
            embedding_data = {
                'id': f"char_embed_{agent_id}_{datetime.now().isoformat()}",
                'agent_id': agent_id,
                'content': self.db_manager.encrypt_data(f"Character embedding for agent {agent_id}"),
                'embedding': embedding.tobytes(),  # Convert to bytes for storage
                'importance': 1.0,  # High importance for character consistency
                'emotional_weight': 0.0,
                'timestamp': datetime.now().isoformat(),
                'tags': json.dumps(['character', 'embedding', 'consistency']),
                'reference_count': 0,
                'last_accessed': datetime.now().isoformat(),
                'context': json.dumps({
                    'type': 'character_embedding',
                    'purpose': 'appearance_consistency',
                    'dimensions': len(embedding),
                    'created_by': 'character_consistency_engine'
                })
            }
            
            placeholders = ', '.join(['?' for _ in embedding_data])
            columns = ', '.join(embedding_data.keys())
            conn.execute(
                f"INSERT OR REPLACE INTO memory_embeddings ({columns}) VALUES ({placeholders})",
                list(embedding_data.values())
            )
            
            conn.commit()
            
            logger.info(f"Stored character embedding for agent {agent_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to store character embedding for {agent_id}: {e}")
            return False
        finally:
            conn.close()
    
    async def get_character_embedding(self, agent_id: str) -> Optional[np.ndarray]:
        """
        Retrieve character embedding for consistency
        """
        conn = None
        try:
            # Check memory cache first
            if agent_id in self.character_embeddings:
                return self.character_embeddings[agent_id]
            
            # Load from database
            conn = self.db_manager.get_connection()
            
            cursor = conn.execute("""
                SELECT embedding, context 
                FROM memory_embeddings 
                WHERE agent_id = ? AND context LIKE '%character_embedding%'
                ORDER BY timestamp DESC 
                LIMIT 1
            """, (agent_id,))
            
            row = cursor.fetchone()
            if row:
                try:
                    context = json.loads(row['context']) if row['context'] else {}
                    if context.get('type') == 'character_embedding':
                        # Convert bytes back to numpy array
                        embedding = np.frombuffer(row['embedding'], dtype=np.float32)
                        
                        # Cache in memory
                        self.character_embeddings[agent_id] = embedding
                        
                        # Update access time
                        conn.execute("""
                            UPDATE memory_embeddings 
                            SET last_accessed = ?, reference_count = reference_count + 1
                            WHERE agent_id = ? AND context LIKE '%character_embedding%'
                        """, (datetime.now().isoformat(), agent_id))
                        conn.commit()
                        
                        logger.info(f"Retrieved character embedding for agent {agent_id}")
                        return embedding
                except (json.JSONDecodeError, ValueError) as e:
                    logger.error(f"Failed to parse character embedding: {e}")
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get character embedding for {agent_id}: {e}")
            return None
        finally:
            if conn:
                conn.close()
    
    def get_consistency_settings(self, agent_id: str) -> Dict[str, Any]:
        """
        Get character consistency settings for image generation
        """
        try:
            settings = {
                'seed': self.get_character_seed(agent_id),
                'use_character_embedding': agent_id in self.character_embeddings,
                'consistency_strength': 0.8,  # How strongly to enforce consistency
                'variation_allowed': 0.2,     # How much variation is allowed
                'style_consistency': True,    # Maintain style consistency
                'pose_variation': True,       # Allow pose variations
                'expression_variation': True, # Allow expression variations
                'clothing_variation': False,  # Keep clothing consistent unless specified
                'background_variation': True  # Allow background variations
            }
            
            return settings
            
        except Exception as e:
            logger.error(f"Failed to get consistency settings for {agent_id}: {e}")
            return {'seed': 42}  # Fallback settings
    
    async def update_character_profile(self, agent_id: str, appearance_updates: Dict[str, Any]) -> bool:
        """
        Update character profile and invalidate cache
        """
        try:
            # Remove from cache to force reload
            if agent_id in self.appearance_cache:
                del self.appearance_cache[agent_id]
            
            # Generate new seed if major appearance changes
            major_changes = ['face', 'hair', 'body', 'physical']
            if any(key in appearance_updates for key in major_changes):
                # Generate new seed for significant changes
                old_seed = self.character_seeds.get(agent_id)
                new_seed = self.get_character_seed(agent_id) + 1  # Increment for variation
                self.character_seeds[agent_id] = new_seed
                self._store_character_seed(agent_id, new_seed)
                
                logger.info(f"Updated character seed for {agent_id}: {old_seed} -> {new_seed}")
            
            # Clear character embedding to force regeneration
            if agent_id in self.character_embeddings:
                del self.character_embeddings[agent_id]
            
            logger.info(f"Updated character profile for agent {agent_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update character profile for {agent_id}: {e}")
            return False
    
    def get_negative_prompt_additions(self, agent_id: str) -> str:
        """
        Get negative prompt additions to maintain consistency and quality
        """
        try:
            negative_additions = [
                "inconsistent character",
                "multiple people",
                "different person",
                "face swap",
                "identity change",
                "low quality",
                "blurry",
                "distorted",
                "deformed",
                "bad anatomy",
                "extra limbs",
                "missing limbs",
                "duplicate",
                "watermark",
                "signature",
                "text"
            ]
            
            return ", ".join(negative_additions)
            
        except Exception as e:
            logger.error(f"Failed to get negative prompt additions: {e}")
            return ""

# Global instance
_character_consistency_engine = None

def get_character_consistency_engine() -> CharacterConsistencyEngine:
    """Get global character consistency engine instance"""
    global _character_consistency_engine
    if _character_consistency_engine is None:
        _character_consistency_engine = CharacterConsistencyEngine()
    return _character_consistency_engine