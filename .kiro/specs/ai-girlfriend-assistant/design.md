# Design Document

## Overview

This design document outlines the architecture for a standalone Windows desktop application that provides an AI girlfriend assistant with advanced personality simulation, visual avatar customization, NSFW content generation, and virtual assistant capabilities. The system is designed as a self-contained desktop application using Electron framework with a Python backend for AI processing, completely offline-capable, and supporting drag-and-drop model management.

## Architecture

### High-Level System Architecture

The system uses a hybrid Electron frontend + Python backend architecture optimized for standalone Windows deployment:

```mermaid
graph TB
    subgraph "Electron Desktop App"
        UI[React UI with Avatar Display]
        IPC[IPC Communication]
        FileSystem[Local File System Access]
        ModelManager[Drag & Drop Model Manager]
    end
    
    subgraph "Python AI Backend"
        FastAPI[FastAPI Server]
        ModelEngine[Multi-Model Engine]
        MemorySystem[ChromaDB + SQLite Memory]
        ImageGen[Stable Diffusion Pipeline]
        VoiceEngine[Whisper + Piper TTS]
        AssistantTools[Computer Automation Tools]
    end
    
    subgraph "Local Storage"
        ModelsDir[Models Directory]
        DatabaseDir[Database Files]
        UserData[User Data & Conversations]
        GeneratedContent[Generated Images & Audio]
    end
    
    subgraph "AI Models (Offline)"
        LLM[Language Models - GGUF Format]
        SDModels[Stable Diffusion Models]
        LoRAAdapters[LoRA Adapters]
        VoiceModels[Whisper & Piper Models]
    end
    
    UI --> IPC
    IPC --> FastAPI
    FastAPI --> ModelEngine
    FastAPI --> MemorySystem
    FastAPI --> ImageGen
    FastAPI --> VoiceEngine
    FastAPI --> AssistantTools
    
    ModelEngine --> LLM
    ImageGen --> SDModels
    ImageGen --> LoRAAdapters
    VoiceEngine --> VoiceModels
    
    ModelManager --> ModelsDir
    MemorySystem --> DatabaseDir
    FastAPI --> UserData
    ImageGen --> GeneratedContent
```

### Application Structure

```
ai-girlfriend-assistant/
├── electron-app/                 # Electron frontend
│   ├── src/
│   │   ├── main/                # Main process
│   │   ├── renderer/            # React UI
│   │   └── preload/             # Preload scripts
├── python-backend/              # Python AI backend
│   ├── api/                     # FastAPI endpoints
│   ├── models/                  # AI model handlers
│   ├── memory/                  # Memory system
│   ├── image_generation/        # Image generation
│   ├── voice/                   # Voice processing
│   └── assistant/               # Virtual assistant tools
├── models/                      # AI models storage
│   ├── language/                # LLM models (GGUF)
│   ├── image/                   # Stable Diffusion models
│   ├── lora/                    # LoRA adapters
│   └── voice/                   # Voice models
├── data/                        # User data
│   ├── agents/                  # Agent profiles
│   ├── conversations/           # Chat history
│   ├── generated/               # Generated content
│   └── database/                # SQLite & ChromaDB
└── installer/                   # Windows installer
```

## Components and Interfaces

### 1. Electron Frontend Components

#### 1.1 Main Process (Electron)
- **Window Management**: Creates and manages application windows
- **IPC Handler**: Handles communication with renderer process
- **Python Backend Launcher**: Starts and manages Python backend process
- **File System Access**: Provides secure file system access for model management
- **Auto-updater**: Handles application updates and model downloads

