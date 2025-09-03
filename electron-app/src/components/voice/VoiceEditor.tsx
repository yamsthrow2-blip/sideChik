import React, { useState, useCallback } from 'react'
import { VoiceProfile } from '../../types/agent'
import { SliderInput } from '../common/SliderInput'
import { SelectInput } from '../common/SelectInput'
import './VoiceEditor.css'

interface VoiceEditorProps {
  voice: VoiceProfile
  onChange: (voice: VoiceProfile) => void
  agentName: string
}

export const VoiceEditor: React.FC<VoiceEditorProps> = ({
  voice,
  onChange,
  agentName
}) => {
  const [isPlaying, setIsPlaying] = useState(false)

  const updateVoice = useCallback((updates: Partial<VoiceProfile>) => {
    onChange({
      ...voice,
      ...updates
    })
  }, [voice, onChange])

  const playVoicePreview = async () => {
    setIsPlaying(true)
    
    // Simulate voice preview (in real implementation, this would use TTS)
    setTimeout(() => {
      setIsPlaying(false)
    }, 3000)
  }

  return (
    <div className="voice-editor">
      <div className="voice-header">
        <h3>Voice Configuration</h3>
        <p>Configure {agentName}'s voice characteristics and speech patterns</p>
      </div>

      <div className="voice-content">
        <div className="voice-settings">
          <div className="form-group">
            <label>Voice Model</label>
            <SelectInput
              value={voice.voiceId}
              onChange={(value) => updateVoice({ voiceId: value })}
              options={getVoiceModelOptions()}
              description="Choose the base voice model"
            />
          </div>

          <div className="voice-controls">
            <div className="form-group">
              <SliderInput
                label="Pitch"
                value={voice.pitch}
                onChange={(value) => updateVoice({ pitch: value })}
                min={-1}
                max={1}
                step={0.1}
                description="Higher values make the voice more feminine"
              />
            </div>

            <div className="form-group">
              <SliderInput
                label="Speed"
                value={voice.speed}
                onChange={(value) => updateVoice({ speed: value })}
                min={0.5}
                max={2.0}
                step={0.1}
                description="How fast she speaks"
              />
            </div>

            <div className="form-group">
              <SliderInput
                label="Volume"
                value={voice.volume}
                onChange={(value) => updateVoice({ volume: value })}
                min={0}
                max={1}
                step={0.1}
                description="Voice volume level"
              />
            </div>

            <div className="form-group">
              <SliderInput
                label="Emotional Range"
                value={voice.emotionalRange}
                onChange={(value) => updateVoice({ emotionalRange: value })}
                min={0}
                max={100}
                description="How expressive her voice is"
              />
            </div>
          </div>

          <div className="form-group">
            <label>Accent</label>
            <SelectInput
              value={voice.accent}
              onChange={(value) => updateVoice({ accent: value })}
              options={getAccentOptions()}
              description="Regional accent or speaking style"
            />
          </div>
        </div>

        <div className="voice-preview">
          <div className="preview-card">
            <h4>Voice Preview</h4>
            <div className="preview-info">
              <div className="voice-stats">
                <div className="stat">
                  <span className="label">Pitch:</span>
                  <span className="value">{voice.pitch > 0 ? 'Higher' : voice.pitch < 0 ? 'Lower' : 'Normal'}</span>
                </div>
                <div className="stat">
                  <span className="label">Speed:</span>
                  <span className="value">{voice.speed}x</span>
                </div>
                <div className="stat">
                  <span className="label">Accent:</span>
                  <span className="value">{voice.accent}</span>
                </div>
              </div>
            </div>

            <div className="preview-text">
              <p>"Hi there! I'm {agentName}. I'm so excited to chat with you and get to know you better!"</p>
            </div>

            <button
              className={`btn btn-primary preview-button ${isPlaying ? 'playing' : ''}`}
              onClick={playVoicePreview}
              disabled={isPlaying}
            >
              {isPlaying ? (
                <>
                  <span className="playing-icon">🔊</span>
                  Playing...
                </>
              ) : (
                <>
                  <span className="play-icon">▶️</span>
                  Preview Voice
                </>
              )}
            </button>

            <div className="preview-note">
              <small>
                Note: Voice preview requires TTS models to be installed. 
                The actual voice will be available after model setup.
              </small>
            </div>
          </div>

          <div className="voice-tips">
            <h4>Voice Tips</h4>
            <ul>
              <li>Higher pitch values create a more feminine voice</li>
              <li>Slower speed can make speech more intimate</li>
              <li>Higher emotional range adds expressiveness</li>
              <li>Different accents can match personality types</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  )
}

function getVoiceModelOptions() {
  return [
    { value: 'default-female', label: 'Default Female' },
    { value: 'soft-female', label: 'Soft Female' },
    { value: 'energetic-female', label: 'Energetic Female' },
    { value: 'mature-female', label: 'Mature Female' },
    { value: 'young-female', label: 'Young Female' },
    { value: 'custom', label: 'Custom Model' }
  ]
}

function getAccentOptions() {
  return [
    { value: 'neutral', label: 'Neutral' },
    { value: 'american', label: 'American' },
    { value: 'british', label: 'British' },
    { value: 'australian', label: 'Australian' },
    { value: 'canadian', label: 'Canadian' },
    { value: 'southern', label: 'Southern US' },
    { value: 'valley-girl', label: 'Valley Girl' },
    { value: 'new-york', label: 'New York' },
    { value: 'french', label: 'French' },
    { value: 'italian', label: 'Italian' },
    { value: 'spanish', label: 'Spanish' },
    { value: 'japanese', label: 'Japanese' }
  ]
}