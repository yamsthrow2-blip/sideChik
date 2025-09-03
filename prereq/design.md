# Design Document

## Overview

This design document outlines the architecture for a comprehensive AI girlfriend and virtual assistant system that combines NSFW features with practical assistant capabilities. The system features a photorealistic female avatar with extensive customization, persistent memory across sessions, offline capabilities, and multi-modal interaction. The architecture is designed as a hybrid system with a Python backend for AI processing and a Node.js frontend for user interaction, deployable on both local hardware and low-resource VPS environments.

## Architecture

### High-Level System Architecture

Based on the prerequisite research, the system uses a hybrid Python backend + Node.js frontend architecture with tiered processing for optimal resource utilization:

```mermaid
graph TB
    subgraph "Browser Frontend"
        UI[React UI with Canvas Avatar]
        WebRTC[WebRTC Voice Streaming]
        WS1[WebSocket to VPS]
        WS2[WebSocket to Laptop]
    end
    
    subgraph "VPS Deployment (Low Resource)"
        NodeVPS[Node.js Server]
        PhiModel[Phi-3-mini 4GB]
        ChromaVPS[ChromaDB Memory]
        SQLiteVPS[SQLite Database]
        Playwright[Web Automation]
    end
    
    subgraph "Gaming Laptop (High Resource)"
        NodeLocal[Node.js Server]
        SDModel[Stable Diffusion XL + LoRA]
        WhisperCpp[Whisper.cpp STT]
        PiperTTS[Piper TTS]
        LargeModel[MYAIGF/ai-girlfriend or Undi95/DPO-Mistral-7B]
    end
    
    subgraph "Shared Components"
        LoRAAdapters[LoRA Adapters 5-150MB]
        CLoRA[C-LoRA Continual Learning]
        VectorEmbedding[all-MiniLM-L6-v2]
    end
    
    UI --> WS1
    UI --> WS2
    WS1 --> NodeVPS
    WS2 --> NodeLocal
    NodeVPS --> PhiModel
    NodeVPS --> ChromaVPS
    NodeVPS --> Playwright
    NodeLocal --> SDModel
    NodeLocal --> LargeModel
    NodeLocal --> WhisperCpp
    NodeLocal --> PiperTTS
    SDModel --> LoRAAdapters
    LoRAAdapters --> CLoRA
```

### Tiered Processing Architecture

The system implements tiered processing as recommended in the prerequisite research:

**VPS Handles (1-2GB RAM):**
- Basic chat with Phi-3-mini (4GB model)
- Memory/database operations with ChromaDB + SQLite
- Web scraping with Puppeteer in headless mode
- LoRA adapter storage and management

**Gaming Laptop Handles:**
- Heavy image generation with Stable Diffusion XL + LoRA
- Advanced language models (MYAIGF/ai-girlfriend or uncensored models)
- Voice processing (Whisper.cpp + Piper TTS)
- Complex assistant tasks requiring GPU acceleration

**Resource Management Strategy:**
```mermaid
graph TD
    UserRequest[User Request] --> Router{Request Type}
    Router -->|Basic Chat| VPS[VPS Processing]
    Router -->|Image Generation| Laptop[Laptop Processing]
    Router -->|Voice Processing| Laptop
    Router -->|Web Automation| VPS
    Router -->|Complex AI Tasks| Laptop
    
    VPS --> PhiMini[Phi-3-mini Response]
    Laptop --> FullModel[Full Model Response]
    
    PhiMini --> Response[Combined Response]
    FullModel --> Response
```

## Components and Interfaces

### 1. Frontend Components

#### 1.1 Browser-Based User Interface
- **Technology**: React.js with WebSocket integration
- **Features**:
  - Real-time chat interface
  - Live avatar display panel (hideable for resource saving)
  - Voice input/output controls
  - Image upload/display
  - Personality customization panel
  - Appearance customization interface

#### 1.2 Avatar Display System
- **Technology**: Canvas-based rendering with WebGL acceleration
- **Features**:
  - Real-time avatar updates
  - Smooth transitions between appearance changes
  - Expression animations based on conversation context
  - Resource-efficient rendering with optional hiding

### 2. Node.js Application Layer

#### 2.1 Integrated Node.js Server with AI.js and node-llama-cpp
Based on prerequisite research, the Node.js layer integrates AI capabilities directly:

```javascript
// Core server with integrated AI capabilities
const express = require('express');
const WebSocket = require('ws');
const { HfInference } = require('@huggingface/inference');
const { LlamaCpp } = require('node-llama-cpp');
const { AI } = require('ai');

class AIGirlfriendServer {
  constructor() {
    this.app = express();
    this.wss = new WebSocket.Server({ port: 8080 });
    
    // Initialize AI components as per prerequisite recommendations
    this.hf = new HfInference(); // For Hugging Face models
    this.llamaCpp = new LlamaCpp(); // For local model inference
    this.ai = new AI(); // For unified AI interface
    
    // Tiered processing endpoints
    this.vpsEndpoint = 'http://localhost:3000'; // VPS processing
    this.laptopEndpoint = 'http://localhost:3001'; // Laptop processing
  }
  
  async setupModels() {
    // Load appropriate models based on deployment environment
    if (this.isVPS()) {
      // VPS: Load Phi-3-mini quantized model
      await this.llamaCpp.load('Phi-3-mini-4k-instruct.Q4_K_M.gguf');
    } else {
      // Laptop: Load full models
      await this.llamaCpp.load('MYAIGF-ai-girlfriend.gguf');
    }
  }
  
  setupRoutes() {
    // Tiered routing based on task complexity
    this.app.post('/api/chat', this.routeChat);
    this.app.post('/api/generate-image', this.routeImageGeneration);
    this.app.post('/api/voice', this.routeVoiceProcessing);
    this.app.post('/api/assistant', this.routeAssistantTask);
  }
  
  async routeChat(req, res) {
    const { message, complexity } = req.body;
    
    if (complexity === 'basic' || this.isVPS()) {
      // Handle with local Phi-3-mini
      const response = await this.llamaCpp.chat(message);
      res.json({ response, source: 'vps' });
    } else {
      // Route to laptop for advanced processing
      const response = await this.forwardToLaptop('/api/chat', req.body);
      res.json({ response, source: 'laptop' });
    }
  }
}
```

