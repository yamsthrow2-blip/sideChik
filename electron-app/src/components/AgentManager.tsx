import React, { useState, useEffect } from 'react'
import { AgentProfile } from '../types/agent'
import './AgentManager.css'

interface AgentManagerProps {
  onAgentSelect: (agent: AgentProfile) => void
  onCreateNew: () => void
  currentAgentId?: string
}

interface AgentSummary {
  id: string
  name: string
  personality: {
    primaryArchetype: string
    traits: string[]
  }
  appearance: {
    preview: string // Base64 image
    description: string
  }
  stats: {
    conversationCount: number
    lastActive: Date
    relationshipLevel: number
    favoriteTopics: string[]
  }
  created: Date
}

const AgentManager: React.FC<AgentManagerProps> = ({
  onAgentSelect,
  onCreateNew,
  currentAgentId
}) => {
  const [agents, setAgents] = useState<AgentSummary[]>([])
  const [loading, setLoading] = useState(true)
  const [searchQuery, setSearchQuery] = useState('')
  const [sortBy, setSortBy] = useState<'name' | 'lastActive' | 'created' | 'conversations'>('lastActive')
  const [showDeleteConfirm, setShowDeleteConfirm] = useState<string | null>(null)
  const [selectedAgent, setSelectedAgent] = useState<string | null>(currentAgentId || null)

  useEffect(() => {
    loadAgents()
  }, [])

  const loadAgents = async () => {
    try {
      setLoading(true)
      const response = await fetch('http://localhost:8000/api/agents/list')
      const agentData = await response.json()
      
      const agentSummaries: AgentSummary[] = agentData.map((agent: any) => ({
        id: agent.id,
        name: agent.name,
        personality: {
          primaryArchetype: agent.personality.primaryArchetype,
          traits: Object.keys(agent.personality.traits || {}).slice(0, 3)
        },
        appearance: {
          preview: agent.appearance.preview || '',
          description: buildAppearanceDescription(agent.appearance)
        },
        stats: {
          conversationCount: agent.stats?.conversationCount || 0,
          lastActive: new Date(agent.stats?.lastActive || agent.created),
          relationshipLevel: agent.stats?.relationshipLevel || 0,
          favoriteTopics: agent.stats?.favoriteTopics || []
        },
        created: new Date(agent.created)
      }))

      setAgents(agentSummaries)
    } catch (error) {
      console.error('Failed to load agents:', error)
    } finally {
      setLoading(false)
    }
  }

  const buildAppearanceDescription = (appearance: any): string => {
    const parts = []
    
    if (appearance.physical?.ethnicity) {
      parts.push(appearance.physical.ethnicity)
    }
    
    if (appearance.hair?.color && appearance.hair?.length) {
      parts.push(`${appearance.hair.color} ${appearance.hair.length} hair`)
    }
    
    if (appearance.face?.eyeColor) {
      parts.push(`${appearance.face.eyeColor} eyes`)
    }
    
    if (appearance.body?.bodyType) {
      parts.push(`${appearance.body.bodyType} build`)
    }

    return parts.join(', ') || 'Custom appearance'
  }

  const handleAgentSelect = async (agentId: string) => {
    try {
      const response = await fetch(`http://localhost:8000/api/agents/${agentId}`)
      const agent = await response.json()
      setSelectedAgent(agentId)
      onAgentSelect(agent)
    } catch (error) {
      console.error('Failed to load agent:', error)
    }
  }

  const handleAgentDuplicate = async (agentId: string) => {
    try {
      const response = await fetch(`http://localhost:8000/api/agents/${agentId}/duplicate`, {
        method: 'POST'
      })
      
      if (response.ok) {
        await loadAgents()
      } else {
        throw new Error('Failed to duplicate agent')
      }
    } catch (error) {
      console.error('Failed to duplicate agent:', error)
      alert('Failed to duplicate agent')
    }
  }

  const handleAgentDelete = async (agentId: string) => {
    try {
      const response = await fetch(`http://localhost:8000/api/agents/${agentId}`, {
        method: 'DELETE'
      })
      
      if (response.ok) {
        await loadAgents()
        if (selectedAgent === agentId) {
          setSelectedAgent(null)
        }
      } else {
        throw new Error('Failed to delete agent')
      }
    } catch (error) {
      console.error('Failed to delete agent:', error)
      alert('Failed to delete agent')
    } finally {
      setShowDeleteConfirm(null)
    }
  }

  const handleExportAgent = async (agentId: string) => {
    try {
      const response = await fetch(`http://localhost:8000/api/agents/${agentId}/export`)
      const agentData = await response.json()
      
      const dataStr = JSON.stringify(agentData, null, 2)
      const dataBlob = new Blob([dataStr], { type: 'application/json' })
      
      const link = document.createElement('a')
      link.href = URL.createObjectURL(dataBlob)
      link.download = `${agentData.name.replace(/[^a-z0-9]/gi, '_')}_agent.json`
      link.click()
      
      URL.revokeObjectURL(link.href)
    } catch (error) {
      console.error('Failed to export agent:', error)
      alert('Failed to export agent')
    }
  }

  const handleImportAgent = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (!file) return

    try {
      const text = await file.text()
      const agentData = JSON.parse(text)
      
      const response = await fetch('http://localhost:8000/api/agents/import', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(agentData)
      })
      
      if (response.ok) {
        await loadAgents()
      } else {
        throw new Error('Failed to import agent')
      }
    } catch (error) {
      console.error('Failed to import agent:', error)
      alert('Failed to import agent. Please check the file format.')
    }
    
    // Reset file input
    event.target.value = ''
  }

  const filteredAndSortedAgents = agents
    .filter(agent => 
      agent.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      agent.personality.primaryArchetype.toLowerCase().includes(searchQuery.toLowerCase()) ||
      agent.personality.traits.some(trait => 
        trait.toLowerCase().includes(searchQuery.toLowerCase())
      )
    )
    .sort((a, b) => {
      switch (sortBy) {
        case 'name':
          return a.name.localeCompare(b.name)
        case 'lastActive':
          return b.stats.lastActive.getTime() - a.stats.lastActive.getTime()
        case 'created':
          return b.created.getTime() - a.created.getTime()
        case 'conversations':
          return b.stats.conversationCount - a.stats.conversationCount
        default:
          return 0
      }
    })

  const formatDate = (date: Date): string => {
    const now = new Date()
    const diffMs = now.getTime() - date.getTime()
    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24))
    
    if (diffDays === 0) {
      return 'Today'
    } else if (diffDays === 1) {
      return 'Yesterday'
    } else if (diffDays < 7) {
      return `${diffDays} days ago`
    } else {
      return date.toLocaleDateString()
    }
  }

  const getRelationshipLabel = (level: number): string => {
    if (level < 20) return 'Stranger'
    if (level < 40) return 'Acquaintance'
    if (level < 60) return 'Friend'
    if (level < 80) return 'Close Friend'
    return 'Intimate'
  }

  if (loading) {
    return (
      <div className="agent-manager loading">
        <div className="loading-spinner"></div>
        <p>Loading agents...</p>
      </div>
    )
  }

  return (
    <div className="agent-manager">
      <div className="agent-manager-header">
        <h2>Agent Manager</h2>
        <div className="header-controls">
          <input
            type="text"
            placeholder="Search agents..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="search-input"
          />
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as any)}
            className="sort-select"
          >
            <option value="lastActive">Last Active</option>
            <option value="name">Name</option>
            <option value="created">Created</option>
            <option value="conversations">Conversations</option>
          </select>
          <button onClick={onCreateNew} className="create-new-btn">
            Create New Agent
          </button>
        </div>
      </div>

      <div className="import-export-controls">
        <label className="import-btn">
          Import Agent
          <input
            type="file"
            accept=".json"
            onChange={handleImportAgent}
            style={{ display: 'none' }}
          />
        </label>
      </div>

      <div className="agents-grid">
        {filteredAndSortedAgents.length === 0 ? (
          <div className="no-agents">
            <div className="no-agents-icon">👥</div>
            <h3>No agents found</h3>
            <p>
              {searchQuery 
                ? 'No agents match your search criteria'
                : 'Create your first AI girlfriend to get started'
              }
            </p>
            <button onClick={onCreateNew} className="create-first-btn">
              Create Your First Agent
            </button>
          </div>
        ) : (
          filteredAndSortedAgents.map(agent => (
            <div
              key={agent.id}
              className={`agent-card ${selectedAgent === agent.id ? 'selected' : ''}`}
            >
              <div className="agent-preview">
                {agent.appearance.preview ? (
                  <img 
                    src={`data:image/png;base64,${agent.appearance.preview}`}
                    alt={agent.name}
                    className="agent-avatar"
                  />
                ) : (
                  <div className="agent-avatar-placeholder">
                    <span className="avatar-icon">👤</span>
                  </div>
                )}
                
                <div className="agent-status">
                  <div className={`status-indicator ${agent.stats.lastActive > new Date(Date.now() - 24 * 60 * 60 * 1000) ? 'active' : 'inactive'}`} />
                </div>
              </div>

              <div className="agent-info">
                <h3 className="agent-name">{agent.name}</h3>
                <p className="agent-archetype">{agent.personality.primaryArchetype}</p>
                <p className="agent-description">{agent.appearance.description}</p>
                
                <div className="agent-traits">
                  {agent.personality.traits.map(trait => (
                    <span key={trait} className="trait-tag">{trait}</span>
                  ))}
                </div>

                <div className="agent-stats">
                  <div className="stat">
                    <span className="stat-label">Conversations:</span>
                    <span className="stat-value">{agent.stats.conversationCount}</span>
                  </div>
                  <div className="stat">
                    <span className="stat-label">Relationship:</span>
                    <span className="stat-value">{getRelationshipLabel(agent.stats.relationshipLevel)}</span>
                  </div>
                  <div className="stat">
                    <span className="stat-label">Last Active:</span>
                    <span className="stat-value">{formatDate(agent.stats.lastActive)}</span>
                  </div>
                </div>

                {agent.stats.favoriteTopics.length > 0 && (
                  <div className="favorite-topics">
                    <span className="topics-label">Favorite topics:</span>
                    <span className="topics-list">
                      {agent.stats.favoriteTopics.slice(0, 3).join(', ')}
                    </span>
                  </div>
                )}
              </div>

              <div className="agent-actions">
                <button
                  onClick={() => handleAgentSelect(agent.id)}
                  className="select-btn primary"
                >
                  {selectedAgent === agent.id ? 'Selected' : 'Select'}
                </button>
                
                <div className="action-menu">
                  <button
                    onClick={() => handleAgentDuplicate(agent.id)}
                    className="action-btn"
                    title="Duplicate Agent"
                  >
                    📋
                  </button>
                  <button
                    onClick={() => handleExportAgent(agent.id)}
                    className="action-btn"
                    title="Export Agent"
                  >
                    💾
                  </button>
                  <button
                    onClick={() => setShowDeleteConfirm(agent.id)}
                    className="action-btn delete"
                    title="Delete Agent"
                  >
                    🗑️
                  </button>
                </div>
              </div>
            </div>
          ))
        )}
      </div>

      {showDeleteConfirm && (
        <div className="modal-overlay">
          <div className="delete-confirm-modal">
            <h3>Delete Agent</h3>
            <p>
              Are you sure you want to delete this agent? This will permanently remove:
            </p>
            <ul>
              <li>Agent personality and appearance</li>
              <li>All conversation history</li>
              <li>Generated images</li>
              <li>Relationship progress</li>
            </ul>
            <p><strong>This action cannot be undone.</strong></p>
            
            <div className="modal-actions">
              <button
                onClick={() => setShowDeleteConfirm(null)}
                className="cancel-btn"
              >
                Cancel
              </button>
              <button
                onClick={() => handleAgentDelete(showDeleteConfirm)}
                className="delete-btn"
              >
                Delete Permanently
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default AgentManager