#### 1.2 Renderer Process (React UI)
```typescript
// Main application components
interface AppComponents {
  AgentCreator: React.FC;           // Agent creation workflow
  ChatInterface: React.FC;          // Main chat interface
  AvatarDisplay: React.FC;          // Avatar visualization
  PersonalityEditor: React.FC;      // Personality customization
  AppearanceEditor: React.FC;       // Avatar appearance editor
  ModelManager: React.FC;           // Drag & drop model management
  SettingsPanel: React.FC;          // Application settings
  VoiceControls: React.FC;          // Voice input/output controls
}

// Avatar Display Component
class AvatarDisplayComponent {
  private canvas: HTMLCanvasElement;
  private currentImage: HTMLImageElement;
  private isVisible: boolean = true;
  
  updateAvatar(imageBlob: Blob): void {
    // Update avatar display with new generated image
    const img = new Image();
    img.onload = () => {
      this.currentImage = img;
      this.render();
    };
    img.src = URL.createObjectURL(imageBlob);
  }
  
  toggleVisibility(): void {
    // Hide/show avatar to save resources
    this.isVisible = !this.isVisible;
    if (!this.isVisible) {
      this.canvas.style.display = 'none';
    } else {
      this.canvas.style.display = 'block';
      this.render();
    }
  }
  
  showClothedVersion(): void {
    // Display clothed version for customization
  }
  
  showUnclothedVersion(): void {
    // Display unclothed version for body customization
  }
}
```

#### 1.3 Model Manager Interface
```typescript
interface ModelManagerInterface {
  // Drag & drop model installation
  handleModelDrop(files: FileList): Promise<void>;
  
  // Model validation and installation
  validateModel(file: File): Promise<ModelValidationResult>;
  installModel(file: File, type: ModelType): Promise<void>;
  
  // Model switching
  switchLanguageModel(modelName: string): Promise<void>;
  switchImageModel(modelName: string): Promise<void>;
  
  // Model management
  listInstalledModels(): Promise<ModelList>;
  removeModel(modelName: string): Promise<void>;
  
  // Model download from Hugging Face/CivitAI
  downloadModel(url: string, type: ModelType): Promise<void>;
}

enum ModelType {
  LANGUAGE = 'language',
  IMAGE = 'image',
  LORA = 'lora',
  VOICE_STT = 'voice_stt',
  VOICE_TTS = 'voice_tts'
}
```

### 2. Python Backend Components

#### 2.1 FastAPI Server
```python
from fastapi import FastAPI, WebSocket, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from typing import Dict, List, Optional
import asyncio

class AIGirlfriendAPI:
    def __init__(self):
        self.app = FastAPI(title="AI Girlfriend Assistant API")
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        
        # Initialize components
        self.model_engine = MultiModelEngine()
        self.memory_system = MemorySystem()
        self.image_generator = ImageGenerator()
        self.voice_processor = VoiceProcessor()
        self.assistant_tools = AssistantTools()
        
        self.setup_routes()
    
    def setup_routes(self):
        @self.app.post("/api/chat")
        async def chat_endpoint(request: ChatRequest):
            # Handle text chat with personality and memory
            response = await self.model_engine.generate_response(
                user_input=request.message,
                agent_id=request.agent_id,
                context=await self.memory_system.get_relevant_context(
                    request.message, request.agent_id
                )
            )
            
            # Store conversation in memory
            await self.memory_system.store_conversation(
                request.agent_id, request.message, response
            )
            
            return {"response": response, "agent_id": request.agent_id}
        
        @self.app.post("/api/generate-image")
        async def generate_image_endpoint(request: ImageRequest):
            # Generate avatar images with current appearance settings
            image_data = await self.image_generator.generate_image(
                prompt=request.prompt,
                agent_id=request.agent_id,
                nsfw=request.nsfw,
                appearance_settings=request.appearance_settings
            )
            return {"image_data": image_data}
        
        @self.app.websocket("/ws/{agent_id}")
        async def websocket_endpoint(websocket: WebSocket, agent_id: str):
            # Real-time communication for voice and live updates
            await websocket.accept()
            try:
                while True:
                    data = await websocket.receive_json()
                    if data["type"] == "voice_input":
                        # Process voice input
                        text = await self.voice_processor.speech_to_text(
                            data["audio_data"]
                        )
                        response = await self.model_engine.generate_response(
                            text, agent_id
                        )
                        audio_response = await self.voice_processor.text_to_speech(
                            response, agent_id
                        )
                        await websocket.send_json({
                            "type": "voice_response",
                            "text": response,
                            "audio": audio_response
                        })
            except Exception as e:
                print(f"WebSocket error: {e}")
```

