import React, { useState, useEffect, useCallback, useRef } from 'react'
import { AppearanceProfile } from '../types/agent'
import { useImageQueue } from '../hooks/useImageQueue'
import './VisualPreview.css'

interface VisualPreviewProps {
  appearance: AppearanceProfile
  agentName: string
  agentId?: string
  nsfw?: boolean
  compact?: boolean
}

export const VisualPreview: React.FC<VisualPreviewProps> = ({
  appearance,
  agentName,
  agentId = 'preview-' + Date.now(),
  nsfw = false,
  compact = false
}) => {
  const [imageUrl, setImageUrl] = useState<string | null>(null)
  const [isGenerating, setIsGenerating] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [showNSFW, setShowNSFW] = useState(false)
  const [currentRequestId, setCurrentRequestId] = useState<string | null>(null)
  const [progress, setProgress] = useState(0)
  const debounceTimerRef = useRef<NodeJS.Timeout | null>(null)
  
  // Use the image queue hook for async generation
  const imageQueue = useImageQueue({ 
    agentId, 
    autoConnect: true 
  })

  const generatePrompt = useCallback(() => {
    const parts = []
    
    // Basic description with character consistency
    parts.push(`beautiful ${appearance.physical.age} year old woman`)
    
    // Ethnicity
    if (appearance.physical.ethnicity !== 'Other') {
      parts.push(`${appearance.physical.ethnicity.toLowerCase()} ethnicity`)
    }
    
    // Face features
    parts.push(`${appearance.face.shape} face shape`)
    parts.push(`${appearance.face.eyeShape} ${appearance.face.eyeColor} eyes`)
    parts.push(`${appearance.face.noseShape} nose`)
    parts.push(`${appearance.face.lipShape} lips`)
    
    // Hair
    parts.push(`${appearance.hair.length} ${appearance.hair.texture} ${appearance.hair.color} hair`)
    if (appearance.hair.style) {
      parts.push(`${appearance.hair.style} hairstyle`)
    }
    
    // Body type
    parts.push(`${appearance.body.bodyType} body type`)
    
    // Height description
    if (appearance.physical.height > 170) {
      parts.push('tall')
    } else if (appearance.physical.height < 160) {
      parts.push('petite')
    }
    
    // NSFW additions
    if (nsfw && showNSFW) {
      parts.push(`${appearance.body.bustSize} cup size`)
      parts.push('nude', 'explicit', 'nsfw')
    } else {
      parts.push('clothed', 'sfw', 'portrait')
    }
    
    // Quality modifiers for local model generation
    parts.push('high quality', 'detailed', 'realistic', 'photorealistic', 'masterpiece', '8k')
    
    return parts.join(', ')
  }, [appearance, nsfw, showNSFW])

  const generateImage = useCallback(async () => {
    if (isGenerating || imageQueue.isLoading) return
    
    setIsGenerating(true)
    setError(null)
    setProgress(0)
    
    try {
      const prompt = generatePrompt()
      
      // Cancel any existing request
      if (currentRequestId) {
        await imageQueue.cancelRequest(currentRequestId)
      }
      
      // Queue new image generation with local model settings
      const requestId = await imageQueue.queueImage({
        prompt,
        negative_prompt: 'ugly, deformed, blurry, low quality, distorted, cartoon, anime, inconsistent character, multiple people, different person',
        width: compact ? 512 : 768,
        height: compact ? 768 : 1024,
        steps: 30, // Increased for better quality with local models
        guidance_scale: 7.5,
        seed: -1, // Let character consistency engine handle seeding
        nsfw: showNSFW,
        quality: 'standard',
        use_character_consistency: true, // Enable character consistency
        style: 'photorealistic'
      })
      
      setCurrentRequestId(requestId)
      
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to queue image generation')
      setIsGenerating(false)
    }
  }, [generatePrompt, compact, isGenerating, imageQueue, currentRequestId, showNSFW])

  // Setup image queue event handlers
  useEffect(() => {
    imageQueue.onImageProgress((data) => {
      if (data.request_id === currentRequestId) {
        setProgress(data.progress || 0)
      }
    })

    imageQueue.onImageCompleted((data) => {
      if (data.request_id === currentRequestId) {
        setIsGenerating(false)
        setProgress(1.0)
        setCurrentRequestId(null)
        
        // Handle the completed image
        if (data.image_data) {
          const imageData = data.image_data
          if (imageData.startsWith('data:')) {
            setImageUrl(imageData)
          } else if (imageData.startsWith('<svg')) {
            setImageUrl(`data:image/svg+xml;base64,${btoa(imageData)}`)
          } else {
            setImageUrl(`data:image/png;base64,${imageData}`)
          }
        }
      }
    })

    imageQueue.onImageFailed((data) => {
      if (data.request_id === currentRequestId) {
        setIsGenerating(false)
        setProgress(0)
        setCurrentRequestId(null)
        setError(data.error || 'Image generation failed')
      }
    })
  }, [imageQueue, currentRequestId])

  // Auto-generate when appearance changes with debouncing
  useEffect(() => {
    // Clear existing timer
    if (debounceTimerRef.current) {
      clearTimeout(debounceTimerRef.current)
    }
    
    // Set new timer for debounced generation
    debounceTimerRef.current = setTimeout(() => {
      generateImage()
    }, 2000) // Increased debounce for local generation
    
    return () => {
      if (debounceTimerRef.current) {
        clearTimeout(debounceTimerRef.current)
      }
    }
  }, [appearance, showNSFW, generateImage])

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (currentRequestId) {
        imageQueue.cancelRequest(currentRequestId)
      }
    }
  }, [currentRequestId, imageQueue])

  const handleNSFWToggle = () => {
    setShowNSFW(!showNSFW)
  }

  return (
    <div className={`visual-preview ${compact ? 'compact' : ''} ${imageQueue.isConnected ? 'connected' : 'disconnected'}`}>
      <div className="preview-header">
        <h4>{agentName}</h4>
        <div className="preview-controls">
          {nsfw && (
            <button
              className={`nsfw-toggle ${showNSFW ? 'active' : ''}`}
              onClick={handleNSFWToggle}
              title="Toggle NSFW preview"
            >
              {showNSFW ? '🔞' : '👤'}
            </button>
          )}
          <button
            className="regenerate-btn"
            onClick={generateImage}
            disabled={isGenerating || imageQueue.isLoading}
            title={isGenerating ? 'Generating...' : 'Regenerate image'}
          >
            {isGenerating ? '⏳' : '🔄'}
          </button>
          {currentRequestId && (
            <button
              className="cancel-btn"
              onClick={() => currentRequestId && imageQueue.cancelRequest(currentRequestId)}
              title="Cancel generation"
            >
              ❌
            </button>
          )}
        </div>
      </div>
      
      <div className="preview-image-container">
        {isGenerating && (
          <div className="generating-overlay">
            <div className="spinner"></div>
            <div className="generation-info">
              <p>Generating preview...</p>
              {progress > 0 && (
                <div className="progress-container">
                  <div className="progress-bar">
                    <div 
                      className="progress-fill" 
                      style={{ width: `${progress * 100}%` }}
                    />
                  </div>
                  <span className="progress-text">{Math.round(progress * 100)}%</span>
                </div>
              )}
              {imageQueue.queueInfo && imageQueue.queueInfo.queue_length > 0 && (
                <p className="queue-info">Queue position: {imageQueue.queueInfo.queue_length}</p>
              )}
            </div>
          </div>
        )}
        
        {error && (
          <div className="error-overlay">
            <div className="error-content">
              <p>❌ {error}</p>
              <div className="error-actions">
                <button onClick={generateImage} className="retry-btn">
                  Retry
                </button>
                {!imageQueue.isConnected && (
                  <button onClick={() => imageQueue.connect()} className="reconnect-btn">
                    Reconnect
                  </button>
                )}
              </div>
              {!imageQueue.isConnected && (
                <p className="connection-status">
                  ⚠️ Disconnected from image service
                </p>
              )}
            </div>
          </div>
        )}
        
        {imageUrl && !isGenerating && (
          <img
            src={imageUrl}
            alt={`${agentName} preview`}
            className="preview-image"
            onError={() => setError('Failed to load image')}
          />
        )}
        
        {!imageUrl && !isGenerating && !error && (
          <div className="placeholder-image">
            <div className="avatar-placeholder">
              {agentName[0]}
            </div>
            <p>Click regenerate to create preview</p>
            <p className="placeholder-hint">
              Preview will update automatically when you change appearance settings
            </p>
          </div>
        )}
      </div>
      
      <div className="appearance-summary">
        <div className="summary-item">
          <span>Ethnicity:</span> {appearance.physical.ethnicity}
        </div>
        <div className="summary-item">
          <span>Age:</span> {appearance.physical.age}
        </div>
        <div className="summary-item">
          <span>Height:</span> {appearance.physical.height}cm
        </div>
        <div className="summary-item">
          <span>Body:</span> {appearance.body.bodyType}
        </div>
        <div className="summary-item">
          <span>Hair:</span> {appearance.hair.length} {appearance.hair.color}
        </div>
        
        {/* Queue status */}
        {imageQueue.queueInfo && (
          <div className="queue-status">
            <div className="summary-item">
              <span>Queue:</span> {imageQueue.queueInfo.queue_length} pending
            </div>
            <div className="summary-item">
              <span>Status:</span> 
              <span className={`connection-indicator ${imageQueue.isConnected ? 'connected' : 'disconnected'}`}>
                {imageQueue.isConnected ? 'Connected' : 'Disconnected'}
              </span>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}