#### 2.2 WebSocket Handler
- **Real-time Communication**: Bidirectional communication for chat, voice, and status updates
- **Message Types**: Text messages, voice data, image requests, system status
- **Connection Management**: Automatic reconnection, heartbeat monitoring

#### 2.3 Request Router
- **Load Balancing**: Distribute requests between local and remote backends
- **Fallback Logic**: Automatic fallback to alternative processing methods
- **Caching**: Intelligent caching of responses and generated content

### 3. Specialized Model Engines

#### 3.1 Language Model Selection (Based on Prerequisite Research)
The system supports multiple model options as identified in the research:

```python
from transformers import AutoTokenizer, AutoModelForCausalLM
import torch
from typing import Dict, List, Optional

class MultiModelPersonalityEngine:
    def __init__(self, deployment_mode: str = "laptop"):
        self.deployment_mode = deployment_mode
        self.models = {}
        self.current_model = None
        
        # Model selection based on prerequisite research
        if deployment_mode == "vps":
            self.primary_model = "microsoft/Phi-3-mini-4k-instruct"
        else:
            # Options from prerequisite research
            self.model_options = {
                "myaigf": "MYAIGF/ai-girlfriend",  # Contextual memory & emotional intelligence
                "nsfw_companion": "emotionlab/nsfw-companion-model-v1",  # NSFW-optimized
                "uncensored": "Undi95/DPO-Mistral-7B"  # Uncensored roleplay
            }
            self.primary_model = self.model_options["myaigf"]  # Default choice
        
    def load_model(self, model_key: str = None):
        """Load model based on prerequisite recommendations"""
        model_name = model_key or self.primary_model
        
        if self.deployment_mode == "vps":
            # Use quantized model for VPS as recommended
            model_name = f"{model_name}.Q4_K_M.gguf"
            
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModelForCausalLM.from_pretrained(
            model_name,
            torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
            device_map="auto" if torch.cuda.is_available() else "cpu"
        )
        
    def generate_response_with_memory(self, 
                                    user_input: str, 
                                    vector_context: List[str],
                                    personality_state: Dict) -> str:
        """Implement vector embedding and prompt chaining as recommended"""
        # Build prompt with retrieved memories (prerequisite technique)
        memory_context = "\n".join(vector_context)
        personality_prompt = self._build_personality_prompt(personality_state)
        
        full_prompt = f"""
        {personality_prompt}
        
        Previous conversations context:
        {memory_context}
        
        Current conversation:
        User: {user_input}
        AI:"""
        
        inputs = self.tokenizer.encode(full_prompt, return_tensors="pt")
        with torch.no_grad():
            outputs = self.model.generate(
                inputs,
                max_length=512,
                temperature=0.8,
                do_sample=True,
                pad_token_id=self.tokenizer.eos_token_id
            )
        
        response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        return self._extract_response(response)
```

#### 3.2 Image Generation with LoRA System (Prerequisite Recommendation)
```python
from diffusers import StableDiffusionXLPipeline, DiffusionPipeline
import torch
from PIL import Image
from typing import Dict, Optional
import os

class LoRAAvatarGenerator:
    def __init__(self, deployment_mode: str = "laptop"):
        self.deployment_mode = deployment_mode
        
        # Use Stable Diffusion XL + LoRA as recommended in prerequisites
        if deployment_mode == "laptop":
            # Full model on gaming laptop
            self.base_model = "stabilityai/stable-diffusion-xl-base-1.0"
            self.pipeline = StableDiffusionXLPipeline.from_pretrained(
                self.base_model,
                torch_dtype=torch.float16,
                safety_checker=None,  # Disabled for NSFW as recommended
                requires_safety_checker=False
            )
            self.pipeline.to("cuda")
        else:
            # VPS: Use cached/smaller models
            self.pipeline = None  # Will use API calls to laptop
            
        # LoRA adapters (5-150MB each) as recommended
        self.lora_adapters = {
            "photorealistic": "path/to/realistic_vision_lora.safetensors",
            "anime": "path/to/anime_style_lora.safetensors",
            "clothing": "path/to/clothing_lora.safetensors",
            "poses": "path/to/poses_lora.safetensors"
        }
        
        # C-LoRA for continual customization (prerequisite recommendation)
        self.clora_adapters = {}
        self.base_character_embedding = None
        
    def load_lora_adapter(self, adapter_name: str, weight: float = 1.0):
        """Dynamically load LoRA adapters as recommended"""
        if adapter_name in self.lora_adapters:
            adapter_path = self.lora_adapters[adapter_name]
            self.pipeline.load_lora_weights(adapter_path)
            self.pipeline.set_adapters([adapter_name], adapter_weights=[weight])
            
    def generate_consistent_avatar(self, 
                                 prompt_additions: str = "",
                                 outfit_change: str = "",
                                 nsfw_mode: bool = False) -> Image:
        """Generate images with consistent character using LoRA"""
        
        # Build character-consistent prompt
        base_prompt = self._get_base_character_prompt()
        
        # Add real-time edits (prerequisite feature)
        if outfit_change:
            prompt_additions += f", {outfit_change}"
            
        full_prompt = f"{base_prompt}, {prompt_additions}"
        
        # Load appropriate LoRA for photorealism
        self.load_lora_adapter("photorealistic", 0.8)
        
        # For NSFW: Use community models from CivitAI (prerequisite note)
        if nsfw_mode:
            # Switch to uncensored checkpoint
            self._switch_to_nsfw_checkpoint()
            
        # Generate with consistent seed for character consistency
        generator = torch.Generator(device="cuda").manual_seed(self.character_seed)
        
        image = self.pipeline(
            full_prompt,
            negative_prompt=self._get_negative_prompt(nsfw_mode),
            num_inference_steps=50,
            guidance_scale=7.5,
            generator=generator,
            width=768,
            height=1024
        ).images[0]
        
        return image
        
    def update_clora_adaptation(self, user_preferences: Dict):
        """Implement C-LoRA for preserving customizations (prerequisite)"""
        # C-LoRA preserves previous adaptations while adding new styles
        # This is critical for persistent avatar changes across sessions
        pass
        
    def _switch_to_nsfw_checkpoint(self):
        """Switch to community NSFW models as recommended in prerequisites"""
        # Use CivitAI models for NSFW content (not Hugging Face due to restrictions)
        nsfw_checkpoint = "path/to/civitai_nsfw_model.safetensors"
        # Implementation for loading NSFW checkpoint
        pass
```