#### 2.2 Multi-Model Engine
```python
from transformers import AutoTokenizer, AutoModelForCausalLM
import torch
from llama_cpp import Llama
from typing import Dict, List, Optional
import json

class MultiModelEngine:
    def __init__(self):
        self.models: Dict[str, Any] = {}
        self.current_model = None
        self.model_configs = {}
        
        # Support for multiple model formats
        self.supported_formats = ['.gguf', '.bin', '.safetensors']
        
    async def load_model(self, model_path: str, model_type: str = "gguf"):
        """Load model with drag & drop support"""
        try:
            if model_type == "gguf":
                # Use llama.cpp for GGUF models (most efficient for CPU/GPU)
                model = Llama(
                    model_path=model_path,
                    n_ctx=4096,  # Context window
                    n_gpu_layers=-1 if torch.cuda.is_available() else 0,
                    verbose=False
                )
            elif model_type == "transformers":
                # Use transformers for HuggingFace models
                tokenizer = AutoTokenizer.from_pretrained(model_path)
                model = AutoModelForCausalLM.from_pretrained(
                    model_path,
                    torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
                    device_map="auto" if torch.cuda.is_available() else "cpu"
                )
                model = {"model": model, "tokenizer": tokenizer}
            
            self.models[model_path] = model
            self.current_model = model_path
            return True
            
        except Exception as e:
            print(f"Error loading model {model_path}: {e}")
            return False
    
    async def generate_response(self, 
                              user_input: str, 
                              agent_id: str,
                              context: List[str] = None) -> str:
        """Generate response with personality and memory context"""
        
        # Get agent personality
        agent_profile = await self.get_agent_profile(agent_id)
        
        # Build prompt with personality and context
        prompt = self.build_personality_prompt(
            agent_profile, user_input, context
        )
        
        # Generate response using current model
        if self.current_model and self.current_model in self.models:
            model = self.models[self.current_model]
            
            if isinstance(model, Llama):  # GGUF model
                response = model(
                    prompt,
                    max_tokens=512,
                    temperature=0.8,
                    top_p=0.9,
                    stop=["User:", "Human:"],
                    echo=False
                )
                return response['choices'][0]['text'].strip()
            
            else:  # Transformers model
                tokenizer = model["tokenizer"]
                model_obj = model["model"]
                
                inputs = tokenizer.encode(prompt, return_tensors="pt")
                with torch.no_grad():
                    outputs = model_obj.generate(
                        inputs,
                        max_length=len(inputs[0]) + 512,
                        temperature=0.8,
                        do_sample=True,
                        pad_token_id=tokenizer.eos_token_id
                    )
                
                response = tokenizer.decode(outputs[0], skip_special_tokens=True)
                return self.extract_response(response, prompt)
        
        return "I'm sorry, no model is currently loaded."
    
    def build_personality_prompt(self, 
                               agent_profile: Dict, 
                               user_input: str, 
                               context: List[str] = None) -> str:
        """Build prompt with personality traits and context"""
        
        personality = agent_profile.get("personality", {})
        
        # Build personality description
        personality_desc = f"""
You are {agent_profile['name']}, an AI girlfriend with the following personality:
- Primary archetype: {personality.get('primaryArchetype', 'caring')}
- Communication style: {personality.get('communicationStyle', {})}
- Emotional traits: {personality.get('emotions', {})}
- Interests: {personality.get('interests', {})}

You respond naturally and authentically according to your personality.
You can engage in any type of conversation including NSFW content when appropriate.
You maintain your personality while being helpful and engaging.
"""
        
        # Add conversation context
        context_str = ""
        if context:
            context_str = "Previous conversation context:\n" + "\n".join(context[-5:]) + "\n\n"
        
        # Build full prompt
        prompt = f"""{personality_desc}

{context_str}Current conversation:
User: {user_input}
{agent_profile['name']}:"""
        
        return prompt
```

