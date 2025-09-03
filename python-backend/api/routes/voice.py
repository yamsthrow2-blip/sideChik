"""
Voice processing API endpoints
"""

from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import base64
from datetime import datetime

router = APIRouter()

# Request/Response Models
class VoiceProcessRequest(BaseModel):
    agent_id: str
    audio_data: str  # Base64 encoded audio
    format: str = "wav"  # wav, mp3, ogg
    sample_rate: int = 16000

class VoiceProcessResponse(BaseModel):
    text: str
    confidence: float
    processing_time: float
    metadata: Optional[Dict[str, Any]] = None

class TextToSpeechRequest(BaseModel):
    agent_id: str
    text: str
    voice_settings: Optional[Dict[str, Any]] = None

class TextToSpeechResponse(BaseModel):
    audio_data: str  # Base64 encoded audio
    duration: float
    format: str
    sample_rate: int
    metadata: Optional[Dict[str, Any]] = None

class VoiceSettingsRequest(BaseModel):
    agent_id: str
    voice_settings: Dict[str, Any]

@router.post("/speech-to-text", response_model=VoiceProcessResponse)
async def speech_to_text(request: VoiceProcessRequest):
    """Convert speech to text using Whisper"""
    try:
        # Verify agent exists
        from models.database import agent_dao
        agent = agent_dao.get_agent(request.agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Decode audio data
        try:
            audio_bytes = base64.b64decode(request.audio_data)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid audio data: {str(e)}")
        
        # Process with Whisper (placeholder implementation)
        result = await process_speech_to_text(
            audio_bytes=audio_bytes,
            format=request.format,
            sample_rate=request.sample_rate
        )
        
        return VoiceProcessResponse(
            text=result['text'],
            confidence=result['confidence'],
            processing_time=result['processing_time'],
            metadata=result.get('metadata')
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process speech: {str(e)}")

@router.post("/text-to-speech", response_model=TextToSpeechResponse)
async def text_to_speech(request: TextToSpeechRequest):
    """Convert text to speech using Piper TTS"""
    try:
        # Verify agent exists
        from models.database import agent_dao
        agent = agent_dao.get_agent(request.agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Get agent voice settings
        voice_profile = agent.get('voice', {})
        
        # Merge with request settings
        if request.voice_settings:
            voice_profile.update(request.voice_settings)
        
        # Generate speech (placeholder implementation)
        result = await process_text_to_speech(
            text=request.text,
            voice_settings=voice_profile
        )
        
        return TextToSpeechResponse(
            audio_data=result['audio_data'],
            duration=result['duration'],
            format=result['format'],
            sample_rate=result['sample_rate'],
            metadata=result.get('metadata')
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate speech: {str(e)}")

@router.post("/upload-audio", response_model=VoiceProcessResponse)
async def upload_and_process_audio(
    agent_id: str,
    file: UploadFile = File(...)
):
    """Upload audio file and convert to text"""
    try:
        # Verify agent exists
        from models.database import agent_dao
        agent = agent_dao.get_agent(agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Validate file type
        if not file.content_type or not file.content_type.startswith('audio/'):
            raise HTTPException(status_code=400, detail="File must be an audio file")
        
        # Read file
        audio_bytes = await file.read()
        
        # Process with Whisper (placeholder implementation)
        result = await process_speech_to_text(
            audio_bytes=audio_bytes,
            format=file.content_type.split('/')[-1],
            sample_rate=16000  # Default sample rate
        )
        
        return VoiceProcessResponse(
            text=result['text'],
            confidence=result['confidence'],
            processing_time=result['processing_time'],
            metadata=result.get('metadata')
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process uploaded audio: {str(e)}")

@router.put("/{agent_id}/voice-settings")
async def update_voice_settings(agent_id: str, request: VoiceSettingsRequest):
    """Update agent voice settings"""
    try:
        # Verify agent exists
        from models.database import agent_dao
        agent = agent_dao.get_agent(agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Update voice settings
        success = agent_dao.update_agent(agent_id, {
            'voice': request.voice_settings,
            'last_active': datetime.now().isoformat()
        })
        
        if not success:
            raise HTTPException(status_code=500, detail="Failed to update voice settings")
        
        return {"message": "Voice settings updated successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update voice settings: {str(e)}")

@router.get("/{agent_id}/voice-settings")
async def get_voice_settings(agent_id: str):
    """Get agent voice settings"""
    try:
        # Verify agent exists
        from models.database import agent_dao
        agent = agent_dao.get_agent(agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        return {"voice_settings": agent.get('voice', {})}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get voice settings: {str(e)}")

@router.get("/models/available")
async def get_available_voice_models():
    """Get available voice models"""
    try:
        # Get available STT models
        stt_models = [
            {
                "id": "whisper-base",
                "name": "Whisper Base",
                "type": "stt",
                "language": "multilingual",
                "size": "244MB",
                "quality": "good"
            },
            {
                "id": "whisper-large-v2",
                "name": "Whisper Large V2",
                "type": "stt",
                "language": "multilingual",
                "size": "3.09GB",
                "quality": "excellent"
            }
        ]
        
        # Get available TTS models
        tts_models = [
            {
                "id": "piper-female-1",
                "name": "Female Voice 1",
                "type": "tts",
                "language": "en-US",
                "voice_id": "female-1",
                "quality": "high"
            },
            {
                "id": "piper-female-2",
                "name": "Female Voice 2",
                "type": "tts",
                "language": "en-US",
                "voice_id": "female-2",
                "quality": "high"
            }
        ]
        
        return {
            "stt_models": stt_models,
            "tts_models": tts_models
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get voice models: {str(e)}")

@router.post("/test-voice")
async def test_voice_generation(agent_id: str, test_text: str = "Hello, this is a voice test."):
    """Test voice generation with sample text"""
    try:
        # Verify agent exists
        from models.database import agent_dao
        agent = agent_dao.get_agent(agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Generate test audio
        voice_profile = agent.get('voice', {})
        result = await process_text_to_speech(
            text=test_text,
            voice_settings=voice_profile
        )
        
        return {
            "message": "Voice test completed",
            "audio_data": result['audio_data'],
            "duration": result['duration'],
            "text": test_text
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to test voice: {str(e)}")

# Helper functions
async def process_speech_to_text(
    audio_bytes: bytes,
    format: str = "wav",
    sample_rate: int = 16000
) -> Dict[str, Any]:
    """Process speech to text using advanced Whisper service"""
    
    try:
        from services.voice_processing_service import get_voice_processing_service
        
        voice_service = get_voice_processing_service()
        
        # Convert bytes to base64 for service
        audio_base64 = base64.b64encode(audio_bytes).decode()
        
        result = await voice_service.speech_to_text(
            audio_data=audio_base64,
            format=format
        )
        
        return result
        
    except Exception as e:
        # Fallback response
        return {
            'text': '',
            'confidence': 0.0,
            'processing_time': 0.0,
            'error': str(e),
            'metadata': {
                'model': 'error-fallback',
                'format': format,
                'sample_rate': sample_rate,
                'audio_length': len(audio_bytes)
            }
        }

async def process_text_to_speech(
    text: str,
    voice_settings: Dict[str, Any]
) -> Dict[str, Any]:
    """Process text to speech using advanced Piper TTS service"""
    
    try:
        from services.voice_processing_service import get_voice_processing_service
        
        voice_service = get_voice_processing_service()
        
        result = await voice_service.text_to_speech(
            text=text,
            voice_settings=voice_settings
        )
        
        return result
        
    except Exception as e:
        # Fallback response
        word_count = len(text.split())
        duration = (word_count / 150) * 60  # seconds
        
        # Placeholder audio data (silence)
        placeholder_audio = base64.b64encode(b'\x00' * 1000).decode()
        
        return {
            'audio_data': placeholder_audio,
            'duration': duration,
            'format': 'wav',
            'sample_rate': 22050,
            'error': str(e),
            'metadata': {
                'model': 'error-fallback',
                'voice_id': voice_settings.get('voice_id', 'female-1'),
                'pitch': voice_settings.get('pitch', 0.0),
                'speed': voice_settings.get('speed', 1.0),
                'text_length': len(text),
                'word_count': word_count
            }
        }

# Import asyncio for async operations
import asyncio

@router.get("/models/whisper")
async def get_whisper_models():
    """Get available Whisper models"""
    try:
        from services.voice_processing_service import get_voice_processing_service
        
        voice_service = get_voice_processing_service()
        models = voice_service.get_available_models()
        
        return models['whisper_models']
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get Whisper models: {str(e)}")

@router.get("/models/piper")
async def get_piper_voices():
    """Get available Piper TTS voices"""
    try:
        from services.voice_processing_service import get_voice_processing_service
        
        voice_service = get_voice_processing_service()
        models = voice_service.get_available_models()
        
        return models['piper_voices']
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get Piper voices: {str(e)}")

@router.post("/models/whisper/load")
async def load_whisper_model(model_name: str, device: Optional[str] = None):
    """Load a specific Whisper model"""
    try:
        from services.voice_processing_service import get_voice_processing_service
        
        voice_service = get_voice_processing_service()
        success = await voice_service.load_whisper_model(model_name, device)
        
        if success:
            return {"message": f"Whisper model '{model_name}' loaded successfully"}
        else:
            raise HTTPException(status_code=500, detail="Failed to load Whisper model")
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load Whisper model: {str(e)}")

@router.post("/models/piper/load")
async def load_piper_voice(voice_name: str):
    """Load a specific Piper TTS voice"""
    try:
        from services.voice_processing_service import get_voice_processing_service
        
        voice_service = get_voice_processing_service()
        success = await voice_service.load_piper_voice(voice_name)
        
        if success:
            return {"message": f"Piper voice '{voice_name}' loaded successfully"}
        else:
            raise HTTPException(status_code=500, detail="Failed to load Piper voice")
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load Piper voice: {str(e)}")

@router.post("/{agent_id}/real-time")
async def process_real_time_audio(agent_id: str, file: UploadFile = File(...)):
    """Process real-time audio for live conversation"""
    try:
        # Verify agent exists
        from models.database import agent_dao
        agent = agent_dao.get_agent(agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Read audio data
        audio_data = await file.read()
        
        # Process with voice service
        from services.voice_processing_service import get_voice_processing_service
        
        voice_service = get_voice_processing_service()
        result = await voice_service.process_real_time_audio(audio_data, agent_id)
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process real-time audio: {str(e)}")

@router.get("/performance")
async def get_voice_performance_stats():
    """Get voice processing performance statistics"""
    try:
        from services.voice_processing_service import get_voice_processing_service
        
        voice_service = get_voice_processing_service()
        stats = voice_service.get_performance_stats()
        
        return stats
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get performance stats: {str(e)}")

@router.post("/{agent_id}/voice-clone")
async def create_voice_clone(agent_id: str, sample_files: List[UploadFile] = File(...)):
    """Create a voice clone from sample audio files (future feature)"""
    try:
        # This would implement voice cloning functionality
        # For now, return a placeholder response
        
        return {
            "message": "Voice cloning feature not yet implemented",
            "agent_id": agent_id,
            "sample_count": len(sample_files),
            "status": "pending_implementation"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create voice clone: {str(e)}")

@router.get("/health")
async def voice_health_check():
    """Check voice processing system health"""
    try:
        from services.voice_processing_service import get_voice_processing_service
        
        voice_service = get_voice_processing_service()
        stats = voice_service.get_performance_stats()
        
        # Determine health status
        capabilities = stats['capabilities']
        health_status = "healthy"
        
        if not capabilities['whisper_available']:
            health_status = "degraded"
        if not capabilities['piper_available']:
            health_status = "degraded"
        
        if not capabilities['whisper_available'] and not capabilities['piper_available']:
            health_status = "critical"
        
        return {
            "status": health_status,
            "capabilities": capabilities,
            "loaded_models": stats['models_loaded'],
            "current_models": stats['current_models'],
            "performance": {
                "stt_requests": stats['stt_requests'],
                "tts_requests": stats['tts_requests'],
                "average_stt_time": stats['average_stt_time'],
                "average_tts_time": stats['average_tts_time']
            }
        }
        
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }