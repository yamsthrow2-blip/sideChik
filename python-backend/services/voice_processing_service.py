"""
Advanced voice processing service with Whisper and Piper TTS
"""

import os
import json
import asyncio
import time
import base64
import io
import wave
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Any, Union, Tuple
from datetime import datetime
import logging
import tempfile

# Voice processing libraries
try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False
    print("Warning: whisper not available. Install with: pip install openai-whisper")

try:
    import piper
    from piper import PiperVoice
    PIPER_AVAILABLE = True
except ImportError:
    PIPER_AVAILABLE = False
    print("Warning: piper-tts not available. Install with: pip install piper-tts")

try:
    import webrtcvad
    WEBRTC_VAD_AVAILABLE = True
except ImportError:
    WEBRTC_VAD_AVAILABLE = False
    print("Warning: webrtcvad not available. Install with: pip install webrtcvad")

try:
    import librosa
    import soundfile as sf
    AUDIO_PROCESSING_AVAILABLE = True
except ImportError:
    AUDIO_PROCESSING_AVAILABLE = False
    print("Warning: audio processing libraries not available. Install with: pip install librosa soundfile")

from models.database import get_db_manager, agent_dao

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VoiceProcessingService:
    def __init__(self):
        self.whisper_models: Dict[str, Any] = {}
        self.piper_voices: Dict[str, Any] = {}
        self.current_whisper_model = None
        self.current_piper_voice = None
        
        # Voice activity detection
        self.vad = None
        if WEBRTC_VAD_AVAILABLE:
            self.vad = webrtcvad.Vad(3)  # Aggressive VAD
        
        # Audio processing settings
        self.audio_settings = {
            'sample_rate': 16000,
            'channels': 1,
            'chunk_size': 1024,
            'format': 'wav'
        }
        
        # Voice model configurations
        self.whisper_model_configs = {
            'tiny': {'size': '39MB', 'speed': 'fastest', 'accuracy': 'lowest'},
            'base': {'size': '74MB', 'speed': 'fast', 'accuracy': 'good'},
            'small': {'size': '244MB', 'speed': 'medium', 'accuracy': 'better'},
            'medium': {'size': '769MB', 'speed': 'slow', 'accuracy': 'high'},
            'large': {'size': '1550MB', 'speed': 'slowest', 'accuracy': 'highest'},
            'large-v2': {'size': '1550MB', 'speed': 'slowest', 'accuracy': 'best'}
        }
        
        # Piper voice configurations (female voices for AI girlfriend)
        self.piper_voice_configs = {
            'en_US-amy-medium': {
                'name': 'Amy (US English)',
                'gender': 'female',
                'quality': 'medium',
                'style': 'neutral',
                'url': 'https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/amy/medium/en_US-amy-medium.onnx'
            },
            'en_US-lessac-medium': {
                'name': 'Lessac (US English)',
                'gender': 'female',
                'quality': 'medium',
                'style': 'clear',
                'url': 'https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/lessac/medium/en_US-lessac-medium.onnx'
            },
            'en_US-libritts-high': {
                'name': 'LibriTTS (US English)',
                'gender': 'female',
                'quality': 'high',
                'style': 'expressive',
                'url': 'https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/libritts/high/en_US-libritts-high.onnx'
            },
            'en_GB-alba-medium': {
                'name': 'Alba (British English)',
                'gender': 'female',
                'quality': 'medium',
                'style': 'british',
                'url': 'https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_GB/alba/medium/en_GB-alba-medium.onnx'
            }
        }
        
        # Performance tracking
        self.performance_stats = {
            'stt_requests': 0,
            'tts_requests': 0,
            'total_stt_time': 0,
            'total_tts_time': 0,
            'average_stt_time': 0,
            'average_tts_time': 0
        }
        
        # Initialize default models
        asyncio.create_task(self._initialize_default_models())
    
    async def _initialize_default_models(self):
        """Initialize default Whisper and Piper models"""
        try:
            # Load default Whisper model (base for good balance of speed/accuracy)
            if WHISPER_AVAILABLE:
                await self.load_whisper_model('base')
            
            # Load default Piper voice (Amy for neutral female voice)
            if PIPER_AVAILABLE:
                await self.load_piper_voice('en_US-amy-medium')
            
            logger.info("Default voice processing models initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize default voice models: {e}")
    
    async def load_whisper_model(self, model_name: str, device: Optional[str] = None) -> bool:
        """Load Whisper model for speech-to-text"""
        try:
            if not WHISPER_AVAILABLE:
                raise ImportError("Whisper not available")
            
            logger.info(f"Loading Whisper model: {model_name}")
            
            # Check if model is already loaded
            if model_name in self.whisper_models:
                self.current_whisper_model = model_name
                return True
            
            # Load model
            start_time = time.time()
            
            # Auto-detect device if not specified
            if device is None:
                device = "cuda" if hasattr(whisper, 'torch') and whisper.torch.cuda.is_available() else "cpu"
            
            model = whisper.load_model(model_name, device=device)
            
            load_time = time.time() - start_time
            
            # Store model
            self.whisper_models[model_name] = {
                'model': model,
                'device': device,
                'loaded_at': datetime.now(),
                'load_time': load_time,
                'config': self.whisper_model_configs.get(model_name, {})
            }
            
            self.current_whisper_model = model_name
            
            logger.info(f"Whisper model '{model_name}' loaded successfully in {load_time:.2f}s")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load Whisper model '{model_name}': {e}")
            return False
    
    async def load_piper_voice(self, voice_name: str) -> bool:
        """Load Piper TTS voice"""
        try:
            if not PIPER_AVAILABLE:
                raise ImportError("Piper TTS not available")
            
            logger.info(f"Loading Piper voice: {voice_name}")
            
            # Check if voice is already loaded
            if voice_name in self.piper_voices:
                self.current_piper_voice = voice_name
                return True
            
            # Get voice model path
            voice_dir = Path("models/voice/piper")
            voice_dir.mkdir(parents=True, exist_ok=True)
            
            voice_file = voice_dir / f"{voice_name}.onnx"
            config_file = voice_dir / f"{voice_name}.onnx.json"
            
            # Download voice if not available locally
            if not voice_file.exists():
                await self._download_piper_voice(voice_name, voice_file, config_file)
            
            # Load voice
            start_time = time.time()
            
            voice = PiperVoice.load(str(voice_file))
            
            load_time = time.time() - start_time
            
            # Store voice
            self.piper_voices[voice_name] = {
                'voice': voice,
                'voice_file': str(voice_file),
                'config_file': str(config_file),
                'loaded_at': datetime.now(),
                'load_time': load_time,
                'config': self.piper_voice_configs.get(voice_name, {})
            }
            
            self.current_piper_voice = voice_name
            
            logger.info(f"Piper voice '{voice_name}' loaded successfully in {load_time:.2f}s")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load Piper voice '{voice_name}': {e}")
            return False
    
    async def _download_piper_voice(self, voice_name: str, voice_file: Path, config_file: Path):
        """Download Piper voice model from Hugging Face"""
        try:
            import requests
            
            voice_config = self.piper_voice_configs.get(voice_name)
            if not voice_config or 'url' not in voice_config:
                raise ValueError(f"No download URL for voice: {voice_name}")
            
            # Download voice model
            logger.info(f"Downloading Piper voice: {voice_name}")
            
            response = requests.get(voice_config['url'], stream=True)
            response.raise_for_status()
            
            with open(voice_file, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
            
            # Download config file
            config_url = voice_config['url'] + '.json'
            response = requests.get(config_url)
            response.raise_for_status()
            
            with open(config_file, 'wb') as f:
                f.write(response.content)
            
            logger.info(f"Downloaded Piper voice: {voice_name}")
            
        except Exception as e:
            logger.error(f"Failed to download Piper voice: {e}")
            raise
    
    async def speech_to_text(self, 
                           audio_data: Union[str, bytes], 
                           agent_id: Optional[str] = None,
                           language: Optional[str] = None,
                           format: str = "wav") -> Dict[str, Any]:
        """Convert speech to text using Whisper"""
        
        start_time = time.time()
        
        try:
            if not self.current_whisper_model or self.current_whisper_model not in self.whisper_models:
                raise ValueError("No Whisper model loaded")
            
            model_data = self.whisper_models[self.current_whisper_model]
            model = model_data['model']
            
            # Process audio data
            audio_array = await self._process_audio_input(audio_data, format)
            
            # Perform voice activity detection
            if self.vad and not self._detect_speech(audio_array):
                return {
                    'text': '',
                    'confidence': 0.0,
                    'language': 'unknown',
                    'processing_time': time.time() - start_time,
                    'no_speech_detected': True
                }
            
            # Transcribe audio
            transcription_options = {
                'language': language,
                'task': 'transcribe',
                'fp16': model_data['device'] == 'cuda'
            }
            
            result = model.transcribe(audio_array, **transcription_options)
            
            processing_time = time.time() - start_time
            
            # Update performance stats
            self.performance_stats['stt_requests'] += 1
            self.performance_stats['total_stt_time'] += processing_time
            self.performance_stats['average_stt_time'] = (
                self.performance_stats['total_stt_time'] / self.performance_stats['stt_requests']
            )
            
            # Extract confidence score (average of segment confidences)
            confidence = 0.0
            if 'segments' in result and result['segments']:
                confidences = [seg.get('avg_logprob', 0.0) for seg in result['segments']]
                # Convert log probabilities to confidence (approximate)
                confidence = min(1.0, max(0.0, (np.mean(confidences) + 1.0)))
            
            response = {
                'text': result['text'].strip(),
                'confidence': confidence,
                'language': result.get('language', 'unknown'),
                'processing_time': processing_time,
                'model_used': self.current_whisper_model,
                'segments': result.get('segments', []),
                'no_speech_detected': False
            }
            
            # Store transcription if agent_id provided
            if agent_id:
                await self._store_voice_interaction(agent_id, 'stt', audio_data, response)
            
            return response
            
        except Exception as e:
            logger.error(f"Speech-to-text failed: {e}")
            return {
                'text': '',
                'confidence': 0.0,
                'language': 'unknown',
                'processing_time': time.time() - start_time,
                'error': str(e),
                'no_speech_detected': False
            }
    
    async def text_to_speech(self, 
                           text: str, 
                           agent_id: Optional[str] = None,
                           voice_settings: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Convert text to speech using Piper TTS"""
        
        start_time = time.time()
        
        try:
            if not self.current_piper_voice or self.current_piper_voice not in self.piper_voices:
                raise ValueError("No Piper voice loaded")
            
            voice_data = self.piper_voices[self.current_piper_voice]
            voice = voice_data['voice']
            
            # Get agent-specific voice settings
            if agent_id:
                agent_voice_settings = await self._get_agent_voice_settings(agent_id)
                if agent_voice_settings:
                    voice_settings = {**(voice_settings or {}), **agent_voice_settings}
            
            # Apply voice settings
            synthesis_options = self._build_synthesis_options(voice_settings)
            
            # Generate speech
            audio_stream = io.BytesIO()
            
            # Synthesize with Piper
            voice.synthesize(text, audio_stream, **synthesis_options)
            
            # Get audio data
            audio_data = audio_stream.getvalue()
            
            # Convert to base64 for transmission
            audio_base64 = base64.b64encode(audio_data).decode()
            
            processing_time = time.time() - start_time
            
            # Calculate duration (approximate)
            duration = len(audio_data) / (self.audio_settings['sample_rate'] * 2)  # 16-bit audio
            
            # Update performance stats
            self.performance_stats['tts_requests'] += 1
            self.performance_stats['total_tts_time'] += processing_time
            self.performance_stats['average_tts_time'] = (
                self.performance_stats['total_tts_time'] / self.performance_stats['tts_requests']
            )
            
            response = {
                'audio_data': audio_base64,
                'duration': duration,
                'format': 'wav',
                'sample_rate': self.audio_settings['sample_rate'],
                'processing_time': processing_time,
                'voice_used': self.current_piper_voice,
                'text_length': len(text),
                'word_count': len(text.split()),
                'settings_applied': synthesis_options
            }
            
            # Store TTS interaction if agent_id provided
            if agent_id:
                await self._store_voice_interaction(agent_id, 'tts', text, response)
            
            return response
            
        except Exception as e:
            logger.error(f"Text-to-speech failed: {e}")
            return {
                'audio_data': '',
                'duration': 0.0,
                'format': 'wav',
                'sample_rate': self.audio_settings['sample_rate'],
                'processing_time': time.time() - start_time,
                'error': str(e)
            }
    
    async def _process_audio_input(self, audio_data: Union[str, bytes], format: str) -> np.ndarray:
        """Process audio input into numpy array for Whisper"""
        
        try:
            # Handle base64 encoded audio
            if isinstance(audio_data, str):
                audio_bytes = base64.b64decode(audio_data)
            else:
                audio_bytes = audio_data
            
            # Create temporary file for audio processing
            with tempfile.NamedTemporaryFile(suffix=f'.{format}', delete=False) as temp_file:
                temp_file.write(audio_bytes)
                temp_path = temp_file.name
            
            try:
                if AUDIO_PROCESSING_AVAILABLE:
                    # Use librosa for robust audio loading
                    audio_array, sr = librosa.load(
                        temp_path, 
                        sr=self.audio_settings['sample_rate'],
                        mono=True
                    )
                else:
                    # Fallback: assume WAV format and parse manually
                    audio_array = self._parse_wav_audio(audio_bytes)
                
                return audio_array
                
            finally:
                # Clean up temporary file
                os.unlink(temp_path)
                
        except Exception as e:
            logger.error(f"Audio processing failed: {e}")
            # Return empty array on error
            return np.array([])
    
    def _parse_wav_audio(self, audio_bytes: bytes) -> np.ndarray:
        """Basic WAV audio parsing (fallback when librosa not available)"""
        
        try:
            # Create temporary file for wave module
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
                temp_file.write(audio_bytes)
                temp_path = temp_file.name
            
            try:
                with wave.open(temp_path, 'rb') as wav_file:
                    frames = wav_file.readframes(wav_file.getnframes())
                    audio_array = np.frombuffer(frames, dtype=np.int16)
                    
                    # Convert to float32 and normalize
                    audio_array = audio_array.astype(np.float32) / 32768.0
                    
                    return audio_array
                    
            finally:
                os.unlink(temp_path)
                
        except Exception as e:
            logger.error(f"WAV parsing failed: {e}")
            return np.array([])
    
    def _detect_speech(self, audio_array: np.ndarray) -> bool:
        """Detect if audio contains speech using VAD"""
        
        if not self.vad or len(audio_array) == 0:
            return True  # Assume speech if VAD not available
        
        try:
            # Convert to 16-bit PCM for VAD
            audio_int16 = (audio_array * 32768).astype(np.int16)
            audio_bytes = audio_int16.tobytes()
            
            # VAD requires specific frame sizes (10ms, 20ms, or 30ms)
            frame_duration = 30  # ms
            frame_size = int(self.audio_settings['sample_rate'] * frame_duration / 1000)
            
            # Check multiple frames
            speech_frames = 0
            total_frames = 0
            
            for i in range(0, len(audio_bytes), frame_size * 2):  # 2 bytes per sample
                frame = audio_bytes[i:i + frame_size * 2]
                
                if len(frame) == frame_size * 2:
                    total_frames += 1
                    if self.vad.is_speech(frame, self.audio_settings['sample_rate']):
                        speech_frames += 1
            
            # Consider speech if more than 30% of frames contain speech
            if total_frames > 0:
                speech_ratio = speech_frames / total_frames
                return speech_ratio > 0.3
            
            return True
            
        except Exception as e:
            logger.error(f"VAD failed: {e}")
            return True  # Assume speech on error
    
    async def _get_agent_voice_settings(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """Get agent-specific voice settings"""
        
        try:
            agent = agent_dao.get_agent(agent_id)
            if agent and 'voice' in agent:
                return agent['voice']
            return None
            
        except Exception as e:
            logger.error(f"Failed to get agent voice settings: {e}")
            return None
    
    def _build_synthesis_options(self, voice_settings: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Build synthesis options from voice settings"""
        
        options = {}
        
        if voice_settings:
            # Map voice settings to Piper options
            if 'speed' in voice_settings:
                # Piper uses length_scale (inverse of speed)
                speed = voice_settings['speed']
                options['length_scale'] = 2.0 - speed  # Convert speed to length_scale
            
            if 'pitch' in voice_settings:
                # Piper doesn't directly support pitch, but we can note it for future processing
                options['pitch_shift'] = voice_settings['pitch']
            
            if 'volume' in voice_settings:
                options['volume_scale'] = voice_settings['volume']
        
        return options
    
    async def _store_voice_interaction(self, 
                                     agent_id: str, 
                                     interaction_type: str, 
                                     input_data: Any, 
                                     result: Dict[str, Any]):
        """Store voice interaction for analytics and improvement"""
        
        try:
            db = get_db_manager()
            conn = db.get_connection()
            
            # Store voice interaction metadata
            interaction_data = {
                'agent_id': agent_id,
                'type': interaction_type,
                'timestamp': datetime.now().isoformat(),
                'processing_time': result.get('processing_time', 0),
                'success': 'error' not in result,
                'model_used': result.get('voice_used' if interaction_type == 'tts' else 'model_used'),
                'metadata': {
                    'input_length': len(str(input_data)),
                    'output_length': result.get('duration', 0) if interaction_type == 'tts' else len(result.get('text', '')),
                    'confidence': result.get('confidence', 1.0),
                    'language': result.get('language', 'en')
                }
            }
            
            # Note: In a full implementation, you might want to create a separate table for voice interactions
            # For now, we'll just log the interaction
            logger.info(f"Voice interaction stored: {interaction_type} for agent {agent_id}")
            
            conn.close()
            
        except Exception as e:
            logger.error(f"Failed to store voice interaction: {e}")
    
    async def process_real_time_audio(self, 
                                    audio_stream: bytes, 
                                    agent_id: str,
                                    chunk_size: int = 1024) -> Dict[str, Any]:
        """Process real-time audio stream for live conversation"""
        
        try:
            # This would implement real-time audio processing
            # For now, process as regular audio
            
            result = await self.speech_to_text(audio_stream, agent_id)
            
            if result['text'] and not result['no_speech_detected']:
                # Generate AI response
                from services.model_engine import get_model_engine
                model_engine = get_model_engine()
                
                ai_response = await model_engine.generate_response(
                    agent_id=agent_id,
                    user_input=result['text']
                )
                
                # Generate voice response
                tts_result = await self.text_to_speech(
                    ai_response.get('response', 'I heard you, but I\'m not sure how to respond.'),
                    agent_id=agent_id
                )
                
                return {
                    'transcription': result,
                    'ai_response': ai_response,
                    'voice_response': tts_result,
                    'success': True
                }
            else:
                return {
                    'transcription': result,
                    'ai_response': None,
                    'voice_response': None,
                    'success': False,
                    'reason': 'No speech detected'
                }
                
        except Exception as e:
            logger.error(f"Real-time audio processing failed: {e}")
            return {
                'transcription': None,
                'ai_response': None,
                'voice_response': None,
                'success': False,
                'error': str(e)
            }
    
    def get_available_models(self) -> Dict[str, Any]:
        """Get available voice models"""
        
        return {
            'whisper_models': {
                'available': list(self.whisper_model_configs.keys()),
                'loaded': list(self.whisper_models.keys()),
                'current': self.current_whisper_model,
                'configs': self.whisper_model_configs
            },
            'piper_voices': {
                'available': list(self.piper_voice_configs.keys()),
                'loaded': list(self.piper_voices.keys()),
                'current': self.current_piper_voice,
                'configs': self.piper_voice_configs
            }
        }
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get voice processing performance statistics"""
        
        return {
            **self.performance_stats,
            'models_loaded': {
                'whisper': len(self.whisper_models),
                'piper': len(self.piper_voices)
            },
            'current_models': {
                'whisper': self.current_whisper_model,
                'piper': self.current_piper_voice
            },
            'capabilities': {
                'whisper_available': WHISPER_AVAILABLE,
                'piper_available': PIPER_AVAILABLE,
                'vad_available': WEBRTC_VAD_AVAILABLE,
                'audio_processing_available': AUDIO_PROCESSING_AVAILABLE
            }
        }
    
    async def update_agent_voice_settings(self, agent_id: str, voice_settings: Dict[str, Any]) -> bool:
        """Update voice settings for a specific agent"""
        
        try:
            # Update agent voice settings in database
            success = agent_dao.update_agent(agent_id, {
                'voice': voice_settings,
                'last_active': datetime.now().isoformat()
            })
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to update agent voice settings: {e}")
            return False

# Global voice processing service instance
voice_processing_service = VoiceProcessingService()

def get_voice_processing_service() -> VoiceProcessingService:
    """Get the global voice processing service instance"""
    return voice_processing_service