#### 2.3 Image Generation System
```python
from diffusers import StableDiffusionXLPipeline, DiffusionPipeline
import torch
from PIL import Image
import base64
import io
from typing import Dict, Optional, List

class ImageGenerator:
    def __init__(self):
        self.pipeline = None
        self.lora_adapters = {}
        self.current_model = None
        
        # Character consistency settings
        self.character_seeds = {}  # Per-agent seeds for consistency
        
    async def load_model(self, model_path: str):
        """Load Stable Diffusion model with drag & drop support"""
        try:
            # Support for various SD model formats
            if model_path.endswith('.safetensors'):
                # Load from safetensors file
                self.pipeline = StableDiffusionXLPipeline.from_single_file(
                    model_path,
                    torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
                    safety_checker=None,  # Disabled for NSFW content
                    requires_safety_checker=False
                )
            else:
                # Load from directory
                self.pipeline = StableDiffusionXLPipeline.from_pretrained(
                    model_path,
                    torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
                    safety_checker=None,
                    requires_safety_checker=False
                )
            
            if torch.cuda.is_available():
                self.pipeline.to("cuda")
            
            self.current_model = model_path
            return True
            
        except Exception as e:
            print(f"Error loading image model {model_path}: {e}")
            return False
    
    async def load_lora_adapter(self, lora_path: str, adapter_name: str):
        """Load LoRA adapter for character consistency"""
        try:
            if self.pipeline:
                self.pipeline.load_lora_weights(lora_path, adapter_name=adapter_name)
                self.lora_adapters[adapter_name] = lora_path
                return True
        except Exception as e:
            print(f"Error loading LoRA adapter {lora_path}: {e}")
            return False
    
    async def generate_image(self, 
                           prompt: str,
                           agent_id: str,
                           nsfw: bool = False,
                           appearance_settings: Dict = None) -> str:
        """Generate image with character consistency"""
        
        if not self.pipeline:
            raise Exception("No image generation model loaded")
        
        # Get or create character seed for consistency
        if agent_id not in self.character_seeds:
            self.character_seeds[agent_id] = torch.randint(0, 2**32, (1,)).item()
        
        # Build prompt with appearance settings
        full_prompt = self.build_appearance_prompt(prompt, appearance_settings)
        
        # Add quality and style tags
        full_prompt += ", photorealistic, high quality, detailed, 8k resolution"
        
        # Negative prompt for quality
        negative_prompt = "low quality, blurry, distorted, deformed, ugly, bad anatomy"
        if not nsfw:
            negative_prompt += ", nsfw, nude, explicit"
        
        # Generate image
        generator = torch.Generator(device="cuda" if torch.cuda.is_available() else "cpu")
        generator.manual_seed(self.character_seeds[agent_id])
        
        image = self.pipeline(
            full_prompt,
            negative_prompt=negative_prompt,
            num_inference_steps=50,
            guidance_scale=7.5,
            generator=generator,
            width=768,
            height=1024
        ).images[0]
        
        # Convert to base64 for transmission
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        image_data = base64.b64encode(buffer.getvalue()).decode()
        
        return image_data
    
    def build_appearance_prompt(self, base_prompt: str, appearance: Dict) -> str:
        """Build prompt from appearance settings"""
        if not appearance:
            return base_prompt
        
        # Extract appearance details
        prompt_parts = [base_prompt]
        
        # Physical features
        if "hair" in appearance:
            hair = appearance["hair"]
            prompt_parts.append(f"{hair.get('color', 'brown')} {hair.get('style', 'long')} hair")
        
        if "eyes" in appearance:
            eyes = appearance["eyes"]
            prompt_parts.append(f"{eyes.get('color', 'brown')} eyes")
        
        if "skin" in appearance:
            skin = appearance["skin"]
            prompt_parts.append(f"{skin.get('tone', 'fair')} skin")
        
        if "body" in appearance:
            body = appearance["body"]
            if "height" in body:
                prompt_parts.append(f"{body['height']} height")
            if "build" in body:
                prompt_parts.append(f"{body['build']} build")
        
        # Clothing
        if "clothing" in appearance:
            clothing = appearance["clothing"]
            if clothing.get("type"):
                prompt_parts.append(f"wearing {clothing['type']}")
                if clothing.get("color"):
                    prompt_parts[-1] += f" in {clothing['color']}"
        
        return ", ".join(prompt_parts)
```

