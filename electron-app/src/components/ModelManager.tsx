import React, { useState, useEffect, useRef, useCallback } from 'react'
import electronService from '../services/electronService'
import './ModelManager.css'

interface ModelInfo {
    id: string
    name: string
    type: 'language' | 'image' | 'lora' | 'voice_stt' | 'voice_tts' | 'embedding'
    size: number
    format: string
    path: string
    isActive: boolean
    performance?: {
        speed: number
        quality: number
        memoryUsage: number
        compatibility: number
    }
    tags: string[]
    rating?: number
    description?: string
    author?: string
    version?: string
    installedAt: Date
    lastUsed?: Date
    downloadUrl?: string
    isFavorite?: boolean
    benchmarkResults?: BenchmarkResult[]
}

interface BenchmarkResult {
    metric: string
    value: number
    unit: string
    timestamp: Date
}

interface ModelRepository {
    name: string
    url: string
    type: 'huggingface' | 'civitai' | 'custom'
    categories: string[]
}

interface DiscoveredModel {
    id: string
    name: string
    description: string
    type: string
    size: number
    rating: number
    downloads: number
    author: string
    tags: string[]
    downloadUrl: string
    previewImage?: string
}

interface ModelManagerProps {
    onModelChange?: (modelId: string, type: string) => void
}

