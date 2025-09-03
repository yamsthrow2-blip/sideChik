import React, { useState, useEffect } from 'react'
import { AppearanceProfile } from '../types/agent'
import './ImageGenerationPanel.css'

interface GeneratedImage {
  id: string
  url: string
  prompt: string
  timestamp: Date
  nsfw: boolean
  favorite: boolean
  tags: string[]
}

interface ImageGenerationPanelProps {
  agentId: string
  agentName: string
  appearance: AppearanceProfile
  onImageGenerated?: (imageUrl: string) => void
}

const ImageGenerationPanel: React.FC<ImageGenerationPanelProps> = ({
  agentId,
  agentName,
  appearance,
  onImageGenerated
}) => {
  const [isGenerating, setIsGenerating] = useState(false)
  const [customPrompt, setCustomPrompt] = useState('')
  const [nsfwEnabled, setNsfwEnabled] = useState(false)
  const [selectedLoRA, setSelectedLoRA] = useState('')
  const [availableLoRAs, setAvailableLoRAs] = useState<string[]>([])
  const [generatedImages, setGeneratedImages] = useState<GeneratedImage[]>([])
  const [selectedCategory, setSelectedCategory] = useState<string>('all')
  const [showGallery, setShowGallery] = useState(true)
  const [generationProgress, setGenerationProgress] = useState(0)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    loadAvailableLoRAs()
    loadGeneratedImages()
  }, [agentId])

  const loadAvailableLoRAs = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/models/lora')
      const loras = await response.json()
      setAvailableLoRAs(loras.map((lora: any) => lora.name))
    } catch (error) {
      console.error('Failed to load LoRA adapters:', error)
    }
  }

  const loadGeneratedImages = async () => {
    try {
      const response = await fetch(`http://localhost:8000/api/images/gallery/${agentId}`)
      const images = await response.json()
      setGeneratedImages(images.map((img: any) => ({
        ...img,
        timestamp: new Date(img.timestamp)
      })))
    } catch (error) {
      console.error('Failed to load generated images:', error)
    }
  }

  const generateImage = async (type: 'portrait' | 'full-body' | 'custom') => {
    if (isGenerating) return

    try {
      setIsGenerating(true)
      setGenerationProgress(0)
      setError(null)

      let prompt = customPrompt
      if (type !== 'custom') {
        prompt = buildAppearancePrompt(type)
      }

      // Start generation
      const response = await fetch('http://localhost:8000/api/images/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          agentId,
          prompt,
          nsfw: nsfwEnabled,
          loraAdapter: selectedLoRA,
          appearanceSettings: appearance,
          imageType: type
        })
      })

      if (!response.ok) {
        throw new Error('Image generation failed')
      }

      // Monitor progress
      const progressInterval = setInterval(async () => {
        try {
          const progressResponse = await fetch(`http://localhost:8000/api/images/progress/${agentId}`)
          const progress = await progressResponse.json()
          setGenerationProgress(progress.percentage)

          if (progress.completed) {
            clearInterval(progressInterval)
            const imageData = progress.imageData
            
            // Add to gallery
            const newImage: GeneratedImage = {
              id: Date.now().toString(),
              url: `data:image/png;base64,${imageData}`,
              prompt,
              timestamp: new Date(),
              nsfw: nsfwEnabled,
              favorite: false,
              tags: [type, ...(nsfwEnabled ? ['nsfw'] : ['sfw'])]
            }

            setGeneratedImages(prev => [newImage, ...prev])
            onImageGenerated?.(newImage.url)
            setIsGenerating(false)
            setGenerationProgress(0)
          }
        } catch (error) {
          console.error('Failed to get generation progress:', error)
          clearInterval(progressInterval)
          setIsGenerating(false)
          setError('Generation progress monitoring failed')
        }
      }, 1000)

    } catch (error) {
      console.error('Image generation failed:', error)
      setError('Image generation failed')
      setIsGenerating(false)
      setGenerationProgress(0)
    }
  }

  const buildAppearancePrompt = (type: 'portrait' | 'full-body'): string => {
    const parts = []

    // Base description
    parts.push(`beautiful ${appearance.physical.ethnicity.toLowerCase()} woman`)
    
    // Age
    parts.push(`${appearance.physical.age} years old`)

    // Hair
    parts.push(`${appearance.hair.color} ${appearance.hair.length} ${appearance.hair.texture} hair`)
    if (appearance.hair.style) {
      parts.push(`${appearance.hair.style} hairstyle`)
    }

    // Eyes
    parts.push(`${appearance.face.eyeColor} ${appearance.face.eyeShape} eyes`)

    // Face
    parts.push(`${appearance.face.shape} face shape`)

    // Body (for full-body shots)
    if (type === 'full-body') {
      parts.push(`${appearance.body.bodyType} body type`)
      if (appearance.body.bustSize) {
        parts.push(`${appearance.body.bustSize} cup size`)
      }
    }

    // Clothing
    if (appearance.clothing?.style) {
      parts.push(`${appearance.clothing.style} style clothing`)
    }

    // Makeup
    if (appearance.customization?.makeupStyle && appearance.customization?.makeupFrequency > 50) {
      parts.push(`${appearance.customization.makeupStyle} makeup`)
    }

    // Quality tags
    parts.push('photorealistic', 'high quality', 'detailed', '8k resolution')

    // Shot type
    if (type === 'portrait') {
      parts.push('portrait shot', 'head and shoulders')
    } else {
      parts.push('full body shot', 'standing pose')
    }

    return parts.join(', ')
  }

  const toggleFavorite = async (imageId: string) => {
    try {
      const image = generatedImages.find(img => img.id === imageId)
      if (!image) return

      const updatedImage = { ...image, favorite: !image.favorite }
      
      await fetch(`http://localhost:8000/api/images/favorite`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ imageId, favorite: updatedImage.favorite })
      })

      setGeneratedImages(prev => 
        prev.map(img => img.id === imageId ? updatedImage : img)
      )
    } catch (error) {
      console.error('Failed to toggle favorite:', error)
    }
  }

  const deleteImage = async (imageId: string) => {
    if (!confirm('Are you sure you want to delete this image?')) return

    try {
      await fetch(`http://localhost:8000/api/images/delete/${imageId}`, {
        method: 'DELETE'
      })

      setGeneratedImages(prev => prev.filter(img => img.id !== imageId))
    } catch (error) {
      console.error('Failed to delete image:', error)
    }
  }

  const exportImage = (image: GeneratedImage) => {
    const link = document.createElement('a')
    link.href = image.url
    link.download = `${agentName}_${image.timestamp.toISOString().split('T')[0]}_${image.id}.png`
    link.click()
  }

  const filteredImages = generatedImages.filter(image => {
    if (selectedCategory === 'all') return true
    if (selectedCategory === 'favorites') return image.favorite
    if (selectedCategory === 'nsfw') return image.nsfw
    if (selectedCategory === 'sfw') return !image.nsfw
    return image.tags.includes(selectedCategory)
  })

  return (
    <div className="image-generation-panel">
      <div className="generation-controls">
        <h3>Image Generation</h3>
        
        {error && (
          <div className="error-message">
            {error}
            <button onClick={() => setError(null)}>×</button>
          </div>
        )}

        <div className="generation-options">
          <div className="prompt-section">
            <label>Custom Prompt (optional):</label>
            <textarea
              value={customPrompt}
              onChange={(e) => setCustomPrompt(e.target.value)}
              placeholder="Enter custom prompt or leave empty for automatic generation..."
              className="prompt-input"
              rows={3}
            />
          </div>

          <div className="generation-settings">
            <div className="setting-group">
              <label>LoRA Adapter:</label>
              <select
                value={selectedLoRA}
                onChange={(e) => setSelectedLoRA(e.target.value)}
                className="lora-select"
              >
                <option value="">None</option>
                {availableLoRAs.map(lora => (
                  <option key={lora} value={lora}>{lora}</option>
                ))}
              </select>
            </div>

            <div className="setting-group">
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  checked={nsfwEnabled}
                  onChange={(e) => setNsfwEnabled(e.target.checked)}
                />
                Enable NSFW Content
              </label>
            </div>
          </div>

          <div className="generation-buttons">
            <button
              onClick={() => generateImage('portrait')}
              disabled={isGenerating}
              className="gen-btn portrait"
            >
              Generate Portrait
            </button>
            <button
              onClick={() => generateImage('full-body')}
              disabled={isGenerating}
              className="gen-btn full-body"
            >
              Generate Full Body
            </button>
            <button
              onClick={() => generateImage('custom')}
              disabled={isGenerating || !customPrompt.trim()}
              className="gen-btn custom"
            >
              Generate Custom
            </button>
          </div>

          {isGenerating && (
            <div className="generation-progress">
              <div className="progress-bar">
                <div 
                  className="progress-fill"
                  style={{ width: `${generationProgress}%` }}
                />
              </div>
              <span className="progress-text">
                Generating... {Math.round(generationProgress)}%
              </span>
            </div>
          )}
        </div>
      </div>

      <div className="image-gallery">
        <div className="gallery-header">
          <h3>Image Gallery ({filteredImages.length})</h3>
          <div className="gallery-controls">
            <select
              value={selectedCategory}
              onChange={(e) => setSelectedCategory(e.target.value)}
              className="category-filter"
            >
              <option value="all">All Images</option>
              <option value="favorites">Favorites</option>
              <option value="portrait">Portraits</option>
              <option value="full-body">Full Body</option>
              <option value="custom">Custom</option>
              <option value="sfw">SFW</option>
              <option value="nsfw">NSFW</option>
            </select>
            <button
              onClick={() => setShowGallery(!showGallery)}
              className="toggle-gallery"
            >
              {showGallery ? 'Hide' : 'Show'} Gallery
            </button>
          </div>
        </div>

        {showGallery && (
          <div className="gallery-grid">
            {filteredImages.length === 0 ? (
              <div className="no-images">
                <p>No images generated yet</p>
                <p>Use the generation controls above to create images</p>
              </div>
            ) : (
              filteredImages.map(image => (
                <div key={image.id} className="image-card">
                  <div className="image-container">
                    <img src={image.url} alt={`Generated ${image.prompt}`} />
                    <div className="image-overlay">
                      <button
                        onClick={() => toggleFavorite(image.id)}
                        className={`favorite-btn ${image.favorite ? 'active' : ''}`}
                      >
                        ❤️
                      </button>
                      <button
                        onClick={() => exportImage(image)}
                        className="export-btn"
                      >
                        💾
                      </button>
                      <button
                        onClick={() => deleteImage(image.id)}
                        className="delete-btn"
                      >
                        🗑️
                      </button>
                    </div>
                  </div>
                  
                  <div className="image-info">
                    <div className="image-tags">
                      {image.tags.map(tag => (
                        <span key={tag} className={`tag ${tag}`}>{tag}</span>
                      ))}
                    </div>
                    <div className="image-date">
                      {image.timestamp.toLocaleDateString()}
                    </div>
                  </div>
                  
                  {image.prompt && (
                    <div className="image-prompt">
                      <details>
                        <summary>Prompt</summary>
                        <p>{image.prompt}</p>
                      </details>
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        )}
      </div>
    </div>
  )
}

export default ImageGenerationPanel