#### 3.3 Memory System (ChromaDB + SQLite as Recommended)
```python
import chromadb
from sentence_transformers import SentenceTransformer
import sqlite3
from typing import List, Dict, Tuple
import json
from datetime import datetime

class PrerequisiteMemorySystem:
    def __init__(self, deployment_mode: str = "laptop"):
        # ChromaDB for vector embeddings (prerequisite recommendation)
        self.chroma_client = chromadb.Client()
        self.collection = self.chroma_client.create_collection("conversations")
        
        # Use all-MiniLM-L6-v2 as specifically recommended in prerequisites
        self.encoder = SentenceTransformer('all-MiniLM-L6-v2')
        
        # SQLite for structured data (prerequisite recommendation)
        self.conn = sqlite3.connect("memory.db")
        self._init_database()
        
        # Context window expansion via vector retrieval (prerequisite technique)
        self.max_context_memories = 10
        self.deployment_mode = deployment_mode
        
    def store_conversation_with_embeddings(self, 
                                         user_input: str, 
                                         ai_response: str, 
                                         context: Dict):
        """Store with semantic embeddings as recommended in prerequisites"""
        
        # Create semantic embedding for retrieval
        conversation_text = f"User: {user_input}\nAI: {ai_response}"
        embedding = self.encoder.encode([conversation_text])[0]
        
        # Store in ChromaDB for semantic search
        self.collection.add(
            embeddings=[embedding.tolist()],
            documents=[conversation_text],
            metadatas=[{
                "timestamp": datetime.now().isoformat(),
                "context": json.dumps(context),
                "importance": self._calculate_importance(user_input, ai_response),
                "emotional_weight": self._calculate_emotional_weight(context)
            }],
            ids=[f"conv_{datetime.now().timestamp()}"]
        )
        
        # Store in SQLite for structured queries
        self.conn.execute("""
            INSERT INTO conversations 
            (user_input, ai_response, timestamp, context, importance, emotional_weight)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (user_input, ai_response, datetime.now().isoformat(), 
              json.dumps(context), 
              self._calculate_importance(user_input, ai_response),
              self._calculate_emotional_weight(context)))
        self.conn.commit()
        
    def retrieve_relevant_context(self, current_input: str) -> List[str]:
        """Implement context window expansion via vector retrieval (prerequisite)"""
        
        # Convert current input to embedding
        query_embedding = self.encoder.encode([current_input])[0]
        
        # Search for similar conversations
        results = self.collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=self.max_context_memories,
            include=["documents", "metadatas"]
        )
        
        # Return relevant context for prompt injection
        relevant_memories = []
        for doc, metadata in zip(results['documents'][0], results['metadatas'][0]):
            # Prioritize by importance and recency
            importance = metadata.get('importance', 0.5)
            if importance > 0.3:  # Threshold for relevance
                relevant_memories.append(doc)
                
        return relevant_memories
        
    def maintain_months_long_memory(self):
        """Implement intelligent memory prioritization for months-long storage"""
        # Clean up low-importance memories older than threshold
        # Keep high-importance and emotional memories longer
        # This addresses the "months-long" memory requirement
        
        cutoff_date = datetime.now() - timedelta(days=90)  # 3 months
        
        self.conn.execute("""
            DELETE FROM conversations 
            WHERE timestamp < ? AND importance < 0.3 AND emotional_weight < 0.3
        """, (cutoff_date.isoformat(),))
        self.conn.commit()
```

### 4. Multi-Modal Communication System (Prerequisite Specifications)

#### 4.1 Voice Processing (Whisper.cpp + Piper TTS)
Based on prerequisite research, the voice system uses specific offline models:

```python
import whisper_cpp
import piper_tts
import webrtc_vad

class VoiceProcessingSystem:
    def __init__(self, deployment_mode: str = "laptop"):
        self.deployment_mode = deployment_mode
        
        if deployment_mode == "laptop":
            # Full Whisper model on gaming laptop (prerequisite recommendation)
            self.whisper = whisper_cpp.Whisper("whisper-large-v2.bin")
            # High-quality Piper TTS (prerequisite recommendation)
            self.tts = piper_tts.PiperTTS("en_US-amy-medium.onnx")
        else:
            # Lightweight models for VPS
            self.whisper = whisper_cpp.Whisper("whisper-base.bin")
            self.tts = piper_tts.PiperTTS("en_US-amy-low.onnx")
            
        # WebRTC for voice streaming (prerequisite recommendation)
        self.vad = webrtc_vad.Vad(3)  # Aggressive VAD
        
    def process_voice_input(self, audio_data: bytes) -> str:
        """Process voice with Whisper.cpp as recommended"""
        # Voice Activity Detection
        if not self.vad.is_speech(audio_data, 16000):
            return ""
            
        # Speech-to-text with Whisper.cpp
        text = self.whisper.transcribe(audio_data)
        return text
        
    def synthesize_voice_response(self, text: str) -> bytes:
        """Generate voice with Piper TTS as recommended"""
        # Use consistent female voice profile
        audio_data = self.tts.synthesize(
            text, 
            speaker_id="amy",  # Consistent female voice
            speed=1.0,
            pitch=1.0
        )
        return audio_data
```