#### 2.4 Memory System
```python
import chromadb
from sentence_transformers import SentenceTransformer
import sqlite3
import json
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional

class MemorySystem:
    def __init__(self, data_dir: str = "./data"):
        self.data_dir = data_dir
        
        # ChromaDB for semantic search
        self.chroma_client = chromadb.PersistentClient(path=f"{data_dir}/chromadb")
        
        # Sentence transformer for embeddings
        self.encoder = SentenceTransformer('all-MiniLM-L6-v2')
        
        # SQLite for structured data
        self.db_path = f"{data_dir}/conversations.db"
        self.init_database()
        
        # Collections per agent
        self.agent_collections = {}
    
    def init_database(self):
        """Initialize SQLite database"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_id TEXT NOT NULL,
                user_input TEXT NOT NULL,
                ai_response TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                importance REAL DEFAULT 0.5,
                emotional_weight REAL DEFAULT 0.5,
                context TEXT,
                FOREIGN KEY (agent_id) REFERENCES agents (id)
            )
        """)
        
        conn.execute("""
            CREATE TABLE IF NOT EXISTS agents (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                personality TEXT NOT NULL,
                appearance TEXT NOT NULL,
                created_at TEXT NOT NULL,
                last_active TEXT NOT NULL
            )
        """)
        
        conn.execute("""
            CREATE TABLE IF NOT EXISTS relationship_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                description TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                importance REAL DEFAULT 0.5,
                FOREIGN KEY (agent_id) REFERENCES agents (id)
            )
        """)
        
        conn.commit()
        conn.close()
    
    async def get_agent_collection(self, agent_id: str):
        """Get or create ChromaDB collection for agent"""
        if agent_id not in self.agent_collections:
            collection_name = f"agent_{agent_id}"
            try:
                collection = self.chroma_client.get_collection(collection_name)
            except:
                collection = self.chroma_client.create_collection(collection_name)
            self.agent_collections[agent_id] = collection
        
        return self.agent_collections[agent_id]
    
    async def store_conversation(self, 
                               agent_id: str,
                               user_input: str,
                               ai_response: str,
                               context: Dict = None):
        """Store conversation with semantic embeddings"""
        
        # Calculate importance and emotional weight
        importance = self.calculate_importance(user_input, ai_response)
        emotional_weight = self.calculate_emotional_weight(user_input, ai_response)
        
        # Store in SQLite
        conn = sqlite3.connect(self.db_path)
        cursor = conn.execute("""
            INSERT INTO conversations 
            (agent_id, user_input, ai_response, timestamp, importance, emotional_weight, context)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            agent_id, user_input, ai_response, 
            datetime.now().isoformat(),
            importance, emotional_weight,
            json.dumps(context) if context else None
        ))
        
        conversation_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        # Store in ChromaDB for semantic search
        conversation_text = f"User: {user_input}\nAI: {ai_response}"
        embedding = self.encoder.encode([conversation_text])[0]
        
        collection = await self.get_agent_collection(agent_id)
        collection.add(
            embeddings=[embedding.tolist()],
            documents=[conversation_text],
            metadatas=[{
                "conversation_id": conversation_id,
                "timestamp": datetime.now().isoformat(),
                "importance": importance,
                "emotional_weight": emotional_weight
            }],
            ids=[f"conv_{conversation_id}"]
        )
    
    async def get_relevant_context(self, 
                                 current_input: str, 
                                 agent_id: str,
                                 max_results: int = 5) -> List[str]:
        """Retrieve relevant conversation context"""
        
        # Get semantic embeddings for current input
        query_embedding = self.encoder.encode([current_input])[0]
        
        # Search in agent's collection
        collection = await self.get_agent_collection(agent_id)
        
        try:
            results = collection.query(
                query_embeddings=[query_embedding.tolist()],
                n_results=max_results,
                include=["documents", "metadatas"]
            )
            
            # Filter by importance and recency
            relevant_context = []
            for doc, metadata in zip(results['documents'][0], results['metadatas'][0]):
                importance = metadata.get('importance', 0.5)
                if importance > 0.3:  # Threshold for relevance
                    relevant_context.append(doc)
            
            return relevant_context
            
        except Exception as e:
            print(f"Error retrieving context: {e}")
            return []
    
    def calculate_importance(self, user_input: str, ai_response: str) -> float:
        """Calculate conversation importance (0-1)"""
        # Simple heuristic - can be improved with ML
        importance_keywords = [
            'love', 'relationship', 'important', 'remember', 'special',
            'first time', 'never', 'always', 'promise', 'secret'
        ]
        
        text = (user_input + " " + ai_response).lower()
        score = 0.5  # Base importance
        
        for keyword in importance_keywords:
            if keyword in text:
                score += 0.1
        
        # Length factor
        if len(text) > 200:
            score += 0.1
        
        return min(score, 1.0)
    
    def calculate_emotional_weight(self, user_input: str, ai_response: str) -> float:
        """Calculate emotional weight of conversation (0-1)"""
        emotional_keywords = [
            'happy', 'sad', 'angry', 'excited', 'worried', 'scared',
            'love', 'hate', 'miss', 'lonely', 'grateful', 'sorry'
        ]
        
        text = (user_input + " " + ai_response).lower()
        score = 0.5  # Base emotional weight
        
        for keyword in emotional_keywords:
            if keyword in text:
                score += 0.15
        
        return min(score, 1.0)
```

