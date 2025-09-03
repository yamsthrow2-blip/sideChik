import React, { useState, useEffect, useRef, useCallback } from 'react'
import { AgentProfile } from '../types/agent'
import electronService from '../services/electronService'
import './AvatarDisplay.css'

interface AvatarDisplayProps {
  agent: AgentProfile
  onImageGenerated?: (imageData: string) => void
  compact?: boolean
}

export const AvatarDisplay: React.FC<AvatarDisplayProps> = ({
  agent,
  onImageGenerated,
  compact = false
}) => {
  const [currentImage, setCurrentImage] = useState<string | null>(null)
  const [isGenerating, setIsGenerating] = useState(false)
  const [isVisible, setIsVisible] = useState(true)
  const [imageHistory, setImageHistory] = useState<string[]>([])
  const [currentImageIndex, setCurrentImageIndex] = useState(0)
  const [showControls, setShowControls] = useState(false)
  const [generationError, setGenerationError] = useState<string | null>(null)
  
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const imageRef = useRef<HTMLImageElement>(null)

  // Load initial avatar image
  useEffect(() => {
    if (agent) {
      loadInitialAvatar()
    }
  }, [agent])

  const loadInitialAvatar = async () => {
    try {
      // Try to load existing avatar from storage
      const response = await electronService.get(`/api/agents/${agent.id}/avatar`)
      if (response.success && response.data?.image_data) {
        setCurrentImage(response.data.image_data)
        setImageHistory([response.data.image_data])
      } else {
        // Generate initial avatar if none exists
        await generateAvatar('portrait')
      }
    } catch (error) {
      console.error('Failed to load initial avatar:', error)
      // Generate fallback avatar
      await generateAvatar('portrait')
    }
  }

  const generateAvatar = async (type: 'portrait' | 'selfie' | 'full-body' | 'custom', customPrompt?: string) => {
    if (isGenerating) return

    setIsGenerating(true)
    setGenerationError(null)

    try {
      const prompt = buildPromptFromAppearance(type, customPrompt)
      
      const response = await electronService.post('/api/generate-image', {
        agent_id: agent.id,
        prompt: prompt,
        nsfw: false,
        appearance_settings: agent.appearance,
        type: type,
        consistency_seed: true // Use consistent seed for character
      })

      if (response.success && response.data?.image_data) {
        const newImageData = response.data.image_data
        setCurrentImage(newImageData)
        setImageHistory(prev => {
          const newHistory = [...prev, newImageData]
          // Keep only last 10 images to save memory
          return newHistory.slice(-10)
        })
        setCurrentImageIndex(imageHistory.length)
        
        // Save as current avatar
        await electronService.post(`/api/agents/${agent.id}/avatar`, {
          image_data: newImageData
        })

        if (onImageGenerated) {
          onImageGenerated(newImageData)
        }
      } else {
        throw new Error(response.data?.message || 'Failed to generate image')
      }
    } catch (error) {
      console.error('Error generating avatar:', error)
      setGenerationError(error instanceof Error ? error.message : 'Failed to generate avatar')
    } finally {
      setIsGenerating(false)
    }
  }

  const buildPromptFromAppearance = (type: string, customPrompt?: string): string => {
    if (customPrompt) {
      return customPrompt
    }

    const appearance = agent.appearance
    const personality = agent.personality

    let basePrompt = ''
    
    // Base description
    switch (type) {
      case 'portrait':
        basePrompt = 'portrait photo of a beautiful woman, '
        break
      case 'selfie':
        basePrompt = 'selfie photo of a beautiful woman, '
        break
      case 'full-body':
        basePrompt = 'full body photo of a beautiful woman, '
        break
      default:
        basePrompt = 'photo of a beautiful woman, '
    }

    // Physical characteristics
    if (appearance.physical) {
      basePrompt += `${appearance.physical.age} years old, ${appearance.physical.ethnicity}, `
    }

    // Facial features
    if (appearance.face) {
      basePrompt += `${appearance.face.shape} face, `
      if (appearance.face.eyeColor) {
        basePrompt += `beautiful eyes, `
      }
      if (appearance.face.lipShape) {
        basePrompt += `${appearance.face.lipShape} lips, `
      }
    }

    // Hair
    if (appearance.hair) {
      basePrompt += `${appearance.hair.length} ${appearance.hair.texture} ${appearance.hair.style} hair, `
    }

    // Body type
    if (appearance.body) {
      basePrompt += `${appearance.body.bodyType} figure, `
    }

    // Clothing
    if (appearance.clothing?.currentOutfit) {
      const outfit = appearance.clothing.currentOutfit
      basePrompt += `wearing ${outfit.top}`
      if (outfit.bottom) {
        basePrompt += ` and ${outfit.bottom}`
      }
      basePrompt += ', '
    }

    // Personality-based mood/expression
    if (personality?.emotionalCharacteristics?.defaultMood) {
      const mood = personality.emotionalCharacteristics.defaultMood
      switch (mood) {
        case 'happy':
          basePrompt += 'smiling, cheerful expression, '
          break
        case 'content':
          basePrompt += 'gentle smile, peaceful expression, '
          break
        case 'playful':
          basePrompt += 'playful expression, mischievous smile, '
          break
        case 'serious':
          basePrompt += 'serious expression, focused look, '
          break
        default:
          basePrompt += 'natural expression, '
      }
    }

    // Quality and style tags
    basePrompt += 'photorealistic, high quality, detailed, professional photography, natural lighting, 8k resolution'

    return basePrompt
  }

  const navigateImage = (direction: 'prev' | 'next') => {
    if (imageHistory.length <= 1) return

    let newIndex = currentImageIndex
    if (direction === 'prev' && currentImageIndex > 0) {
      newIndex = currentImageIndex - 1
    } else if (direction === 'next' && currentImageIndex < imageHistory.length - 1) {
      newIndex = currentImageIndex + 1
    }

    if (newIndex !== currentImageIndex) {
      setCurrentImageIndex(newIndex)
      setCurrentImage(imageHistory[newIndex])
    }
  }

  const toggleVisibility = () => {
    setIsVisible(!isVisible)
  }

  const renderCanvas = useCallback(() => {
    const canvas = canvasRef.current
    const image = imageRef.current
    
    if (!canvas || !image || !currentImage) return

    const ctx = canvas.getContext('2d')
    if (!ctx) return

    // Clear canvas
    ctx.clearRect(0, 0, canvas.width, canvas.height)

    // Draw image
    ctx.drawImage(image, 0, 0, canvas.width, canvas.height)
  }, [currentImage])

  useEffect(() => {
    if (currentImage && imageRef.current) {
      imageRef.current.onload = renderCanvas
      imageRef.current.src = `data:image/png;base64,${currentImage}`
    }
  }, [currentImage, renderCanvas])

  if (!isVisible) {
    return (
      <div className={`avatar-display hidden ${compact ? 'compact' : ''}`}>
        <button 
          className="show-avatar-btn"
          onClick={toggleVisibility}
          title="Show Avatar"
        >
          👁️ Show Avatar
        </button>
      </div>
    )
  }

  return (
    <div 
      className={`avatar-display ${compact ? 'compact' : ''}`}
      onMouseEnter={() => setShowControls(true)}
      onMouseLeave={() => setShowControls(false)}
    >
      <div className="avatar-header">
        <h3>{agent.name}</h3>
        <button 
          className="hide-avatar-btn"
          onClick={toggleVisibility}
          title="Hide Avatar"
        >
          👁️‍🗨️
        </button>
      </div>

      <div className="avatar-container">
        {currentImage ? (
          <>
            <canvas
              ref={canvasRef}
              className="avatar-canvas"
              width={compact ? 200 : 300}
              height={compact ? 300 : 400}
            />
            <img
              ref={imageRef}
              style={{ display: 'none' }}
              alt="Avatar"
            />
          </>
        ) : (
          <div className="avatar-placeholder-large">
            <div className="placeholder-text">{agent.name[0]}</div>
          </div>
        )}

        {isGenerating && (
          <div className="generation-overlay">
            <div className="generation-spinner"></div>
            <div className="generation-text">Generating...</div>
          </div>
        )}

        {generationError && (
          <div className="generation-error">
            <div className="error-text">{generationError}</div>
            <button 
              className="retry-btn"
              onClick={() => generateAvatar('portrait')}
            >
              Retry
            </button>
          </div>
        )}

        {showControls && !isGenerating && (
          <div className="avatar-controls">
            <div className="navigation-controls">
              {imageHistory.length > 1 && (
                <>
                  <button
                    className="nav-btn"
                    onClick={() => navigateImage('prev')}
                    disabled={currentImageIndex === 0}
                  >
                    ←
                  </button>
                  <span className="image-counter">
                    {currentImageIndex + 1} / {imageHistory.length}
                  </span>
                  <button
                    className="nav-btn"
                    onClick={() => navigateImage('next')}
                    disabled={currentImageIndex === imageHistory.length - 1}
                  >
                    →
                  </button>
                </>
              )}
            </div>

            <div className="generation-controls">
              <button
                className="control-btn"
                onClick={() => generateAvatar('portrait')}
                title="Generate Portrait"
              >
                📷
              </button>
              <button
                className="control-btn"
                onClick={() => generateAvatar('selfie')}
                title="Generate Selfie"
              >
                🤳
              </button>
              <button
                className="control-btn"
                onClick={() => generateAvatar('full-body')}
                title="Generate Full Body"
              >
                👤
              </button>
            </div>
          </div>
        )}
      </div>

      <div className="avatar-info">
        <div className="agent-mood">
          Mood: {agent.personality?.emotionalCharacteristics?.defaultMood || 'Content'}
        </div>
        <div className="agent-status">
          <span className="status-indicator online"></span>
          Online
        </div>
      </div>

      {!compact && (
        <div className="avatar-actions">
          <button
            className="action-btn primary"
            onClick={() => generateAvatar('portrait')}
            disabled={isGenerating}
          >
            {isGenerating ? 'Generating...' : 'New Photo'}
          </button>
          <button
            className="action-btn secondary"
            onClick={() => {
              const customPrompt = prompt('Enter custom prompt:')
              if (customPrompt) {
                generateAvatar('custom', customPrompt)
              }
            }}
            disabled={isGenerating}
          >
            Custom
          </button>
        </div>
      )}
    </div>
  )
}