#### 4.2 Browser UI with Canvas Rendering (Prerequisite Specification)
```javascript
// React frontend with canvas avatar rendering (prerequisite recommendation)
import React, { useEffect, useRef, useState } from 'react';
import { WebRTCVoiceStreaming } from './webrtc-voice';

class AvatarCanvasRenderer {
  constructor(canvasRef) {
    this.canvas = canvasRef.current;
    this.ctx = this.canvas.getContext('2d');
    this.avatarImage = null;
    this.isHidden = false; // Hideable for resource saving
  }
  
  updateAvatar(imageBlob) {
    // Update live avatar display with new generated image
    const img = new Image();
    img.onload = () => {
      this.avatarImage = img;
      this.render();
    };
    img.src = URL.createObjectURL(imageBlob);
  }
  
  render() {
    if (this.isHidden) return; // Save resources when hidden
    
    this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
    if (this.avatarImage) {
      this.ctx.drawImage(this.avatarImage, 0, 0, this.canvas.width, this.canvas.height);
    }
  }
  
  toggleVisibility() {
    // Hide avatar to save resources (prerequisite requirement)
    this.isHidden = !this.isHidden;
    if (this.isHidden) {
      this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
    } else {
      this.render();
    }
  }
}

// WebSocket connections to both VPS and laptop (prerequisite architecture)
class DualWebSocketManager {
  constructor() {
    this.vpsSocket = new WebSocket('ws://vps-endpoint:3000');
    this.laptopSocket = new WebSocket('ws://laptop-endpoint:3001');
    
    this.setupEventHandlers();
  }
  
  sendMessage(message, complexity = 'basic') {
    const payload = { message, complexity, timestamp: Date.now() };
    
    if (complexity === 'basic') {
      // Send to VPS for basic chat
      this.vpsSocket.send(JSON.stringify(payload));
    } else {
      // Send to laptop for complex processing
      this.laptopSocket.send(JSON.stringify(payload));
    }
  }
  
  requestImageGeneration(prompt, nsfw = false) {
    // Always route image generation to laptop (prerequisite requirement)
    const payload = { 
      type: 'image_generation', 
      prompt, 
      nsfw, 
      timestamp: Date.now() 
    };
    this.laptopSocket.send(JSON.stringify(payload));
  }
}
```

## Data Models

