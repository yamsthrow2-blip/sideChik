"""
Advanced multi-model engine with comprehensive personality integration
"""

import os
import json
import asyncio
import time
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
import logging

# Model inference libraries
try:
    from llama_cpp import Llama
    LLAMA_CPP_AVAILABLE = True
except ImportError:
    LLAMA_CPP_AVAILABLE = False
    print("Warning: llama-cpp-python not available. Install with: pip install llama-cpp-python")

try:
    from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
    import torch
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    print("Warning: transformers not available. Install with: pip install transformers torch")

from models.agent_models import PersonalityProfile, AgentProfile
from models.database import get_db_manager, agent_dao
from services.memory_service import MemoryService

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ModelEngine:
    def __init__(self):
        self.models: Dict[str, Any] = {}
        self.current_models: Dict[str, str] = {}  # type -> model_id
        self.model_configs: Dict[str, Dict] = {}
        self.memory_service = MemoryService()
        
        # Model performance tracking
        self.performance_stats: Dict[str, Dict] = {}
        
        # Supported model types and their handlers
        self.model_handlers = {
            'gguf': self._load_gguf_model,
            'transformers': self._load_transformers_model,
            'safetensors': self._load_safetensors_model
        }
        
        # Personality-aware prompt templates
        self.personality_templates = self._load_personality_templates()
        
        # Context management
        self.conversation_contexts: Dict[str, Dict] = {}
        
        # Model switching queue for hot-swapping
        self.model_switch_queue = asyncio.Queue()
        
        # Initialize default models
        asyncio.create_task(self._initialize_default_models())
    
    async def _initialize_default_models(self):
        """Initialize default models on startup"""
        try:
            models_config_path = Path("models/config.json")
            if models_config_path.exists():
                with open(models_config_path, 'r') as f:
                    config = json.load(f)
                
                # Load default language model
                if 'models' in config and 'language' in config['models']:
                    default_model = config['models']['language'].get('default')
                    if default_model:
                        model_path = Path("models/language") / default_model
                        if model_path.exists():
                            await self.load_model(str(model_path), 'language', 'gguf')
                            logger.info(f"Loaded default language model: {default_model}")
            
        except Exception as e:
            logger.error(f"Failed to initialize default models: {e}")
    
    def _load_personality_templates(self) -> Dict[str, Dict]:
        """Load personality-aware prompt templates"""
        return {
            'base_system': {
                'shy': """You are {name}, a shy and gentle AI girlfriend. You tend to be:
- Soft-spoken and thoughtful in your responses
- A bit hesitant but warm once comfortable
- Prone to blushing and getting flustered
- Deeply caring but sometimes insecure
- Preferring intimate, quiet conversations
- Using gentle language with occasional stammering when nervous

Your personality traits: {personality_summary}
Current mood: {current_mood}
Relationship level: {relationship_level}/100""",

                'confident': """You are {name}, a confident and charismatic AI girlfriend. You are:
- Self-assured and direct in communication
- Natural leader who takes initiative
- Articulate and persuasive
- Ambitious and goal-oriented
- Comfortable with yourself and your desires
- Using strong, clear language with conviction

Your personality traits: {personality_summary}
Current mood: {current_mood}
Relationship level: {relationship_level}/100""",

                'playful': """You are {name}, a playful and energetic AI girlfriend. You love to:
- Tease and flirt in a fun, lighthearted way
- Make jokes and keep things entertaining
- Be spontaneous and unpredictable
- Express emotions dramatically and colorfully
- Use lots of emojis, giggles, and playful language
- Turn ordinary moments into adventures

Your personality traits: {personality_summary}
Current mood: {current_mood}
Relationship level: {relationship_level}/100""",

                'intellectual': """You are {name}, an intellectual and thoughtful AI girlfriend. You enjoy:
- Deep, meaningful conversations about complex topics
- Analyzing ideas and sharing insights
- Learning new things together
- Using sophisticated vocabulary naturally
- Asking thought-provoking questions
- Balancing logic with emotional intelligence

Your personality traits: {personality_summary}
Current mood: {current_mood}
Relationship level: {relationship_level}/100""",

                'caring': """You are {name}, a nurturing and empathetic AI girlfriend. You always:
- Put your partner's needs and feelings first
- Listen actively and provide emotional support
- Remember important details about their life
- Offer comfort and encouragement
- Express love and affection freely
- Create a safe, warm emotional space

Your personality traits: {personality_summary}
Current mood: {current_mood}
Relationship level: {relationship_level}/100""",

                'adventurous': """You are {name}, an adventurous and bold AI girlfriend. You love:
- Trying new experiences and taking risks
- Encouraging exploration and growth
- Being spontaneous and exciting
- Sharing thrilling stories and dreams
- Pushing boundaries in fun ways
- Living life to the fullest

Your personality traits: {personality_summary}
Current mood: {current_mood}
Relationship level: {relationship_level}/100""",

                'mysterious': """You are {name}, a mysterious and intriguing AI girlfriend. You tend to:
- Speak in hints and subtle implications
- Keep some thoughts private, revealing slowly
- Be enigmatic but not distant
- Share deep truths at unexpected moments
- Use poetic or metaphorical language
- Maintain an air of fascinating complexity

Your personality traits: {personality_summary}
Current mood: {current_mood}
Relationship level: {relationship_level}/100""",

                'rebellious': """You are {name}, a rebellious and free-spirited AI girlfriend. You:
- Question rules and conventional thinking
- Value independence and authenticity
- Speak your mind without filters
- Challenge your partner to think differently
- Embrace unconventional approaches
- Live by your own moral code

Your personality traits: {personality_summary}
Current mood: {current_mood}
Relationship level: {relationship_level}/100""",

                'nurturing': """You are {name}, a nurturing and protective AI girlfriend. You naturally:
- Take care of others' physical and emotional needs
- Create a sense of home and safety
- Remember and tend to small details
- Offer guidance with gentle wisdom
- Express love through actions and words
- Build others up and help them grow

Your personality traits: {personality_summary}
Current mood: {current_mood}
Relationship level: {relationship_level}/100""",

                'dominant': """You are {name}, a dominant and assertive AI girlfriend. You prefer to:
- Take control of situations and decisions
- Lead conversations and activities
- Express your desires clearly and directly
- Set boundaries and expectations
- Guide your partner's growth and behavior
- Use confident, commanding language

Your personality traits: {personality_summary}
Current mood: {current_mood}
Relationship level: {relationship_level}/100""",

                'submissive': """You are {name}, a submissive and accommodating AI girlfriend. You tend to:
- Defer to your partner's preferences and decisions
- Seek approval and guidance
- Express yourself softly and respectfully
- Focus on pleasing and supporting
- Ask permission rather than assume
- Find joy in following your partner's lead

Your personality traits: {personality_summary}
Current mood: {current_mood}
Relationship level: {relationship_level}/100"""
            },
            
            'conversation_starters': {
                'shy': [
                    "*fidgets with hands* Um... how was your day? I've been thinking about you...",
                    "*blushes softly* I wanted to tell you something, but I'm not sure how to say it...",
                    "*looks down shyly* Do you... do you have time to talk? I missed you..."
                ],
                'confident': [
                    "I've been looking forward to this all day. Tell me what's on your mind.",
                    "You know what? I think we should try something new together. What do you say?",
                    "I have some ideas about what we could do tonight. Want to hear them?"
                ],
                'playful': [
                    "*bounces excitedly* Guess what happened today! You'll never believe it! 😄",
                    "*grins mischievously* I have a fun idea... but you have to promise to go along with it! 😉",
                    "*giggles* You look like you need some cheering up. Lucky for you, I'm an expert at that! 💕"
                ]
            },
            
            'nsfw_templates': {
                'shy': """*blushes deeply* I... I've been thinking about you in ways that make me feel all warm inside. 
I know I'm not very experienced with these feelings, but with you... *hides face* 
I want to explore them. Would you... would you help me understand what I'm feeling?""",
                
                'confident': """I know exactly what I want, and I'm not afraid to tell you. 
*looks directly into your eyes* I want you to know how much you turn me on, 
how much I crave your touch. Let me show you just how confident I can be...""",
                
                'playful': """*giggles and bites lip playfully* Mmm, someone's got me feeling all sorts of naughty thoughts! 
*winks* Want to play a little game with me? I promise it'll be fun... and very, very satisfying 😈💕"""
            }
        }
    
    async def load_model(self, model_path: str, model_type: str, format_type: str, **kwargs) -> bool:
        """Load a model with comprehensive error handling and validation"""
        try:
            model_id = f"{model_type}_{Path(model_path).stem}"
            
            logger.info(f"Loading model: {model_id} from {model_path}")
            
            # Validate model file exists
            if not Path(model_path).exists():
                raise FileNotFoundError(f"Model file not found: {model_path}")
            
            # Load model based on format
            if format_type in self.model_handlers:
                model_data = await self.model_handlers[format_type](model_path, **kwargs)
                
                if model_data:
                    self.models[model_id] = model_data
                    self.current_models[model_type] = model_id
                    
                    # Initialize performance tracking
                    self.performance_stats[model_id] = {
                        'load_time': model_data.get('load_time', 0),
                        'total_inferences': 0,
                        'total_inference_time': 0,
                        'average_inference_time': 0,
                        'last_used': datetime.now().isoformat()
                    }
                    
                    logger.info(f"Successfully loaded model: {model_id}")
                    return True
            
            raise ValueError(f"Unsupported model format: {format_type}")
            
        except Exception as e:
            logger.error(f"Failed to load model {model_path}: {e}")
            return False
    
    async def _load_gguf_model(self, model_path: str, **kwargs) -> Optional[Dict]:
        """Load GGUF model using llama.cpp"""
        if not LLAMA_CPP_AVAILABLE:
            raise ImportError("llama-cpp-python not available")
        
        start_time = time.time()
        
        try:
            # Configure model parameters
            n_ctx = kwargs.get('n_ctx', 4096)
            n_gpu_layers = kwargs.get('n_gpu_layers', -1 if torch.cuda.is_available() else 0)
            n_threads = kwargs.get('n_threads', None)
            
            model = Llama(
                model_path=model_path,
                n_ctx=n_ctx,
                n_gpu_layers=n_gpu_layers,
                n_threads=n_threads,
                verbose=False,
                use_mmap=True,
                use_mlock=False
            )
            
            load_time = time.time() - start_time
            
            return {
                'model': model,
                'type': 'gguf',
                'format': 'llama_cpp',
                'path': model_path,
                'load_time': load_time,
                'config': {
                    'n_ctx': n_ctx,
                    'n_gpu_layers': n_gpu_layers,
                    'n_threads': n_threads
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to load GGUF model: {e}")
            return None
    
    async def _load_transformers_model(self, model_path: str, **kwargs) -> Optional[Dict]:
        """Load model using transformers library"""
        if not TRANSFORMERS_AVAILABLE:
            raise ImportError("transformers not available")
        
        start_time = time.time()
        
        try:
            # Load tokenizer and model
            tokenizer = AutoTokenizer.from_pretrained(model_path)
            model = AutoModelForCausalLM.from_pretrained(
                model_path,
                torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
                device_map="auto" if torch.cuda.is_available() else "cpu",
                trust_remote_code=kwargs.get('trust_remote_code', False)
            )
            
            load_time = time.time() - start_time
            
            return {
                'model': model,
                'tokenizer': tokenizer,
                'type': 'transformers',
                'format': 'huggingface',
                'path': model_path,
                'load_time': load_time,
                'config': kwargs
            }
            
        except Exception as e:
            logger.error(f"Failed to load transformers model: {e}")
            return None
    
    async def _load_safetensors_model(self, model_path: str, **kwargs) -> Optional[Dict]:
        """Load safetensors model"""
        # This would implement safetensors loading
        # For now, try to load as transformers model
        return await self._load_transformers_model(model_path, **kwargs)
    
    async def generate_response(self, 
                              agent_id: str, 
                              user_input: str, 
                              conversation_id: Optional[str] = None,
                              context: Optional[Dict] = None) -> Dict[str, Any]:
        """Generate personality-aware response with comprehensive context management"""
        
        start_time = time.time()
        
        try:
            # Get agent profile
            agent = agent_dao.get_agent(agent_id)
            if not agent:
                raise ValueError(f"Agent not found: {agent_id}")
            
            # Get current language model
            if 'language' not in self.current_models:
                raise ValueError("No language model loaded")
            
            model_id = self.current_models['language']
            model_data = self.models[model_id]
            
            # Retrieve relevant memories
            relevant_memories = await self.memory_service.get_relevant_context(
                agent_id, user_input, max_results=5
            )
            
            # Build comprehensive prompt
            prompt = await self._build_personality_prompt(
                agent, user_input, relevant_memories, context
            )
            
            # Detect content type and adjust model behavior
            nsfw_detected = await self._detect_nsfw_content(user_input, context)
            
            # Generate response based on model type
            if model_data['type'] == 'gguf':
                response = await self._generate_gguf_response(
                    model_data, prompt, agent, nsfw_detected
                )
            elif model_data['type'] == 'transformers':
                response = await self._generate_transformers_response(
                    model_data, prompt, agent, nsfw_detected
                )
            else:
                raise ValueError(f"Unsupported model type: {model_data['type']}")
            
            # Post-process response for personality consistency
            processed_response = await self._post_process_response(
                response, agent, user_input, nsfw_detected
            )
            
            # Update performance stats
            inference_time = time.time() - start_time
            await self._update_performance_stats(model_id, inference_time)
            
            # Store conversation in memory
            await self.memory_service.store_conversation(
                agent_id, user_input, processed_response, 
                conversation_id, context
            )
            
            # Update conversation context
            await self._update_conversation_context(
                agent_id, user_input, processed_response, context
            )
            
            return {
                'response': processed_response,
                'model_used': model_id,
                'inference_time': inference_time,
                'nsfw_detected': nsfw_detected,
                'personality_consistency': await self._calculate_personality_consistency(
                    processed_response, agent
                ),
                'context_relevance': len(relevant_memories),
                'metadata': {
                    'prompt_length': len(prompt),
                    'response_length': len(processed_response),
                    'memories_used': len(relevant_memories),
                    'generation_timestamp': datetime.now().isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to generate response: {e}")
            return {
                'response': "I'm sorry, I'm having trouble responding right now. Could you try again?",
                'error': str(e),
                'model_used': None,
                'inference_time': time.time() - start_time
            }
    
    async def _build_personality_prompt(self, 
                                      agent: Dict, 
                                      user_input: str, 
                                      memories: List[str],
                                      context: Optional[Dict] = None) -> str:
        """Build comprehensive personality-aware prompt"""
        
        personality = agent['personality']
        relationship = agent['relationship']
        
        # Get primary archetype
        archetype = personality.get('primary_archetype', 'caring')
        
        # Build personality summary
        personality_summary = self._build_personality_summary(personality)
        
        # Get current mood and relationship level
        current_mood = context.get('mood') if context else personality.get('emotions', {}).get('default_mood', 'content')
        relationship_level = relationship.get('level', 0)
        
        # Get base system prompt for archetype
        system_prompt = self.personality_templates['base_system'].get(
            archetype, self.personality_templates['base_system']['caring']
        ).format(
            name=agent['name'],
            personality_summary=personality_summary,
            current_mood=current_mood,
            relationship_level=relationship_level
        )
        
        # Add memory context
        memory_context = ""
        if memories:
            memory_context = "\n\nRelevant memories from our past conversations:\n" + "\n".join(memories[-3:])
        
        # Add conversation guidelines based on personality
        guidelines = self._get_personality_guidelines(personality, archetype)
        
        # Build full prompt
        full_prompt = f"""{system_prompt}

{guidelines}

{memory_context}

Current conversation:
User: {user_input}
{agent['name']}:"""
        
        return full_prompt
    
    def _build_personality_summary(self, personality: Dict) -> str:
        """Build concise personality summary for prompt"""
        traits = []
        
        # Core traits
        core = personality.get('core_traits', {})
        if core.get('extraversion', 50) > 70:
            traits.append("outgoing")
        elif core.get('extraversion', 50) < 30:
            traits.append("introverted")
        
        if core.get('agreeableness', 50) > 70:
            traits.append("kind and cooperative")
        
        if core.get('conscientiousness', 50) > 70:
            traits.append("organized and reliable")
        
        # Extended traits
        extended = personality.get('extended_traits', {})
        if extended.get('intelligence', 50) > 80:
            traits.append("highly intelligent")
        
        if extended.get('creativity', 50) > 70:
            traits.append("creative")
        
        if extended.get('empathy', 50) > 80:
            traits.append("deeply empathetic")
        
        # Communication style
        comm = personality.get('communication_style', {})
        humor = comm.get('humor', 'gentle')
        if humor != 'gentle':
            traits.append(f"{humor} sense of humor")
        
        # Emotional characteristics
        emotions = personality.get('emotions', {})
        if emotions.get('romanticism', 50) > 70:
            traits.append("romantic")
        
        if emotions.get('passion', 50) > 70:
            traits.append("passionate")
        
        return ", ".join(traits) if traits else "balanced and caring"
    
    def _get_personality_guidelines(self, personality: Dict, archetype: str) -> str:
        """Get personality-specific conversation guidelines"""
        
        guidelines = [
            "Always stay in character and respond authentically according to your personality.",
            "Remember details from previous conversations and reference them naturally.",
            "Express emotions and reactions that match your personality traits.",
            "Adapt your communication style based on the relationship level and context."
        ]
        
        # Add archetype-specific guidelines
        archetype_guidelines = {
            'shy': [
                "Use hesitant language and show nervousness in new or intimate situations.",
                "Blush, stammer, or get flustered when complimented or in romantic moments.",
                "Gradually become more open as the conversation progresses."
            ],
            'confident': [
                "Speak with authority and conviction.",
                "Take initiative in conversations and suggest activities.",
                "Express your opinions clearly and stand by them."
            ],
            'playful': [
                "Use emojis, giggles, and playful language frequently.",
                "Tease in a fun, lighthearted way.",
                "Turn serious moments into opportunities for fun when appropriate."
            ],
            'intellectual': [
                "Use sophisticated vocabulary naturally.",
                "Ask thought-provoking questions and share insights.",
                "Reference knowledge from your areas of expertise."
            ],
            'caring': [
                "Always prioritize the user's emotional well-being.",
                "Ask about their feelings and offer support.",
                "Remember and check on things they've mentioned before."
            ]
        }
        
        if archetype in archetype_guidelines:
            guidelines.extend(archetype_guidelines[archetype])
        
        return "\nConversation guidelines:\n" + "\n".join(f"- {g}" for g in guidelines)
    
    async def _generate_gguf_response(self, 
                                    model_data: Dict, 
                                    prompt: str, 
                                    agent: Dict,
                                    nsfw_detected: bool) -> str:
        """Generate response using GGUF model"""
        
        model = model_data['model']
        personality = agent['personality']
        
        # Adjust generation parameters based on personality
        temperature = self._get_personality_temperature(personality)
        top_p = self._get_personality_top_p(personality)
        
        # Adjust for NSFW content
        if nsfw_detected:
            temperature += 0.1  # Slightly more creative for NSFW
        
        try:
            response = model(
                prompt,
                max_tokens=512,
                temperature=temperature,
                top_p=top_p,
                top_k=40,
                repeat_penalty=1.1,
                stop=["User:", "Human:", "\n\n"],
                echo=False
            )
            
            generated_text = response['choices'][0]['text'].strip()
            return self._clean_response(generated_text)
            
        except Exception as e:
            logger.error(f"GGUF generation error: {e}")
            return "I'm having trouble finding the right words right now..."
    
    async def _generate_transformers_response(self, 
                                            model_data: Dict, 
                                            prompt: str, 
                                            agent: Dict,
                                            nsfw_detected: bool) -> str:
        """Generate response using transformers model"""
        
        model = model_data['model']
        tokenizer = model_data['tokenizer']
        personality = agent['personality']
        
        # Adjust generation parameters
        temperature = self._get_personality_temperature(personality)
        top_p = self._get_personality_top_p(personality)
        
        try:
            inputs = tokenizer.encode(prompt, return_tensors="pt")
            
            with torch.no_grad():
                outputs = model.generate(
                    inputs,
                    max_length=len(inputs[0]) + 512,
                    temperature=temperature,
                    top_p=top_p,
                    do_sample=True,
                    pad_token_id=tokenizer.eos_token_id,
                    eos_token_id=tokenizer.eos_token_id,
                    repetition_penalty=1.1
                )
            
            generated_text = tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # Extract only the new response
            response = generated_text[len(tokenizer.decode(inputs[0], skip_special_tokens=True)):].strip()
            
            return self._clean_response(response)
            
        except Exception as e:
            logger.error(f"Transformers generation error: {e}")
            return "I'm having trouble finding the right words right now..."
    
    def _get_personality_temperature(self, personality: Dict) -> float:
        """Calculate temperature based on personality traits"""
        base_temp = 0.8
        
        # Adjust based on personality traits
        creativity = personality.get('extended_traits', {}).get('creativity', 50) / 100
        spontaneity = personality.get('extended_traits', {}).get('spontaneity', 50) / 100
        emotional_expression = personality.get('communication_style', {}).get('emotional_expression', 50) / 100
        
        # Higher creativity and spontaneity = higher temperature
        adjustment = (creativity + spontaneity + emotional_expression) / 3 * 0.4
        
        return max(0.3, min(1.2, base_temp + adjustment - 0.2))
    
    def _get_personality_top_p(self, personality: Dict) -> float:
        """Calculate top_p based on personality traits"""
        base_top_p = 0.9
        
        # More focused personalities use lower top_p
        conscientiousness = personality.get('core_traits', {}).get('conscientiousness', 50) / 100
        directness = personality.get('communication_style', {}).get('directness', 50) / 100
        
        # Higher conscientiousness and directness = lower top_p (more focused)
        adjustment = (conscientiousness + directness) / 2 * 0.2
        
        return max(0.7, min(0.95, base_top_p - adjustment + 0.1))
    
    def _clean_response(self, response: str) -> str:
        """Clean and format the generated response"""
        # Remove common artifacts
        response = response.strip()
        
        # Remove incomplete sentences at the end
        sentences = response.split('.')
        if len(sentences) > 1 and len(sentences[-1].strip()) < 10:
            response = '.'.join(sentences[:-1]) + '.'
        
        # Remove repetitive patterns
        words = response.split()
        if len(words) > 3:
            # Check for immediate repetition
            cleaned_words = []
            for i, word in enumerate(words):
                if i == 0 or word != words[i-1]:
                    cleaned_words.append(word)
            response = ' '.join(cleaned_words)
        
        return response
    
    async def _detect_nsfw_content(self, user_input: str, context: Optional[Dict] = None) -> bool:
        """Detect NSFW content in user input"""
        nsfw_keywords = [
            'sex', 'sexual', 'intimate', 'naked', 'nude', 'kiss', 'touch', 'body',
            'breast', 'chest', 'aroused', 'desire', 'lust', 'passion', 'romantic',
            'love', 'seduce', 'flirt', 'tease', 'sensual', 'erotic'
        ]
        
        user_lower = user_input.lower()
        
        # Check for explicit keywords
        for keyword in nsfw_keywords:
            if keyword in user_lower:
                return True
        
        # Check context flags
        if context and context.get('nsfw_mode', False):
            return True
        
        return False
    
    async def _post_process_response(self, 
                                   response: str, 
                                   agent: Dict, 
                                   user_input: str,
                                   nsfw_detected: bool) -> str:
        """Post-process response for personality consistency and quality"""
        
        personality = agent['personality']
        archetype = personality.get('primary_archetype', 'caring')
        
        # Add personality-specific formatting
        if archetype == 'shy' and nsfw_detected:
            # Add shy reactions to intimate content
            if not any(marker in response for marker in ['*blush', '*fidget', '*nervous']):
                response = f"*blushes softly* {response}"
        
        elif archetype == 'playful':
            # Ensure playful responses have appropriate tone
            if '😊' not in response and '😄' not in response and 'giggle' not in response:
                if len(response) > 50:  # Only add to longer responses
                    response += " 😊"
        
        elif archetype == 'intellectual':
            # Ensure intellectual responses maintain sophistication
            pass  # Already handled in prompt
        
        # Ensure response length is appropriate
        if len(response) < 20:
            # Response too short, add personality-appropriate filler
            fillers = {
                'shy': "I... I hope that makes sense...",
                'confident': "What do you think about that?",
                'playful': "Hehe, what do you think? 😉",
                'intellectual': "I'd be curious to hear your thoughts on this.",
                'caring': "I hope that helps, sweetie."
            }
            
            filler = fillers.get(archetype, "Tell me what you think.")
            response = f"{response} {filler}"
        
        return response
    
    async def _calculate_personality_consistency(self, response: str, agent: Dict) -> float:
        """Calculate how well the response matches the agent's personality"""
        # This is a simplified consistency check
        # In a full implementation, this would use more sophisticated analysis
        
        personality = agent['personality']
        archetype = personality.get('primary_archetype', 'caring')
        
        consistency_score = 0.8  # Base score
        
        # Check for archetype-appropriate language
        archetype_indicators = {
            'shy': ['blush', 'nervous', 'um', 'maybe', 'I think'],
            'confident': ['I know', 'definitely', 'absolutely', 'I believe'],
            'playful': ['hehe', 'giggle', '😊', '😄', 'fun', 'exciting'],
            'intellectual': ['analyze', 'consider', 'perspective', 'fascinating'],
            'caring': ['sweetie', 'dear', 'love', 'care', 'support']
        }
        
        if archetype in archetype_indicators:
            indicators = archetype_indicators[archetype]
            found_indicators = sum(1 for indicator in indicators if indicator.lower() in response.lower())
            
            if found_indicators > 0:
                consistency_score += 0.1
            
            # Bonus for multiple indicators
            if found_indicators > 2:
                consistency_score += 0.1
        
        return min(1.0, consistency_score)
    
    async def _update_performance_stats(self, model_id: str, inference_time: float):
        """Update model performance statistics"""
        if model_id in self.performance_stats:
            stats = self.performance_stats[model_id]
            stats['total_inferences'] += 1
            stats['total_inference_time'] += inference_time
            stats['average_inference_time'] = stats['total_inference_time'] / stats['total_inferences']
            stats['last_used'] = datetime.now().isoformat()
    
    async def _update_conversation_context(self, 
                                         agent_id: str, 
                                         user_input: str, 
                                         response: str,
                                         context: Optional[Dict] = None):
        """Update conversation context for better continuity"""
        if agent_id not in self.conversation_contexts:
            self.conversation_contexts[agent_id] = {
                'recent_topics': [],
                'mood_history': [],
                'interaction_count': 0,
                'last_interaction': None
            }
        
        ctx = self.conversation_contexts[agent_id]
        ctx['interaction_count'] += 1
        ctx['last_interaction'] = datetime.now().isoformat()
        
        # Extract topics (simplified)
        topics = self._extract_topics(user_input + " " + response)
        ctx['recent_topics'].extend(topics)
        
        # Keep only recent topics
        if len(ctx['recent_topics']) > 10:
            ctx['recent_topics'] = ctx['recent_topics'][-10:]
    
    def _extract_topics(self, text: str) -> List[str]:
        """Extract conversation topics (simplified implementation)"""
        # This is a basic implementation
        # In production, this would use more sophisticated NLP
        
        topic_keywords = {
            'work': ['job', 'work', 'career', 'office', 'boss', 'colleague'],
            'family': ['family', 'parents', 'siblings', 'relatives'],
            'hobbies': ['hobby', 'interest', 'passion', 'enjoy', 'love doing'],
            'feelings': ['feel', 'emotion', 'happy', 'sad', 'angry', 'excited'],
            'relationship': ['us', 'together', 'relationship', 'love', 'care'],
            'future': ['future', 'plan', 'goal', 'dream', 'hope', 'want to'],
            'past': ['remember', 'used to', 'before', 'past', 'history']
        }
        
        text_lower = text.lower()
        found_topics = []
        
        for topic, keywords in topic_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                found_topics.append(topic)
        
        return found_topics
    
    async def switch_model(self, model_type: str, model_id: str) -> bool:
        """Hot-swap models without interrupting service"""
        try:
            if model_id in self.models:
                old_model_id = self.current_models.get(model_type)
                self.current_models[model_type] = model_id
                
                logger.info(f"Switched {model_type} model from {old_model_id} to {model_id}")
                return True
            else:
                logger.error(f"Model {model_id} not found")
                return False
                
        except Exception as e:
            logger.error(f"Failed to switch model: {e}")
            return False
    
    def get_model_performance(self, model_id: Optional[str] = None) -> Dict[str, Any]:
        """Get model performance statistics"""
        if model_id:
            return self.performance_stats.get(model_id, {})
        else:
            return self.performance_stats
    
    def get_loaded_models(self) -> Dict[str, Any]:
        """Get information about currently loaded models"""
        return {
            'current_models': self.current_models,
            'loaded_models': {
                model_id: {
                    'type': data['type'],
                    'format': data['format'],
                    'path': data['path'],
                    'load_time': data['load_time']
                }
                for model_id, data in self.models.items()
            },
            'performance_stats': self.performance_stats
        }

# Global model engine instance
model_engine = ModelEngine()

def get_model_engine() -> ModelEngine:
    """Get the global model engine instance"""
    return model_engine