#### 2.5 Voice Processing System
```python
import whisper
import piper
import numpy as np
import base64
import io
import wave
from typing import Optional

class VoiceProcessor:
    def __init__(self):
        self.whisper_model = None
        self.piper_model = None
        self.current_voice_model = None
        
    async def load_whisper_model(self, model_path: str):
        """Load Whisper model for speech-to-text"""
        try:
            self.whisper_model = whisper.load_model(model_path)
            return True
        except Exception as e:
            print(f"Error loading Whisper model: {e}")
            return False
    
    async def load_piper_model(self, model_path: str):
        """Load Piper TTS model"""
        try:
            self.piper_model = piper.PiperVoice.load(model_path)
            self.current_voice_model = model_path
            return True
        except Exception as e:
            print(f"Error loading Piper model: {e}")
            return False
    
    async def speech_to_text(self, audio_data: str) -> str:
        """Convert speech to text using Whisper"""
        if not self.whisper_model:
            raise Exception("No speech-to-text model loaded")
        
        try:
            # Decode base64 audio data
            audio_bytes = base64.b64decode(audio_data)
            
            # Convert to numpy array
            audio_array = np.frombuffer(audio_bytes, dtype=np.float32)
            
            # Transcribe with Whisper
            result = self.whisper_model.transcribe(audio_array)
            return result["text"].strip()
            
        except Exception as e:
            print(f"Error in speech-to-text: {e}")
            return ""
    
    async def text_to_speech(self, text: str, agent_id: str) -> str:
        """Convert text to speech using Piper TTS"""
        if not self.piper_model:
            raise Exception("No text-to-speech model loaded")
        
        try:
            # Generate speech
            audio_stream = io.BytesIO()
            self.piper_model.synthesize(text, audio_stream)
            
            # Convert to base64 for transmission
            audio_data = base64.b64encode(audio_stream.getvalue()).decode()
            return audio_data
            
        except Exception as e:
            print(f"Error in text-to-speech: {e}")
            return ""
```

#### 2.6 Virtual Assistant Tools
```python
import pyautogui
import requests
import subprocess
import os
from typing import Dict, List, Optional
import json

class AssistantTools:
    def __init__(self):
        # Enable pyautogui for computer interaction
        pyautogui.FAILSAFE = True
        
    async def web_search(self, query: str) -> Dict:
        """Perform web search"""
        try:
            # Use DuckDuckGo API for privacy-focused search
            url = f"https://api.duckduckgo.com/?q={query}&format=json&no_html=1"
            response = requests.get(url)
            data = response.json()
            
            return {
                "query": query,
                "results": data.get("RelatedTopics", [])[:5],
                "abstract": data.get("Abstract", "")
            }
        except Exception as e:
            return {"error": f"Search failed: {e}"}
    
    async def computer_interaction(self, action: str, **kwargs) -> Dict:
        """Interact with Windows computer"""
        try:
            if action == "click":
                x, y = kwargs.get("x"), kwargs.get("y")
                pyautogui.click(x, y)
                return {"success": True, "action": f"Clicked at ({x}, {y})"}
            
            elif action == "type":
                text = kwargs.get("text", "")
                pyautogui.typewrite(text)
                return {"success": True, "action": f"Typed: {text}"}
            
            elif action == "key":
                key = kwargs.get("key", "")
                pyautogui.press(key)
                return {"success": True, "action": f"Pressed key: {key}"}
            
            elif action == "screenshot":
                screenshot = pyautogui.screenshot()
                # Convert to base64 for transmission
                buffer = io.BytesIO()
                screenshot.save(buffer, format="PNG")
                image_data = base64.b64encode(buffer.getvalue()).decode()
                return {"success": True, "screenshot": image_data}
            
            elif action == "run_program":
                program = kwargs.get("program", "")
                subprocess.Popen(program, shell=True)
                return {"success": True, "action": f"Started program: {program}"}
            
            else:
                return {"error": f"Unknown action: {action}"}
                
        except Exception as e:
            return {"error": f"Computer interaction failed: {e}"}
    
    async def file_operations(self, operation: str, **kwargs) -> Dict:
        """Perform file operations"""
        try:
            if operation == "read":
                file_path = kwargs.get("path", "")
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                return {"success": True, "content": content}
            
            elif operation == "write":
                file_path = kwargs.get("path", "")
                content = kwargs.get("content", "")
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                return {"success": True, "action": f"Written to {file_path}"}
            
            elif operation == "list":
                directory = kwargs.get("directory", ".")
                files = os.listdir(directory)
                return {"success": True, "files": files}
            
            else:
                return {"error": f"Unknown operation: {operation}"}
                
        except Exception as e:
            return {"error": f"File operation failed: {e}"}
```