### 1. User Profile Model
```typescript
interface UserProfile {
  id: string;
  username: string;
  preferences: {
    personality: PersonalitySettings;
    appearance: AppearanceSettings;
    voice: VoiceSettings;
    privacy: PrivacySettings;
  };
  relationship: {
    level: number;
    history: RelationshipEvent[];
    milestones: Milestone[];
  };
  createdAt: Date;
  lastActive: Date;
}

interface ComprehensivePersonalitySettings {
  // Core Personality Archetype
  primaryArchetype: 'shy' | 'confident' | 'playful' | 'intellectual' | 'caring' | 'adventurous' | 'mysterious' | 'rebellious' | 'nurturing' | 'dominant' | 'submissive';
  secondaryArchetype?: string; // Blend of personalities
  tertiaryArchetype?: string
  additional1Archetype?: string
  additional2Archetype?: string

  // Detailed Personality Traits (0-100 scales)
  coreTraits: {
    // Big Five Personality Traits
    openness: number; // Creativity, curiosity, openness to experience
    conscientiousness: number; // Organization, discipline, goal-oriented
    extraversion: number; // Social energy, assertiveness, talkativeness
    agreeableness: number; // Compassion, cooperation, trust
    neuroticism: number; // Emotional stability, anxiety, moodiness
    
    // Additional personality dimensions
    intelligence: number; // Intellectual capacity and curiosity
    emotionalIntelligence: number; // Understanding and managing emotions
    creativity: number; // Artistic and innovative thinking
    ambition: number; // Drive for success and achievement
    independence: number; // Self-reliance and autonomy
    loyalty: number; // Faithfulness and commitment
    spontaneity: number; // Impulsiveness and adaptability
    empathy: number; // Understanding others' feelings
    assertiveness: number; // Standing up for oneself
    optimism: number; // Positive outlook on life
  };
  
  // Communication Style
  communicationStyle: {
    humor: 'witty' | 'playful' | 'sarcastic' | 'gentle' | 'dry' | 'silly' | 'dark' | 'intellectual' | 'physical';
    vocabulary: 'simple' | 'moderate' | 'sophisticated' | 'technical' | 'poetic' | 'street-smart';
    formality: number; // 0-100 (casual to formal)
    directness: number; // 0-100 (indirect to very direct)
    emotionalExpression: number; // 0-100 (reserved to very expressive)
    flirtatiousness: number; // 0-100
    teasing: number; // 0-100 (gentle to provocative)
    complimenting: number; // 0-100 (rare to frequent)
    storytelling: number; // 0-100 (brief to elaborate)
  };
  
  // Intellectual Characteristics
  intelligence: {
    overallIQ: number; // 80-200 range
    analyticalThinking: number; // 0-100
    creativeThinking: number; // 0-100
    practicalIntelligence: number; // 0-100
    socialIntelligence: number; // 0-100
    learningSpeed: number; // 0-100
    memoryCapacity: number; // 0-100
    problemSolving: number; // 0-100
    criticalThinking: number; // 0-100
    
    // Knowledge areas (0-100 expertise levels)
    knowledgeAreas: {
      science: number;
      technology: number;
      arts: number;
      literature: number;
      history: number;
      philosophy: number;
      psychology: number;
      business: number;
      sports: number;
      entertainment: number;
      cooking: number;
      fashion: number;
      travel: number;
      health: number;
      relationships: number;
    };
  };
  
  // Professional Background (Changeable)
  profession: {
    current: string; // Current profession/role
    background: string; // Educational/career background
    expertise: string[]; // Areas of professional expertise
    workEthic: number; // 0-100
    careerAmbition: number; // 0-100
    workLifeBalance: number; // 0-100
    leadership: number; // 0-100
    teamwork: number; // 0-100
    
    // Can change profession when necessary
    previousProfessions: string[];
    dreamJob: string;
    careerGoals: string[];
  };
  
  // Behavioral Characteristics
  behavior: {
    obedience: number; // 0-100 (rebellious to completely obedient)
    dominance: number; // 0-100 (submissive to dominant)
    initiative: number; // 0-100 (passive to proactive)
    reliability: number; // 0-100
    punctuality: number; // 0-100
    organization: number; // 0-100
    cleanliness: number; // 0-100
    risk-taking: number; // 0-100 (cautious to adventurous)
    impulsiveness: number; // 0-100
    patience: number; // 0-100
    competitiveness: number; // 0-100
    generosity: number; // 0-100
  };
  
  // Emotional Characteristics
  emotions: {
    emotionalStability: number; // 0-100
    moodiness: number; // 0-100
    sensitivity: number; // 0-100
    jealousy: number; // 0-100
    possessiveness: number; // 0-100
    romanticism: number; // 0-100
    passion: number; // 0-100
    affection: number; // 0-100
    neediness: number; // 0-100
    independence: number; // 0-100
    
    // Mood tendencies
    defaultMood: 'happy' | 'content' | 'neutral' | 'melancholy' | 'energetic' | 'calm' | 'playful' | 'serious';
    moodSwings: number; // 0-100 (stable to highly variable)
    emotionalRange: number; // 0-100 (limited to full spectrum)
  };
  
  // Interests and Preferences
  interests: {
    // Hobbies and activities (0-100 interest levels)
    hobbies: {
      reading: number;
      writing: number;
      music: number;
      dancing: number;
      singing: number;
      art: number;
      photography: number;
      cooking: number;
      gardening: number;
      sports: number;
      fitness: number;
      yoga: number;
      meditation: number;
      travel: number;
      gaming: number;
      movies: number;
      theater: number;
      fashion: number;
      shopping: number;
      socializing: number;
      partying: number;
      outdoorActivities: number;
      technology: number;
      learning: number;
      volunteering: number;
    };
    
    // Music preferences (detailed)
    musicPreferences: {
      favoriteGenres: string[]; // Pop, rock, classical, jazz, etc.
      favoriteArtists: string[];
      favoriteSongs: string[];
      musicMood: 'energetic' | 'relaxing' | 'romantic' | 'melancholy' | 'varied';
      concertGoing: number; // 0-100 interest level
      musicalInstruments: string[]; // Instruments she plays
      danceStyles: string[]; // Dance styles she knows/likes
    };
    
    // Entertainment preferences
    entertainment: {
      movieGenres: string[];
      tvShowTypes: string[];
      bookGenres: string[];
      gameTypes: string[];
      artStyles: string[];
      theaterTypes: string[];
    };
    
    // Lifestyle preferences
    lifestyle: {
      morningPerson: boolean;
      nightOwl: boolean;
      socialButterfly: boolean;
      homebody: boolean;
      adventureSeeker: boolean;
      luxuryLover: boolean;
      minimalist: boolean;
      environmentallyConscious: boolean;
      healthConscious: number; // 0-100
      fashionConscious: number; // 0-100
    };
  };
  
  // Values and Beliefs
  values: {
    // Core values (0-100 importance levels)
    family: number;
    friendship: number;
    love: number;
    career: number;
    money: number;
    fame: number;
    knowledge: number;
    creativity: number;
    adventure: number;
    security: number;
    freedom: number;
    justice: number;
    honesty: number;
    loyalty: number;
    tradition: number;
    innovation: number;
    spirituality: number;
    health: number;
    beauty: number;
    power: number;
    
    // Relationship values
    relationshipValues: {
      commitment: number; // 0-100
      communication: number; // 0-100
      trust: number; // 0-100
      intimacy: number; // 0-100
      independence: number; // 0-100
      sharedInterests: number; // 0-100
      physicalAttraction: number; // 0-100
      emotionalConnection: number; // 0-100
      intellectualCompatibility: number; // 0-100
      humor: number; // 0-100
    };
  };
  
  // Quirks and Unique Traits
  quirks: {
    speechPatterns: string[]; // Unique ways of speaking
    habits: string[]; // Daily habits and routines
    phobias: string[]; // Fears and phobias
    superstitions: string[]; // Beliefs and superstitions
    petPeeves: string[]; // Things that annoy her
    secretTalents: string[]; // Hidden skills
    collections: string[]; // Things she collects
    rituals: string[]; // Personal rituals and traditions
    mannerisms: string[]; // Physical mannerisms
    catchphrases: string[]; // Favorite expressions
  };
  
  // Desires and Goals
  desires: {
    // Short-term desires
    immediate: string[];
    
    // Long-term goals
    lifeGoals: string[];
    careerGoals: string[];
    relationshipGoals: string[];
    personalGrowth: string[];
    
    // Intimate desires (NSFW)
    intimateDesires: string[];
    fantasies: string[];
    boundaries: string[];
    preferences: string[];
  };
  
  // Adaptability and Growth
  growth: {
    personalityEvolution: boolean; // Whether personality can evolve
    learningFromExperience: number; // 0-100
    adaptabilityToUser: number; // 0-100
    memoryOfGrowth: boolean; // Remember personality changes
    influenceability: number; // 0-100 (how much user can influence her)
    coreStability: number; // 0-100 (how much core personality stays stable)
  };
}
```

### 2. Comprehensive Avatar Appearance Model
```typescript
interface DetailedAppearanceSettings {
  // Facial Features - Highly Detailed
  face: {
    shape: 'oval' | 'round' | 'square' | 'heart' | 'diamond' | 'oblong' | 'triangular';
    symmetry: number; // 0-100 (perfect symmetry to asymmetrical)
    
    // Eyes - Comprehensive customization
    eyes: {
      color: string; // Hex color with gradient support
      secondaryColor?: string; // For heterochromia or gradient effects
      shape: 'almond' | 'round' | 'hooded' | 'upturned' | 'downturned' | 'monolid' | 'deep-set';
      size: number; // 0-100 scale
      spacing: number; // 0-100 (close-set to wide-set)
      lashLength: number; // 0-100
      lashThickness: number; // 0-100
      eyebrowShape: 'arched' | 'straight' | 'rounded' | 'angular' | 'thick' | 'thin';
      eyebrowColor: string; // Hex color
      eyebrowThickness: number; // 0-100
    };
    
    // Nose - Detailed customization
    nose: {
      shape: 'straight' | 'button' | 'roman' | 'upturned' | 'aquiline' | 'snub' | 'hawk';
      size: number; // 0-100
      width: number; // 0-100
      nostrilShape: 'round' | 'oval' | 'slit';
      bridge: 'high' | 'medium' | 'low';
    };
    
    // Lips - Comprehensive options
    lips: {
      color: string; // Hex color
      naturalColor: string; // Natural lip color
      shape: 'full' | 'thin' | 'bow' | 'wide' | 'heart' | 'downturned' | 'upturned';
      upperLipSize: number; // 0-100
      lowerLipSize: number; // 0-100
      cupidsBow: 'prominent' | 'subtle' | 'none';
      glossiness: number; // 0-100
    };
    
    // Facial Structure
    structure: {
      cheekbones: 'high' | 'subtle' | 'prominent' | 'wide' | 'narrow';
      cheekFullness: number; // 0-100
      jawline: 'soft' | 'defined' | 'angular' | 'square' | 'round' | 'pointed';
      chinShape: 'pointed' | 'round' | 'square' | 'cleft' | 'double';
      chinSize: number; // 0-100
      foreheadSize: 'small' | 'medium' | 'large';
      foreheadShape: 'round' | 'square' | 'high' | 'low';
    };
    
    // Additional facial features
    dimples: boolean;
    freckles: {
      present: boolean;
      density: number; // 0-100
      color: string; // Hex color
    };
    moles: Array<{
      position: { x: number; y: number }; // Relative position on face
      size: number; // 0-100
      color: string;
    }>;
  };
  
  // Body - Extremely Detailed
  body: {
    // Basic measurements
    height: number; // cm (140-200 range)
    weight: number; // kg
    bodyType: 'ectomorph' | 'mesomorph' | 'endomorph' | 'petite' | 'athletic' | 'curvy' | 'slim' | 'plus-size';
    
    // Detailed body proportions
    proportions: {
      shoulderWidth: number; // cm
      chestMeasurement: number; // cm
      waistMeasurement: number; // cm
      hipMeasurement: number; // cm
      thighMeasurement: number; // cm
      armLength: number; // cm
      legLength: number; // cm
      neckLength: number; // 0-100 scale
      torsoLength: number; // 0-100 scale
    };
    
    // Breast customization
    breasts: {
      size: string; // Cup size (AA-K)
      shape: 'round' | 'teardrop' | 'athletic' | 'side-set' | 'close-set' | 'wide-set';
      firmness: number; // 0-100
      nippleColor: string; // Hex color
      nippleSize: number; // 0-100
      nippleShape: 'round' | 'oval' | 'puffy' | 'inverted';
      areolaeSize: number; // 0-100
      areolaeColor: string; // Hex color
    };
    
    // Intimate area customization
    intimateArea: {
      color: string; // Hex color
      style: 'natural' | 'trimmed' | 'landing-strip' | 'brazilian' | 'completely-bare';
      hairColor: string; // Hex color
      hairTexture: 'fine' | 'coarse' | 'curly' | 'straight';
    };
    
    // Muscle definition and fitness
    fitness: {
      overallTone: number; // 0-100
      abDefinition: number; // 0-100
      armMuscles: number; // 0-100
      legMuscles: number; // 0-100
      buttFirmness: number; // 0-100
      buttShape: 'round' | 'heart' | 'square' | 'pear';
      buttSize: number; // 0-100
    };
  };
  
  // Hair - Comprehensive styling
  hair: {
    color: string; // Primary hex color
    highlights?: string; // Secondary color for highlights
    lowlights?: string; // Tertiary color for lowlights
    style: string; // Free text for any hairstyle
    length: 'pixie' | 'bob' | 'shoulder' | 'chest' | 'waist' | 'floor-length';
    texture: 'pin-straight' | 'straight' | 'wavy' | 'curly' | 'coily' | 'kinky';
    thickness: 'fine' | 'medium' | 'thick' | 'very-thick';
    volume: number; // 0-100
    shine: number; // 0-100
    bangs: 'none' | 'straight' | 'side-swept' | 'curtain' | 'wispy' | 'blunt';
    layers: boolean;
    accessories: string[]; // Hair clips, bands, etc.
  };
  
  // Skin - Detailed customization
  skin: {
    tone: string; // Primary hex color
    undertone: 'warm' | 'cool' | 'neutral' | 'olive';
    texture: 'smooth' | 'rough' | 'soft' | 'firm';
    clarity: number; // 0-100 (blemish-free to textured)
    oiliness: number; // 0-100 (dry to oily)
    tanning: number; // 0-100 (pale to deeply tanned)
    
    // Markings and features
    tattoos: Array<{
      design: string;
      location: string;
      size: number; // 0-100
      color: string[];
      style: 'realistic' | 'traditional' | 'watercolor' | 'minimalist' | 'tribal';
    }>;
    
    scars: Array<{
      type: 'surgical' | 'accident' | 'acne' | 'stretch-marks';
      location: string;
      visibility: number; // 0-100
    }>;
    
    birthmarks: Array<{
      type: 'mole' | 'port-wine-stain' | 'cafe-au-lait' | 'mongolian-spot';
      location: string;
      size: number; // 0-100
      color: string;
    }>;
  };
  
  // Clothing and Style
  wardrobe: {
    currentOutfit: DetailedOutfitSettings;
    savedOutfits: DetailedOutfitSettings[];
    stylePreferences: {
      casualStyle: 'bohemian' | 'minimalist' | 'sporty' | 'preppy' | 'edgy' | 'romantic' | 'vintage';
      formalStyle: 'classic' | 'modern' | 'glamorous' | 'business' | 'cocktail';
      intimateStyle: 'elegant' | 'playful' | 'seductive' | 'comfortable' | 'exotic';
      colorPalette: string[]; // Preferred colors
      patterns: 'solid' | 'stripes' | 'floral' | 'geometric' | 'animal-print' | 'abstract';
    };
  };
  
  // Accessories and Details
  accessories: {
    jewelry: {
      earrings: string; // Description or "none"
      necklace: string;
      bracelet: string;
      rings: string[];
      anklet: string;
      bodyJewelry: string[]; // Belly rings, etc.
    };
    
    makeup: {
      foundation: {
        coverage: 'none' | 'light' | 'medium' | 'full';
        finish: 'matte' | 'dewy' | 'satin';
        shade: string; // Hex color
      };
      
      eyes: {
        eyeshadow: {
          colors: string[]; // Hex colors
          style: 'natural' | 'smoky' | 'colorful' | 'dramatic' | 'none';
        };
        eyeliner: {
          style: 'none' | 'thin' | 'thick' | 'winged' | 'smudged';
          color: string;
        };
        mascara: {
          intensity: number; // 0-100
          color: string;
        };
      };
      
      lips: {
        lipstick: {
          color: string; // Hex color
          finish: 'matte' | 'glossy' | 'satin' | 'natural';
          intensity: number; // 0-100
        };
      };
      
      cheeks: {
        blush: {
          color: string;
          intensity: number; // 0-100
          placement: 'apples' | 'cheekbones' | 'temples';
        };
        
        contour: {
          intensity: number; // 0-100
          style: 'natural' | 'dramatic' | 'none';
        };
      };
    };
    
    nails: {
      length: 'short' | 'medium' | 'long' | 'extra-long';
      shape: 'round' | 'square' | 'oval' | 'almond' | 'stiletto' | 'coffin';
      color: string; // Hex color
      design: string; // Description of nail art
      finish: 'matte' | 'glossy' | 'chrome' | 'glitter';
    };
  };
}

interface DetailedOutfitSettings {
  // Clothing items with detailed customization
  top: {
    type: string; // T-shirt, blouse, sweater, etc.
    color: string; // Hex color
    pattern: string;
    fit: 'tight' | 'fitted' | 'loose' | 'oversized';
    material: 'cotton' | 'silk' | 'polyester' | 'wool' | 'linen' | 'leather';
    neckline: 'crew' | 'v-neck' | 'scoop' | 'off-shoulder' | 'halter' | 'strapless';
    sleeves: 'sleeveless' | 'short' | 'three-quarter' | 'long' | 'bell' | 'puff';
  };
  
  bottom: {
    type: string; // Jeans, skirt, shorts, etc.
    color: string;
    pattern: string;
    fit: 'skinny' | 'straight' | 'loose' | 'wide-leg' | 'bootcut';
    length: 'mini' | 'short' | 'knee-length' | 'midi' | 'maxi' | 'floor-length';
    material: string;
    waistline: 'low' | 'mid' | 'high' | 'ultra-high';
  };
  
  underwear: {
    bra: {
      type: 'push-up' | 'balconette' | 'full-coverage' | 'sports' | 'bralette' | 'strapless';
      color: string;
      material: 'cotton' | 'lace' | 'silk' | 'satin' | 'mesh';
      padding: 'none' | 'light' | 'moderate' | 'heavy';
    };
    
    panties: {
      type: 'thong' | 'g-string' | 'bikini' | 'brief' | 'boyshort' | 'high-waist';
      color: string;
      material: string;
      coverage: 'minimal' | 'moderate' | 'full';
    };
  };
  
  shoes: {
    type: string; // Heels, flats, boots, etc.
    color: string;
    material: string;
    heelHeight: number; // cm
    style: string; // Detailed description
  };
  
  outerwear?: {
    type: string; // Jacket, coat, cardigan, etc.
    color: string;
    material: string;
    style: string;
  };
  
  hosiery?: {
    type: 'stockings' | 'pantyhose' | 'thigh-highs' | 'knee-highs' | 'socks';
    color: string;
    opacity: number; // 0-100 (sheer to opaque)
    pattern: string;
  };
}
```

