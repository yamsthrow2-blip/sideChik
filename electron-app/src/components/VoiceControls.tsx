import React, { useState, useRef, useEffect } from 'react'
import './VoiceControls.css'

interface VoiceControlsProps {
  onVoiceInput?: (audioData: string) => void
  onVoiceOutput?: (audioData: string) => void
  agentId: string
  isEnabled?: boolean
}

interface VoiceModel {
  id: string
  name: string
  type: 'stt' | 'tts'
  language: string
  quality: 'low' | 'medium' | 'high'
}

const VoiceControls: React.FC<VoiceControlsProps> = ({
  onVoiceInput,
  onVoiceOutput,
  agentId,
  isEnabled = true
}) => {
  const [isRecording, setIsRecording] = useState(false)
  const [isPlaying, setIsPlaying] = useState(false)
  const [volume, setVolume] = useState(0.8)
  const [microphoneLevel, setMicrophoneLevel] = useState(0)
  const [availableModels, setAvailableModels] = useState<VoiceModel[]>([])
  const [selectedSTTModel, setSelectedSTTModel] = useState<string>('')
  const [selectedTTSModel, setSelectedTTSModel] = useState<string>('')
  const [isProcessing, setIsProcessing] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [webRTCSupported, setWebRTCSupported] = useState(false)

  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const audioContextRef = useRef<AudioContext | null>(null)
  const analyserRef = useRef<AnalyserNode | null>(null)
  const streamRef = useRef<MediaStream | null>(null)
  const audioElementRef = useRef<HTMLAudioElement | null>(null)
  const websocketRef = useRef<WebSocket | null>(null)

  useEffect(() => {
    // Check WebRTC support
    setWebRTCSupported(
      !!(navigator.mediaDevices && 
      navigator.mediaDevices.getUserMedia &&
      window.MediaRecorder)
    )

    // Load available voice models
    loadVoiceModels()

    // Initialize WebSocket connection for real-time voice streaming
    initializeWebSocket()

    return () => {
      cleanup()
    }
  }, [agentId])

  const loadVoiceModels = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/voice/models/available')
      const data = await response.json()
      
      // Combine STT and TTS models
      const allModels: VoiceModel[] = [
        ...data.stt_models.map((m: any) => ({
          id: m.id,
          name: m.name,
          type: 'stt' as const,
          language: m.language,
          quality: m.quality
        })),
        ...data.tts_models.map((m: any) => ({
          id: m.id,
          name: m.name,
          type: 'tts' as const,
          language: m.language,
          quality: m.quality
        }))
      ]
      
      setAvailableModels(allModels)
      
      // Set default models
      const sttModel = allModels.find((m: VoiceModel) => m.type === 'stt')
      const ttsModel = allModels.find((m: VoiceModel) => m.type === 'tts')
      
      if (sttModel) setSelectedSTTModel(sttModel.id)
      if (ttsModel) setSelectedTTSModel(ttsModel.id)
    } catch (error) {
      console.error('Failed to load voice models:', error)
      setError('Failed to load voice models')
    }
  }

  const initializeWebSocket = () => {
    if (!webRTCSupported) return

    try {
      websocketRef.current = new WebSocket(`ws://localhost:8000/ws/voice/${agentId}`)
      
      websocketRef.current.onopen = () => {
        console.log('Voice WebSocket connected')
        setError(null)
      }

      websocketRef.current.onmessage = (event) => {
        const data = JSON.parse(event.data)
        
        if (data.type === 'voice_response') {
          playAudioResponse(data.audio)
        } else if (data.type === 'error') {
          setError(data.message)
          setIsProcessing(false)
        }
      }

      websocketRef.current.onerror = (error) => {
        console.error('Voice WebSocket error:', error)
        setError('Voice connection failed')
      }

      websocketRef.current.onclose = () => {
        console.log('Voice WebSocket disconnected')
        // Attempt to reconnect after 3 seconds
        setTimeout(initializeWebSocket, 3000)
      }
    } catch (error) {
      console.error('Failed to initialize WebSocket:', error)
      setError('Failed to initialize voice connection')
    }
  }

  const startRecording = async () => {
    if (!webRTCSupported || !isEnabled) {
      setError('Voice input not supported or disabled')
      return
    }

    try {
      setError(null)
      const stream = await navigator.mediaDevices.getUserMedia({ 
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
          sampleRate: 16000
        } 
      })
      
      streamRef.current = stream

      // Set up audio analysis for microphone level
      audioContextRef.current = new AudioContext()
      analyserRef.current = audioContextRef.current.createAnalyser()
      const source = audioContextRef.current.createMediaStreamSource(stream)
      source.connect(analyserRef.current)
      
      analyserRef.current.fftSize = 256
      const bufferLength = analyserRef.current.frequencyBinCount
      const dataArray = new Uint8Array(bufferLength)

      // Start microphone level monitoring
      const updateMicLevel = () => {
        if (analyserRef.current && isRecording) {
          analyserRef.current.getByteFrequencyData(dataArray)
          const average = dataArray.reduce((a, b) => a + b) / bufferLength
          setMicrophoneLevel(average / 255)
          requestAnimationFrame(updateMicLevel)
        }
      }
      updateMicLevel()

      // Set up MediaRecorder
      mediaRecorderRef.current = new MediaRecorder(stream, {
        mimeType: 'audio/webm;codecs=opus'
      })

      const audioChunks: Blob[] = []
      
      mediaRecorderRef.current.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunks.push(event.data)
        }
      }

      mediaRecorderRef.current.onstop = async () => {
        const audioBlob = new Blob(audioChunks, { type: 'audio/webm;codecs=opus' })
        await processVoiceInput(audioBlob)
      }

      mediaRecorderRef.current.start()
      setIsRecording(true)
    } catch (error) {
      console.error('Failed to start recording:', error)
      setError('Failed to access microphone')
    }
  }

  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop()
      setIsRecording(false)
      setMicrophoneLevel(0)
      
      // Clean up stream
      if (streamRef.current) {
        streamRef.current.getTracks().forEach(track => track.stop())
        streamRef.current = null
      }
      
      // Clean up audio context
      if (audioContextRef.current) {
        audioContextRef.current.close()
        audioContextRef.current = null
      }
    }
  }

  const processVoiceInput = async (audioBlob: Blob) => {
    if (!websocketRef.current || websocketRef.current.readyState !== WebSocket.OPEN) {
      setError('Voice connection not available')
      return
    }

    try {
      setIsProcessing(true)
      
      // Convert blob to base64
      const arrayBuffer = await audioBlob.arrayBuffer()
      const base64Audio = btoa(String.fromCharCode(...new Uint8Array(arrayBuffer)))
      
      // Send to backend for processing
      websocketRef.current.send(JSON.stringify({
        type: 'voice_input',
        audio_data: base64Audio,
        model_id: selectedSTTModel,
        agent_id: agentId
      }))

      onVoiceInput?.(base64Audio)
    } catch (error) {
      console.error('Failed to process voice input:', error)
      setError('Failed to process voice input')
      setIsProcessing(false)
    }
  }

  const playAudioResponse = async (audioData: string) => {
    try {
      setIsPlaying(true)
      
      // Convert base64 to blob
      const binaryString = atob(audioData)
      const bytes = new Uint8Array(binaryString.length)
      for (let i = 0; i < binaryString.length; i++) {
        bytes[i] = binaryString.charCodeAt(i)
      }
      const audioBlob = new Blob([bytes], { type: 'audio/wav' })
      
      // Create audio element and play
      const audioUrl = URL.createObjectURL(audioBlob)
      const audio = new Audio(audioUrl)
      audio.volume = volume
      audioElementRef.current = audio
      
      audio.onended = () => {
        setIsPlaying(false)
        URL.revokeObjectURL(audioUrl)
        setIsProcessing(false)
      }
      
      audio.onerror = () => {
        setIsPlaying(false)
        setError('Failed to play audio response')
        setIsProcessing(false)
      }
      
      await audio.play()
      onVoiceOutput?.(audioData)
    } catch (error) {
      console.error('Failed to play audio response:', error)
      setError('Failed to play audio response')
      setIsPlaying(false)
      setIsProcessing(false)
    }
  }

  const stopPlayback = () => {
    if (audioElementRef.current) {
      audioElementRef.current.pause()
      audioElementRef.current.currentTime = 0
      setIsPlaying(false)
    }
  }

  const cleanup = () => {
    stopRecording()
    stopPlayback()
    
    if (websocketRef.current) {
      websocketRef.current.close()
    }
  }

  const handleModelChange = async (modelId: string, type: 'stt' | 'tts') => {
    try {
      let response
      if (type === 'stt') {
        response = await fetch('http://localhost:8000/api/voice/models/whisper/load', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ model_name: modelId })
        })
      } else {
        response = await fetch('http://localhost:8000/api/voice/models/piper/load', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ voice_name: modelId })
        })
      }

      if (response.ok) {
        if (type === 'stt') {
          setSelectedSTTModel(modelId)
        } else {
          setSelectedTTSModel(modelId)
        }
      } else {
        throw new Error('Failed to switch voice model')
      }
    } catch (error) {
      console.error('Failed to switch voice model:', error)
      setError('Failed to switch voice model')
    }
  }

  if (!webRTCSupported) {
    return (
      <div className="voice-controls disabled">
        <div className="voice-error">
          Voice features are not supported in this browser
        </div>
      </div>
    )
  }

  return (
    <div className={`voice-controls ${!isEnabled ? 'disabled' : ''}`}>
      <div className="voice-header">
        <h3>Voice Communication</h3>
        {error && (
          <div className="voice-error">
            {error}
            <button onClick={() => setError(null)} className="error-close">×</button>
          </div>
        )}
      </div>

      <div className="voice-main-controls">
        <div className="recording-section">
          <button
            className={`record-btn ${isRecording ? 'recording' : ''}`}
            onClick={isRecording ? stopRecording : startRecording}
            disabled={!isEnabled || isProcessing}
          >
            {isRecording ? (
              <>
                <span className="record-icon recording">⏹</span>
                Stop Recording
              </>
            ) : (
              <>
                <span className="record-icon">🎤</span>
                Start Recording
              </>
            )}
          </button>
          
          {isRecording && (
            <div className="microphone-level">
              <div className="level-bar">
                <div 
                  className="level-fill"
                  style={{ width: `${microphoneLevel * 100}%` }}
                />
              </div>
              <span className="level-text">
                {Math.round(microphoneLevel * 100)}%
              </span>
            </div>
          )}
        </div>

        <div className="playback-section">
          <button
            className={`playback-btn ${isPlaying ? 'playing' : ''}`}
            onClick={stopPlayback}
            disabled={!isPlaying}
          >
            {isPlaying ? (
              <>
                <span className="playback-icon">⏹</span>
                Stop Playback
              </>
            ) : (
              <>
                <span className="playback-icon">🔊</span>
                Ready
              </>
            )}
          </button>

          <div className="volume-control">
            <span className="volume-icon">🔊</span>
            <input
              type="range"
              min="0"
              max="1"
              step="0.1"
              value={volume}
              onChange={(e) => setVolume(parseFloat(e.target.value))}
              className="volume-slider"
            />
            <span className="volume-text">{Math.round(volume * 100)}%</span>
          </div>
        </div>
      </div>

      {isProcessing && (
        <div className="processing-indicator">
          <div className="spinner"></div>
          <span>Processing voice...</span>
        </div>
      )}

      <div className="voice-models">
        <div className="model-selection">
          <label>Speech-to-Text Model:</label>
          <select
            value={selectedSTTModel}
            onChange={(e) => handleModelChange(e.target.value, 'stt')}
            disabled={!isEnabled}
          >
            {availableModels
              .filter(model => model.type === 'stt')
              .map(model => (
                <option key={model.id} value={model.id}>
                  {model.name} ({model.language}, {model.quality})
                </option>
              ))}
          </select>
        </div>

        <div className="model-selection">
          <label>Text-to-Speech Model:</label>
          <select
            value={selectedTTSModel}
            onChange={(e) => handleModelChange(e.target.value, 'tts')}
            disabled={!isEnabled}
          >
            {availableModels
              .filter(model => model.type === 'tts')
              .map(model => (
                <option key={model.id} value={model.id}>
                  {model.name} ({model.language}, {model.quality})
                </option>
              ))}
          </select>
        </div>
      </div>

      <div className="voice-status">
        <div className={`status-indicator ${websocketRef.current?.readyState === WebSocket.OPEN ? 'connected' : 'disconnected'}`}>
          {websocketRef.current?.readyState === WebSocket.OPEN ? 'Connected' : 'Disconnected'}
        </div>
        <div className="fallback-notice">
          Voice unavailable? Chat will automatically fall back to text mode.
        </div>
      </div>
    </div>
  )
}

export default VoiceControls