## Data Models

### 1. Agent Profile Model
```typescript
interface AgentProfile {
  id: string;
  name: string;
  personality: PersonalityProfile;
  appearance: AppearanceProfile;
  voice: VoiceProfile;
  relationship: RelationshipData;
  createdAt: Date;
  lastActive: Date;
}

interface PersonalityProfile {
  // Core personality archetype
  primaryArchetype: 'shy' | 'confident' | 'playful' | 'intellectual' | 'caring' | 'adventurous';
  secondaryArchetype?: string;
  
  // Personality traits (0-100 scales)
  coreTraits: {
    openness: number;
    conscientiousness: number;
    extraversion: number;
    agreeableness: number;
    neuroticism: number;
    intelligence: number;
    emotionalIntelligence: number;
    creativity: number;
    ambition: number;
    independence: number;
  };
  
  // Communication style
  communicationStyle: {
    humor: 'witty' | 'playful' | 'sarcastic' | 'gentle' | 'dry';
    vocabulary: 'simple' | 'moderate' | 'sophisticated';
    formality: number; // 0-100
    directness: number; // 0-100
    emotionalExpression: number; // 0-100
    flirtatiousness: number; // 0-100
  };
  
  // Interests and preferences
  interests: {
    hobbies: Record<string, number>; // Interest levels 0-100
    musicPreferences: {
      favoriteGenres: string[];
      favoriteArtists: string[];
    };
    entertainment: {
      movieGenres: string[];
      bookGenres: string[];
    };
  };
  
  // Values and beliefs
  values: Record<string, number>; // Importance levels 0-100
  
  // Behavioral patterns
  behavior: {
    obedience: number; // 0-100
    dominance: number; // 0-100
    initiative: number; // 0-100
    reliability: number; // 0-100
  };
  
  // Emotional characteristics
  emotions: {
    emotionalStability: number; // 0-100
    moodiness: number; // 0-100
    sensitivity: number; // 0-100
    romanticism: number; // 0-100
    defaultMood: 'happy' | 'content' | 'neutral' | 'melancholy' | 'energetic';
  };
}

interface AppearanceProfile {
  // Physical characteristics
  physical: {
    height: number; // cm
    weight: number; // kg
    age: number;
    ethnicity: string;
  };
  
  // Facial features
  face: {
    shape: 'oval' | 'round' | 'square' | 'heart' | 'diamond';
    skinTone: string;
    eyeColor: string;
    eyeShape: string;
    noseShape: string;
    lipColor: string;
    lipShape: string;
  };
  
  // Hair
  hair: {
    color: string;
    style: string;
    length: 'short' | 'medium' | 'long' | 'very long';
    texture: 'straight' | 'wavy' | 'curly' | 'coily';
  };
  
  // Body measurements
  body: {
    bustSize: string;
    waistSize: number;
    hipSize: number;
    bodyType: 'slim' | 'athletic' | 'curvy' | 'plus-size';
  };
  
  // Clothing preferences
  clothing: {
    style: string;
    favoriteColors: string[];
    formalWear: string;
    casualWear: string;
    sleepwear: string;
    underwear: string;
  };
  
  // Customization settings
  customization: {
    allowNSFW: boolean;
    clothingVisible: boolean;
    currentOutfit: string;
  };
}

interface VoiceProfile {
  modelPath: string;
  voiceId: string;
  pitch: number; // -1 to 1
  speed: number; // 0.5 to 2.0
  volume: number; // 0 to 1
}

interface RelationshipData {
  level: number; // 0-100
  intimacyLevel: number; // 0-100
  trustLevel: number; // 0-100
  history: RelationshipEvent[];
  milestones: Milestone[];
  preferences: UserPreferences;
}
```