const ModelManager: React.FC<ModelManagerProps> = ({ onModelChange }) => {
    const [models, setModels] = useState<ModelInfo[]>([])
    const [loading, setLoading] = useState(false)
    const [dragActive, setDragActive] = useState(false)
    const [selectedCategory, setSelectedCategory] = useState<string>('all')
    const [searchQuery, setSearchQuery] = useState('')
    const [installProgress, setInstallProgress] = useState<{ [key: string]: number }>({})
    const [showDownloadDialog, setShowDownloadDialog] = useState(false)
    const [showDiscoveryDialog, setShowDiscoveryDialog] = useState(false)
    const [showBenchmarkDialog, setShowBenchmarkDialog] = useState(false)
    const [downloadUrl, setDownloadUrl] = useState('')
    const [discoveredModels, setDiscoveredModels] = useState<DiscoveredModel[]>([])
    const [repositories, setRepositories] = useState<ModelRepository[]>([])
    const [selectedRepository, setSelectedRepository] = useState<string>('huggingface')
    const [discoveryQuery, setDiscoveryQuery] = useState('')
    const [discoveryLoading, setDiscoveryLoading] = useState(false)
    const [selectedModelForBenchmark, setSelectedModelForBenchmark] = useState<string | null>(null)
    const [benchmarkRunning, setBenchmarkRunning] = useState(false)
    const [sortBy, setSortBy] = useState<'name' | 'size' | 'rating' | 'lastUsed'>('name')
    const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('asc')
    const [showFavoritesOnly, setShowFavoritesOnly] = useState(false)
    const fileInputRef = useRef<HTMLInputElement>(null)

    // Load installed models and repositories on component mount
    useEffect(() => {
        loadInstalledModels()
        loadRepositories()
    }, [])

    const loadInstalledModels = async () => {
        try {
            setLoading(true)
            const response = await fetch('http://localhost:8000/api/models/list')
            const data = await response.json()
            setModels(data.models || [])
        } catch (error) {
            console.error('Failed to load models:', error)
        } finally {
            setLoading(false)
        }
    }

    const loadRepositories = async () => {
        try {
            const response = await fetch('http://localhost:8000/api/models/repositories')
            const data = await response.json()
            setRepositories(data.repositories || [])
        } catch (error) {
            console.error('Failed to load repositories:', error)
        }
    }

    // Drag and drop handlers
    const handleDrag = useCallback((e: React.DragEvent) => {
        e.preventDefault()
        e.stopPropagation()
    }, [])

    const handleDragIn = useCallback((e: React.DragEvent) => {
        e.preventDefault()
        e.stopPropagation()
        if (e.dataTransfer.items && e.dataTransfer.items.length > 0) {
            setDragActive(true)
        }
    }, [])

    const handleDragOut = useCallback((e: React.DragEvent) => {
        e.preventDefault()
        e.stopPropagation()
        setDragActive(false)
    }, [])

    const handleDrop = useCallback(async (e: React.DragEvent) => {
        e.preventDefault()
        e.stopPropagation()
        setDragActive(false)

        if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
            const files = Array.from(e.dataTransfer.files)
            await handleFileInstall(files)
        }
    }, [])

    const handleFileSelect = async (e: React.ChangeEvent<HTMLInputElement>) => {
        if (e.target.files && e.target.files.length > 0) {
            const files = Array.from(e.target.files)
            await handleFileInstall(files)
        }
    }

    const handleFileInstall = async (files: File[]) => {
        for (const file of files) {
            try {
                // Validate file format
                const validation = await validateModelFile(file)
                if (!validation.valid) {
                    alert(`Invalid model file ${file.name}: ${validation.error}`)
                    continue
                }

                // Start installation
                const modelId = `${Date.now()}_${file.name}`
                setInstallProgress(prev => ({ ...prev, [modelId]: 0 }))

                const formData = new FormData()
                formData.append('file', file)
                formData.append('type', validation.type)

                const response = await fetch('http://localhost:8000/api/models/install', {
                    method: 'POST',
                    body: formData,
                })

                if (response.ok) {
                    // Monitor installation progress
                    await monitorInstallProgress(modelId, file.name)
                    await loadInstalledModels()
                } else {
                    throw new Error(`Installation failed: ${response.statusText}`)
                }
            } catch (error) {
                console.error(`Failed to install ${file.name}:`, error)
                alert(`Failed to install ${file.name}: ${error}`)
            } finally {
                setInstallProgress(prev => {
                    const newProgress = { ...prev }
                    delete newProgress[`${Date.now()}_${file.name}`]
                    return newProgress
                })
            }
        }
    }

    const validateModelFile = async (file: File): Promise<{ valid: boolean; type?: string; error?: string }> => {
        const validExtensions = ['.gguf', '.safetensors', '.bin', '.ckpt', '.pth']
        const extension = file.name.toLowerCase().substring(file.name.lastIndexOf('.'))

        if (!validExtensions.includes(extension)) {
            return { valid: false, error: 'Unsupported file format' }
        }

        // Determine model type based on filename and size
        let type = 'language'
        if (file.name.toLowerCase().includes('lora') || file.size < 200 * 1024 * 1024) {
            type = 'lora'
        } else if (file.name.toLowerCase().includes('sd') || file.name.toLowerCase().includes('diffusion')) {
            type = 'image'
        } else if (file.name.toLowerCase().includes('whisper') || file.name.toLowerCase().includes('stt')) {
            type = 'voice_stt'
        } else if (file.name.toLowerCase().includes('piper') || file.name.toLowerCase().includes('tts')) {
            type = 'voice_tts'
        }

        return { valid: true, type }
    }

    const monitorInstallProgress = async (modelId: string, fileName: string) => {
        return new Promise<void>((resolve) => {
            const interval = setInterval(async () => {
                try {
                    const response = await fetch(`http://localhost:8000/api/models/install-progress/${modelId}`)
                    const progress = await response.json()

                    setInstallProgress(prev => ({ ...prev, [modelId]: progress.percentage }))

                    if (progress.completed) {
                        clearInterval(interval)
                        resolve()
                    }
                } catch (error) {
                    console.error('Failed to get install progress:', error)
                    clearInterval(interval)
                    resolve()
                }
            }, 1000)
        })
    }

    const handleModelSwitch = async (modelId: string, type: string) => {
        try {
            const response = await fetch(`http://localhost:8000/api/models/switch`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ modelId, type })
            })

            if (response.ok) {
                // Update active model in state
                setModels(prev => prev.map(model => ({
                    ...model,
                    isActive: model.id === modelId && model.type === type
                })))

                onModelChange?.(modelId, type)
            } else {
                throw new Error('Failed to switch model')
            }
        } catch (error) {
            console.error('Failed to switch model:', error)
            alert('Failed to switch model')
        }
    }

    const handleModelRemove = async (modelId: string) => {
        if (!confirm('Are you sure you want to remove this model?')) return

        try {
            const response = await fetch(`http://localhost:8000/api/models/remove/${modelId}`, {
                method: 'DELETE'
            })

            if (response.ok) {
                await loadInstalledModels()
            } else {
                throw new Error('Failed to remove model')
            }
        } catch (error) {
            console.error('Failed to remove model:', error)
            alert('Failed to remove model')
        }
    }

    const handleDownloadModel = async () => {
        if (!downloadUrl.trim()) return

        try {
            setLoading(true)
            const response = await fetch('http://localhost:8000/api/models/download', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url: downloadUrl })
            })

            if (response.ok) {
                setShowDownloadDialog(false)
                setDownloadUrl('')
                await loadInstalledModels()
            } else {
                throw new Error('Download failed')
            }
        } catch (error) {
            console.error('Failed to download model:', error)
            alert('Failed to download model')
        } finally {
            setLoading(false)
        }
    }

    const discoverModels = async () => {
        if (!discoveryQuery.trim()) return

        try {
            setDiscoveryLoading(true)
            const response = await fetch(`http://localhost:8000/api/models/discover`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    query: discoveryQuery,
                    repository: selectedRepository,
                    category: selectedCategory !== 'all' ? selectedCategory : undefined
                })
            })

            if (response.ok) {
                const data = await response.json()
                setDiscoveredModels(data.models || [])
            } else {
                throw new Error('Discovery failed')
            }
        } catch (error) {
            console.error('Failed to discover models:', error)
            alert('Failed to discover models')
        } finally {
            setDiscoveryLoading(false)
        }
    }

    const downloadDiscoveredModel = async (model: DiscoveredModel) => {
        try {
            const modelId = `download_${Date.now()}`
            setInstallProgress(prev => ({ ...prev, [modelId]: 0 }))

            const response = await fetch('http://localhost:8000/api/models/download', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    url: model.downloadUrl,
                    model_type: model.type,
                    name: model.name,
                    description: model.description
                })
            })

            if (response.ok) {
                await monitorInstallProgress(modelId, model.name)
                await loadInstalledModels()
                setShowDiscoveryDialog(false)
            } else {
                throw new Error('Download failed')
            }
        } catch (error) {
            console.error('Failed to download discovered model:', error)
            alert('Failed to download model')
        }
    }

    const toggleFavorite = async (modelId: string) => {
        try {
            const response = await fetch(`http://localhost:8000/api/models/${modelId}/favorite`, {
                method: 'POST'
            })

            if (response.ok) {
                setModels(prev => prev.map(model =>
                    model.id === modelId
                        ? { ...model, isFavorite: !model.isFavorite }
                        : model
                ))
            }
        } catch (error) {
            console.error('Failed to toggle favorite:', error)
        }
    }

    const addModelTag = async (modelId: string, tag: string) => {
        try {
            const response = await fetch(`http://localhost:8000/api/models/${modelId}/tags`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ tag })
            })

            if (response.ok) {
                setModels(prev => prev.map(model =>
                    model.id === modelId
                        ? { ...model, tags: [...model.tags, tag] }
                        : model
                ))
            }
        } catch (error) {
            console.error('Failed to add tag:', error)
        }
    }

    const removeModelTag = async (modelId: string, tag: string) => {
        try {
            const response = await fetch(`http://localhost:8000/api/models/${modelId}/tags/${tag}`, {
                method: 'DELETE'
            })

            if (response.ok) {
                setModels(prev => prev.map(model =>
                    model.id === modelId
                        ? { ...model, tags: model.tags.filter(t => t !== tag) }
                        : model
                ))
            }
        } catch (error) {
            console.error('Failed to remove tag:', error)
        }
    }

    const benchmarkModel = async (modelId: string) => {
        try {
            setBenchmarkRunning(true)
            const response = await fetch(`http://localhost:8000/api/models/${modelId}/benchmark`, {
                method: 'POST'
            })

            if (response.ok) {
                const results = await response.json()
                setModels(prev => prev.map(model =>
                    model.id === modelId
                        ? { ...model, benchmarkResults: results.benchmarks }
                        : model
                ))
                setShowBenchmarkDialog(false)
            } else {
                throw new Error('Benchmark failed')
            }
        } catch (error) {
            console.error('Failed to benchmark model:', error)
            alert('Failed to benchmark model')
        } finally {
            setBenchmarkRunning(false)
        }
    }

    const exportModel = async (modelId: string) => {
        try {
            const response = await fetch(`http://localhost:8000/api/models/${modelId}/export`, {
                method: 'POST'
            })

            if (response.ok) {
                const blob = await response.blob()
                const url = window.URL.createObjectURL(blob)
                const a = document.createElement('a')
                a.href = url
                a.download = `model_${modelId}.zip`
                document.body.appendChild(a)
                a.click()
                window.URL.revokeObjectURL(url)
                document.body.removeChild(a)
            }
        } catch (error) {
            console.error('Failed to export model:', error)
            alert('Failed to export model')
        }
    }

    const optimizeModel = async (modelId: string, optimizationType: 'quantize' | 'prune' | 'convert') => {
        try {
            const response = await fetch(`http://localhost:8000/api/models/${modelId}/optimize`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ type: optimizationType })
            })

            if (response.ok) {
                await loadInstalledModels()
                alert('Model optimization completed')
            } else {
                throw new Error('Optimization failed')
            }
        } catch (error) {
            console.error('Failed to optimize model:', error)
            alert('Failed to optimize model')
        }
    }

    const filteredAndSortedModels = models
        .filter(model => {
            const matchesCategory = selectedCategory === 'all' || model.type === selectedCategory
            const matchesSearch = model.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
                model.tags.some(tag => tag.toLowerCase().includes(searchQuery.toLowerCase())) ||
                (model.description && model.description.toLowerCase().includes(searchQuery.toLowerCase())) ||
                (model.author && model.author.toLowerCase().includes(searchQuery.toLowerCase()))
            const matchesFavorites = !showFavoritesOnly || model.isFavorite
            return matchesCategory && matchesSearch && matchesFavorites
        })
        .sort((a, b) => {
            let comparison = 0

            switch (sortBy) {
                case 'name':
                    comparison = a.name.localeCompare(b.name)
                    break
                case 'size':
                    comparison = a.size - b.size
                    break
                case 'rating':
                    comparison = (a.rating || 0) - (b.rating || 0)
                    break
                case 'lastUsed':
                    const aDate = a.lastUsed || new Date(0)
                    const bDate = b.lastUsed || new Date(0)
                    comparison = aDate.getTime() - bDate.getTime()
                    break
            }

            return sortOrder === 'asc' ? comparison : -comparison
        })

    const formatFileSize = (bytes: number): string => {
        const sizes = ['Bytes', 'KB', 'MB', 'GB']
        if (bytes === 0) return '0 Bytes'
        const i = Math.floor(Math.log(bytes) / Math.log(1024))
        return Math.round(bytes / Math.pow(1024, i) * 100) / 100 + ' ' + sizes[i]
    }

    return (
        <div className="model-manager">
            <div className="model-manager-header">
                <h2>Model Manager</h2>
                <div className="model-manager-controls">
                    <input
                        type="text"
                        placeholder="Search models, tags, authors..."
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        className="search-input"
                    />
                    <select
                        value={selectedCategory}
                        onChange={(e) => setSelectedCategory(e.target.value)}
                        className="category-select"
                    >
                        <option value="all">All Models</option>
                        <option value="language">Language Models</option>
                        <option value="image">Image Generation</option>
                        <option value="lora">LoRA Adapters</option>
                        <option value="voice_stt">Speech-to-Text</option>
                        <option value="voice_tts">Text-to-Speech</option>
                        <option value="embedding">Embeddings</option>
                    </select>
                    <select
                        value={sortBy}
                        onChange={(e) => setSortBy(e.target.value as any)}
                        className="sort-select"
                    >
                        <option value="name">Sort by Name</option>
                        <option value="size">Sort by Size</option>
                        <option value="rating">Sort by Rating</option>
                        <option value="lastUsed">Sort by Last Used</option>
                    </select>
                    <button
                        onClick={() => setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc')}
                        className="sort-order-btn"
                        title={`Sort ${sortOrder === 'asc' ? 'Descending' : 'Ascending'}`}
                    >
                        {sortOrder === 'asc' ? '↑' : '↓'}
                    </button>
                    <button
                        onClick={() => setShowFavoritesOnly(!showFavoritesOnly)}
                        className={`favorites-btn ${showFavoritesOnly ? 'active' : ''}`}
                        title="Show Favorites Only"
                    >
                        ⭐
                    </button>
                    <button
                        onClick={() => setShowDiscoveryDialog(true)}
                        className="discovery-btn"
                    >
                        🔍 Discover
                    </button>
                    <button
                        onClick={() => setShowDownloadDialog(true)}
                        className="download-btn"
                    >
                        📥 Download
                    </button>
                    <button
                        onClick={() => fileInputRef.current?.click()}
                        className="install-btn"
                    >
                        📁 Install
                    </button>
                </div>
            </div>

            <div
                className={`drop-zone ${dragActive ? 'drag-active' : ''}`}
                onDragEnter={handleDragIn}
                onDragLeave={handleDragOut}
                onDragOver={handleDrag}
                onDrop={handleDrop}
            >
                {dragActive ? (
                    <div className="drop-message">
                        <div className="drop-icon">📁</div>
                        <p>Drop model files here to install</p>
                        <p className="drop-formats">Supported: .gguf, .safetensors, .bin, .ckpt, .pth</p>
                    </div>
                ) : (
                    <div className="models-grid">
                        {loading ? (
                            <div className="loading">Loading models...</div>
                        ) : filteredAndSortedModels.length === 0 ? (
                            <div className="no-models">
                                <p>No models found</p>
                                <p>Drag and drop model files here or click "Install Model"</p>
                            </div>
                        ) : (
                            filteredAndSortedModels.map(model => (
                                <div key={model.id} className={`model-card ${model.isActive ? 'active' : ''} ${model.isFavorite ? 'favorite' : ''}`}>
                                    <div className="model-header">
                                        <h3>{model.name}</h3>
                                        <div className="model-header-actions">
                                            <button
                                                onClick={() => toggleFavorite(model.id)}
                                                className={`favorite-btn ${model.isFavorite ? 'active' : ''}`}
                                                title="Toggle Favorite"
                                            >
                                                {model.isFavorite ? '⭐' : '☆'}
                                            </button>
                                            <div className="model-type">{model.type}</div>
                                        </div>
                                    </div>

                                    <div className="model-info">
                                        <div className="model-size">{formatFileSize(model.size)}</div>
                                        <div className="model-format">{model.format}</div>
                                        {model.author && (
                                            <div className="model-author">by {model.author}</div>
                                        )}
                                        {model.rating && (
                                            <div className="model-rating">
                                                {'★'.repeat(Math.floor(model.rating))}
                                                {model.rating % 1 !== 0 && '☆'}
                                                <span className="rating-value">({model.rating.toFixed(1)})</span>
                                            </div>
                                        )}
                                        {model.lastUsed && (
                                            <div className="model-last-used">
                                                Last used: {model.lastUsed.toLocaleDateString()}
                                            </div>
                                        )}
                                    </div>

                                    {model.performance && (
                                        <div className="model-performance">
                                            <div className="perf-metric">
                                                <span>Speed:</span>
                                                <div className="perf-bar">
                                                    <div
                                                        className="perf-fill"
                                                        style={{ width: `${model.performance.speed}%` }}
                                                    />
                                                </div>
                                            </div>
                                            <div className="perf-metric">
                                                <span>Quality:</span>
                                                <div className="perf-bar">
                                                    <div
                                                        className="perf-fill"
                                                        style={{ width: `${model.performance.quality}%` }}
                                                    />
                                                </div>
                                            </div>
                                        </div>
                                    )}

                                    <div className="model-tags">
                                        {model.tags.map(tag => (
                                            <span key={tag} className="model-tag">
                                                {tag}
                                                <button
                                                    onClick={() => removeModelTag(model.id, tag)}
                                                    className="tag-remove-btn"
                                                    title="Remove tag"
                                                >
                                                    ×
                                                </button>
                                            </span>
                                        ))}
                                        <button
                                            onClick={() => {
                                                const tag = prompt('Enter new tag:')
                                                if (tag) addModelTag(model.id, tag)
                                            }}
                                            className="add-tag-btn"
                                            title="Add tag"
                                        >
                                            +
                                        </button>
                                    </div>

                                    {model.description && (
                                        <p className="model-description">{model.description}</p>
                                    )}

                                    <div className="model-actions">
                                        {model.isActive ? (
                                            <span className="active-indicator">✓ Active</span>
                                        ) : (
                                            <button
                                                onClick={() => handleModelSwitch(model.id, model.type)}
                                                className="switch-btn"
                                            >
                                                Activate
                                            </button>
                                        )}
                                        <div className="model-action-menu">
                                            <button
                                                onClick={() => {
                                                    setSelectedModelForBenchmark(model.id)
                                                    setShowBenchmarkDialog(true)
                                                }}
                                                className="benchmark-btn"
                                                title="Benchmark Model"
                                            >
                                                📊
                                            </button>
                                            <button
                                                onClick={() => exportModel(model.id)}
                                                className="export-btn"
                                                title="Export Model"
                                            >
                                                📤
                                            </button>
                                            <div className="optimize-dropdown">
                                                <button className="optimize-btn" title="Optimize Model">⚙️</button>
                                                <div className="optimize-menu">
                                                    <button onClick={() => optimizeModel(model.id, 'quantize')}>Quantize</button>
                                                    <button onClick={() => optimizeModel(model.id, 'prune')}>Prune</button>
                                                    <button onClick={() => optimizeModel(model.id, 'convert')}>Convert</button>
                                                </div>
                                            </div>
                                            <button
                                                onClick={() => handleModelRemove(model.id)}
                                                className="remove-btn"
                                                title="Remove Model"
                                            >
                                                🗑️
                                            </button>
                                        </div>
                                    </div>

                                    {installProgress[model.id] !== undefined && (
                                        <div className="install-progress">
                                            <div className="progress-bar">
                                                <div
                                                    className="progress-fill"
                                                    style={{ width: `${installProgress[model.id]}%` }}
                                                />
                                            </div>
                                            <span>{Math.round(installProgress[model.id])}%</span>
                                        </div>
                                    )}
                                </div>
                            ))
                        )}
                    </div>
                )}
            </div>

            <input
                ref={fileInputRef}
                type="file"
                multiple
                accept=".gguf,.safetensors,.bin,.ckpt,.pth"
                onChange={handleFileSelect}
                style={{ display: 'none' }}
            />

            {showDownloadDialog && (
                <div className="modal-overlay">
                    <div className="download-dialog">
                        <h3>Download Model</h3>
                        <p>Enter a Hugging Face or CivitAI model URL:</p>
                        <input
                            type="text"
                            value={downloadUrl}
                            onChange={(e) => setDownloadUrl(e.target.value)}
                            placeholder="https://huggingface.co/model-name or https://civitai.com/models/..."
                            className="url-input"
                        />
                        <div className="dialog-actions">
                            <button onClick={() => setShowDownloadDialog(false)}>Cancel</button>
                            <button onClick={handleDownloadModel} disabled={!downloadUrl.trim()}>
                                Download
                            </button>
                        </div>
                    </div>
                </div>
            )}

            {showDiscoveryDialog && (
                <div className="modal-overlay">
                    <div className="discovery-dialog">
                        <h3>Discover Models</h3>
                        <div className="discovery-controls">
                            <select
                                value={selectedRepository}
                                onChange={(e) => setSelectedRepository(e.target.value)}
                                className="repository-select"
                            >
                                {repositories.map(repo => (
                                    <option key={repo.type} value={repo.type}>{repo.name}</option>
                                ))}
                            </select>
                            <input
                                type="text"
                                value={discoveryQuery}
                                onChange={(e) => setDiscoveryQuery(e.target.value)}
                                placeholder="Search for models..."
                                className="discovery-input"
                            />
                            <button
                                onClick={discoverModels}
                                disabled={!discoveryQuery.trim() || discoveryLoading}
                                className="search-btn"
                            >
                                {discoveryLoading ? 'Searching...' : 'Search'}
                            </button>
                        </div>

                        <div className="discovered-models">
                            {discoveredModels.map(model => (
                                <div key={model.id} className="discovered-model-card">
                                    <div className="discovered-model-header">
                                        <h4>{model.name}</h4>
                                        <div className="discovered-model-rating">
                                            {'★'.repeat(Math.floor(model.rating))} ({model.rating})
                                        </div>
                                    </div>
                                    <p className="discovered-model-description">{model.description}</p>
                                    <div className="discovered-model-info">
                                        <span className="discovered-model-size">{formatFileSize(model.size)}</span>
                                        <span className="discovered-model-downloads">{model.downloads} downloads</span>
                                        <span className="discovered-model-author">by {model.author}</span>
                                    </div>
                                    <div className="discovered-model-tags">
                                        {model.tags.map(tag => (
                                            <span key={tag} className="discovered-model-tag">{tag}</span>
                                        ))}
                                    </div>
                                    <button
                                        onClick={() => downloadDiscoveredModel(model)}
                                        className="download-discovered-btn"
                                    >
                                        Download
                                    </button>
                                </div>
                            ))}
                        </div>

                        <div className="dialog-actions">
                            <button onClick={() => setShowDiscoveryDialog(false)}>Close</button>
                        </div>
                    </div>
                </div>
            )}

            {showBenchmarkDialog && selectedModelForBenchmark && (
                <div className="modal-overlay">
                    <div className="benchmark-dialog">
                        <h3>Benchmark Model</h3>
                        <p>This will test the model's performance across various metrics.</p>
                        <div className="benchmark-options">
                            <label>
                                <input type="checkbox" defaultChecked /> Speed Test
                            </label>
                            <label>
                                <input type="checkbox" defaultChecked /> Quality Assessment
                            </label>
                            <label>
                                <input type="checkbox" defaultChecked /> Memory Usage
                            </label>
                            <label>
                                <input type="checkbox" defaultChecked /> Compatibility Check
                            </label>
                        </div>
                        <div className="dialog-actions">
                            <button onClick={() => setShowBenchmarkDialog(false)}>Cancel</button>
                            <button
                                onClick={() => benchmarkModel(selectedModelForBenchmark)}
                                disabled={benchmarkRunning}
                                className="benchmark-start-btn"
                            >
                                {benchmarkRunning ? 'Running...' : 'Start Benchmark'}
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    )
}

export default ModelManager