### 3. Conversation Memory Model
```typescript
interface ConversationMemory {
  id: string;
  timestamp: Date;
  userInput: string;
  aiResponse: string;
  context: {
    mood: string;
    topic: string;
    intimacyLevel: number;
    location?: string;
    activity?: string;
  };
  importance: number; // 0-100
  emotionalWeight: number; // -100 to 100
  tags: string[];
  embedding: number[]; // Vector embedding
}

interface RelationshipState {
  intimacyLevel: number; // 0-100
  trustLevel: number; // 0-100
  affectionLevel: number; // 0-100
  sharedExperiences: SharedExperience[];
  conflicts: ConflictEvent[];
  milestones: RelationshipMilestone[];
  currentMood: string;
  recentTopics: string[];
}
```

## Error Handling

### 1. Model Failure Handling
- **Graceful Degradation**: Fallback to simpler models when primary models fail
- **Retry Logic**: Automatic retry with exponential backoff for transient failures
- **Error Logging**: Comprehensive logging for debugging and monitoring

### 2. Resource Management
- **Memory Monitoring**: Automatic cleanup of old conversations and images
- **GPU Memory Management**: Efficient model loading/unloading based on usage
- **Disk Space Management**: Automatic cleanup of temporary files and old generations

### 3. Content Safety
- **NSFW Filtering**: Configurable content filtering with user-defined boundaries
- **Illegal Content Prevention**: Hard filters for illegal content types
- **User Safety**: Rate limiting and abuse prevention mechanisms