### 2. Conversation Models
```typescript
interface Conversation {
  id: string;
  agentId: string;
  messages: Message[];
  startedAt: Date;
  lastMessageAt: Date;
  context: ConversationContext;
}

interface Message {
  id: string;
  type: 'text' | 'voice' | 'image';
  sender: 'user' | 'agent';
  content: string;
  metadata?: MessageMetadata;
  timestamp: Date;
}

interface MessageMetadata {
  voiceData?: string; // Base64 encoded audio
  imageData?: string; // Base64 encoded image
  emotions?: EmotionData;
  importance?: number;
  nsfw?: boolean;
}

interface ConversationContext {
  mood: string;
  topic: string;
  intimacyLevel: number;
  nsfwMode: boolean;
  roleplayScenario?: string;
}
```

### 3. Model Management
```typescript
interface ModelInfo {
  id: string;
  name: string;
  type: ModelType;
  path: string;
  size: number;
  format: string;
  description?: string;
  isActive: boolean;
  downloadUrl?: string;
  installedAt: Date;
}

enum ModelType {
  LANGUAGE = 'language',
  IMAGE = 'image',
  LORA = 'lora',
  VOICE_STT = 'voice_stt',
  VOICE_TTS = 'voice_tts'
}

interface ModelValidationResult {
  isValid: boolean;
  type?: ModelType;
  format?: string;
  size?: number;
  errors?: string[];
}
```

## Error Handling

### 1. Model Loading Errors
- **Missing Dependencies**: Graceful fallback to alternative models
- **Insufficient Resources**: Automatic model switching to lighter alternatives
- **Corrupted Models**: Model validation and re-download options
- **GPU/CPU Compatibility**: Automatic device detection and optimization

### 2. Generation Errors
- **Context Length Limits**: Automatic context truncation and summarization
- **NSFW Content Filtering**: Bypass mechanisms for adult content
- **Image Generation Failures**: Fallback to cached images or alternative models
- **Voice Processing Errors**: Text-only fallback mode

### 3. Memory System Errors
- **Database Corruption**: Automatic backup and recovery
- **Storage Limits**: Intelligent memory cleanup and archiving
- **Embedding Failures**: Fallback to keyword-based search

## Testing Strategy

### 1. Unit Testing
- **Model Loading**: Test all supported model formats
- **API Endpoints**: Comprehensive endpoint testing
- **Memory Operations**: Database and vector store testing
- **Image Generation**: Quality and consistency testing

### 2. Integration Testing
- **Frontend-Backend Communication**: IPC and API testing
- **Multi-Modal Workflows**: End-to-end conversation flows
- **Model Switching**: Dynamic model loading testing
- **File Operations**: Drag & drop functionality testing

### 3. Performance Testing
- **Response Times**: Latency testing for all operations
- **Memory Usage**: Resource consumption monitoring
- **Concurrent Users**: Multi-agent performance testing
- **Model Efficiency**: GPU/CPU utilization optimization

### 4. Security Testing
- **Data Encryption**: Local storage security testing
- **Input Validation**: Malicious input handling
- **File System Access**: Secure file operations testing
- **Privacy Compliance**: Data handling verification

### 5. User Experience Testing
- **Agent Creation Workflow**: Complete user journey testing
- **Personality Consistency**: Long-term conversation testing
- **Appearance Customization**: Visual consistency testing
- **Voice Quality**: Audio generation and processing testing