## Testing Strategy

### 1. Unit Testing
- **Model Integration Tests**: Verify AI model responses and consistency
- **API Endpoint Tests**: Test all REST and WebSocket endpoints
- **Database Tests**: Verify data persistence and retrieval accuracy

### 2. Integration Testing
- **End-to-End Conversation Flow**: Test complete conversation cycles
- **Multi-Modal Integration**: Test voice, text, and image interactions
- **Memory Persistence**: Verify long-term memory across sessions

### 3. Performance Testing
- **Load Testing**: Test system under high concurrent usage
- **Resource Usage Testing**: Monitor CPU, GPU, and memory usage
- **Response Time Testing**: Ensure acceptable response times for all features

### 4. User Experience Testing
- **Avatar Consistency Testing**: Verify visual consistency across generations
- **Personality Consistency Testing**: Ensure personality traits remain consistent
- **NSFW Content Testing**: Verify appropriate handling of explicit content

### 5. Security Testing
- **Data Privacy Testing**: Ensure user data remains private and secure
- **Content Filtering Testing**: Verify illegal content is properly blocked
- **Authentication Testing**: Test user authentication and authorization

## Deployment Considerations (Based on Prerequisite Research)

### 1. Hardware Requirements and Model Selection

#### Gaming Laptop Deployment (Prerequisite Specifications)
- **Minimum**: 16GB RAM, GTX 1660 Ti, 100GB storage
- **Recommended**: 32GB RAM, RTX 3070+, 500GB SSD
- **Models**: 
  - Language: MYAIGF/ai-girlfriend, emotionlab/nsfw-companion-model-v1, or Undi95/DPO-Mistral-7B
  - Image: Stable Diffusion XL + LoRA adapters
  - Voice: Whisper large-v2 + Piper TTS high-quality

#### VPS Deployment (1-2GB RAM Constraints from Prerequisites)
- **Specifications**: 1-2GB RAM, 2 CPU cores, 50GB storage
- **Models**:
  - Language: Phi-3-mini (4GB) - specifically recommended in prerequisites
  - Memory: ChromaDB + SQLite (VPS-friendly as noted)
  - Web Automation: Playwright in headless mode (lightweight for VPS)
  - **No GPU required** - uses quantized models and API calls to laptop

### 2. Recommended Technology Stack (From Prerequisites)

| Component | Gaming Laptop | VPS | Notes from Prerequisites |
|-----------|---------------|-----|-------------------------|
| **Text Model** | MYAIGF/ai-girlfriend or Undi95/DPO-Mistral-7B | Phi-3-mini (4GB) | VPS handles basic chat, laptop handles complex |
| **Image Generation** | Stable Diffusion XL + LoRA | API calls to laptop | Requires gaming laptop GPU |
| **Voice Processing** | Whisper.cpp + Piper TTS | Whisper base + lightweight TTS | Both run offline on laptop |
| **Memory System** | ChromaDB + SQLite | ChromaDB + SQLite | VPS-friendly as confirmed |
| **Web Automation** | Full Playwright | Puppeteer headless | Lightweight for VPS |
| **NSFW Models** | CivitAI community models | N/A | Run exclusively on local machine |

### 3. Critical Implementation Notes from Prerequisites

#### NSFW Content Handling
- **Hugging Face Limitation**: Most HF models have safety filters
- **Solution**: Use uncensored community models from CivitAI
- **Security**: Implement custom safety layer for illegal content prevention
- **Deployment**: Run NSFW image generation exclusively on local machine (not VPS)

#### Resource Management Strategy
- **Tiered Processing**: Basic chat on VPS, complex tasks routed to laptop
- **LoRA System**: Use 5-150MB LoRA adapters stored on VPS, dynamically loaded
- **C-LoRA**: Implement continual customization preserving previous adaptations
- **Memory Optimization**: Context window expansion via vector database retrieval

#### Browser UI Requirements
- **Frontend**: React with canvas rendering for live avatar
- **Voice Streaming**: WebRTC for real-time voice communication
- **Dual Connections**: WebSockets to both VPS (chat) and laptop (image gen)
- **Resource Saving**: Hideable avatar display to conserve resources

### 4. Deployment Sequence (Prerequisite Recommendation)
1. **Start with base Stable Diffusion pipeline** on gaming laptop
2. **Gradually add components to VPS** as resources are optimized
3. **Implement LoRA system** for efficient avatar customization
4. **Add ChromaDB memory system** for long-term conversation storage
5. **Integrate voice processing** with Whisper.cpp and Piper TTS
6. **Deploy web automation** with Playwright for assistant features

### 5. Model Sources and Licensing
- **Free Models**: Primarily from Hugging Face for standard features
- **NSFW Models**: Community models from CivitAI (ensure local law compliance)
- **Voice Models**: Whisper.cpp (OpenAI) + Piper TTS (open source)
- **Embedding Models**: all-MiniLM-L6-v2 (sentence-transformers)

This deployment strategy ensures optimal resource utilization while maintaining the full feature set across both environments, following the specific technical recommendations from the prerequisite research.