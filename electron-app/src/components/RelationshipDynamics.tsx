import React, { useState, useEffect } from 'react'
import { AgentProfile } from '../types/agent'
import './RelationshipDynamics.css'

interface RelationshipEvent {
  id: string
  type: 'positive' | 'negative' | 'milestone' | 'conflict' | 'intimate'
  title: string
  description: string
  timestamp: Date
  impact: {
    trust: number
    intimacy: number
    compatibility: number
    mood: number
  }
  personalityChanges?: {
    trait: string
    oldValue: number
    newValue: number
  }[]
}

interface RelationshipStats {
  trust: number
  intimacy: number
  compatibility: number
  sharedExperiences: number
  conflictsResolved: number
  daysTogether: number
  conversationCount: number
  favoriteTopics: string[]
  relationshipStage: string
  moodHistory: { date: Date; mood: number }[]
}

interface PersonalityEvolution {
  trait: string
  originalValue: number
  currentValue: number
  changeHistory: {
    date: Date
    oldValue: number
    newValue: number
    reason: string
  }[]
}

interface RelationshipDynamicsProps {
  agentId: string
  agentProfile: AgentProfile
  onPersonalityUpdate: (updates: Partial<AgentProfile>) => void
}

const RelationshipDynamics: React.FC<RelationshipDynamicsProps> = ({
  agentId,
  agentProfile,
  onPersonalityUpdate
}) => {
  const [relationshipStats, setRelationshipStats] = useState<RelationshipStats | null>(null)
  const [recentEvents, setRecentEvents] = useState<RelationshipEvent[]>([])
  const [personalityEvolution, setPersonalityEvolution] = useState<PersonalityEvolution[]>([])
  const [selectedTimeframe, setSelectedTimeframe] = useState<'week' | 'month' | 'all'>('month')
  const [showEvolutionDetails, setShowEvolutionDetails] = useState(false)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadRelationshipData()
  }, [agentId, selectedTimeframe])

  const loadRelationshipData = async () => {
    try {
      setLoading(true)
      
      // Load relationship statistics
      const statsResponse = await fetch(`http://localhost:8000/api/relationship/${agentId}/stats`)
      const stats = await statsResponse.json()
      setRelationshipStats({
        ...stats,
        moodHistory: stats.moodHistory.map((entry: any) => ({
          ...entry,
          date: new Date(entry.date)
        }))
      })

      // Load recent events
      const eventsResponse = await fetch(`http://localhost:8000/api/relationship/${agentId}/events?timeframe=${selectedTimeframe}`)
      const events = await eventsResponse.json()
      setRecentEvents(events.map((event: any) => ({
        ...event,
        timestamp: new Date(event.timestamp)
      })))

      // Load personality evolution data
      const evolutionResponse = await fetch(`http://localhost:8000/api/relationship/${agentId}/personality-evolution`)
      const evolution = await evolutionResponse.json()
      setPersonalityEvolution(evolution.map((trait: any) => ({
        ...trait,
        changeHistory: trait.changeHistory.map((change: any) => ({
          ...change,
          date: new Date(change.date)
        }))
      })))

    } catch (error) {
      console.error('Failed to load relationship data:', error)
    } finally {
      setLoading(false)
    }
  }

  const triggerPersonalityEvolution = async (conversationContext: string) => {
    try {
      const response = await fetch(`http://localhost:8000/api/relationship/${agentId}/evolve-personality`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          conversationContext,
          currentPersonality: agentProfile.personality,
          relationshipStats
        })
      })

      const evolution = await response.json()
      
      if (evolution.changes && evolution.changes.length > 0) {
        // Apply personality changes
        const personalityUpdates = evolution.changes.reduce((acc: any, change: any) => {
          acc[change.trait] = change.newValue
          return acc
        }, {})

        onPersonalityUpdate({
          personality: {
            ...agentProfile.personality,
            ...personalityUpdates
          }
        })

        // Reload data to show changes
        await loadRelationshipData()
      }
    } catch (error) {
      console.error('Failed to trigger personality evolution:', error)
    }
  }

  const recordRelationshipEvent = async (eventData: Omit<RelationshipEvent, 'id' | 'timestamp'>) => {
    try {
      const response = await fetch(`http://localhost:8000/api/relationship/${agentId}/events`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ...eventData,
          timestamp: new Date().toISOString()
        })
      })

      if (response.ok) {
        await loadRelationshipData()
      }
    } catch (error) {
      console.error('Failed to record relationship event:', error)
    }
  }

  const resetPersonalityTrait = async (trait: string) => {
    if (!confirm(`Are you sure you want to reset ${trait} to its original value?`)) return

    try {
      const evolution = personalityEvolution.find(e => e.trait === trait)
      if (!evolution) return

      const response = await fetch(`http://localhost:8000/api/relationship/${agentId}/reset-trait`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          trait,
          originalValue: evolution.originalValue
        })
      })

      if (response.ok) {
        onPersonalityUpdate({
          personality: {
            ...agentProfile.personality,
            [trait]: evolution.originalValue
          }
        })
        await loadRelationshipData()
      }
    } catch (error) {
      console.error('Failed to reset personality trait:', error)
    }
  }

  const getRelationshipStageInfo = (stage: string) => {
    const stages = {
      'stranger': { color: '#888', description: 'Just getting to know each other' },
      'acquaintance': { color: '#3b82f6', description: 'Building initial connection' },
      'friend': { color: '#22c55e', description: 'Comfortable and trusting' },
      'close-friend': { color: '#f59e0b', description: 'Deep emotional bond' },
      'intimate': { color: '#ef4444', description: 'Deeply intimate relationship' },
      'soulmate': { color: '#8b5cf6', description: 'Perfect compatibility and understanding' }
    }
    return stages[stage as keyof typeof stages] || stages.stranger
  }

  const formatStatValue = (value: number): string => {
    return `${Math.round(value)}%`
  }

  const getEventIcon = (type: string): string => {
    const icons = {
      'positive': '😊',
      'negative': '😔',
      'milestone': '🎉',
      'conflict': '⚡',
      'intimate': '💕'
    }
    return icons[type as keyof typeof icons] || '📝'
  }

  const getPersonalityChangeColor = (change: number): string => {
    if (change > 0) return '#22c55e'
    if (change < 0) return '#ef4444'
    return '#888'
  }

  if (loading) {
    return (
      <div className="relationship-dynamics loading">
        <div className="loading-spinner"></div>
        <p>Loading relationship data...</p>
      </div>
    )
  }

  if (!relationshipStats) {
    return (
      <div className="relationship-dynamics error">
        <p>Failed to load relationship data</p>
        <button onClick={loadRelationshipData}>Retry</button>
      </div>
    )
  }

  const stageInfo = getRelationshipStageInfo(relationshipStats.relationshipStage)

  return (
    <div className="relationship-dynamics">
      <div className="relationship-header">
        <h2>Relationship Dynamics</h2>
        <div className="timeframe-selector">
          <button
            className={selectedTimeframe === 'week' ? 'active' : ''}
            onClick={() => setSelectedTimeframe('week')}
          >
            Week
          </button>
          <button
            className={selectedTimeframe === 'month' ? 'active' : ''}
            onClick={() => setSelectedTimeframe('month')}
          >
            Month
          </button>
          <button
            className={selectedTimeframe === 'all' ? 'active' : ''}
            onClick={() => setSelectedTimeframe('all')}
          >
            All Time
          </button>
        </div>
      </div>

      <div className="relationship-overview">
        <div className="relationship-stage">
          <h3>Relationship Stage</h3>
          <div className="stage-indicator">
            <div 
              className="stage-badge"
              style={{ backgroundColor: stageInfo.color }}
            >
              {relationshipStats.relationshipStage.replace('-', ' ').toUpperCase()}
            </div>
            <p className="stage-description">{stageInfo.description}</p>
          </div>
        </div>

        <div className="relationship-stats-grid">
          <div className="stat-card">
            <h4>Trust</h4>
            <div className="stat-bar">
              <div 
                className="stat-fill trust"
                style={{ width: `${relationshipStats.trust}%` }}
              />
            </div>
            <span className="stat-value">{formatStatValue(relationshipStats.trust)}</span>
          </div>

          <div className="stat-card">
            <h4>Intimacy</h4>
            <div className="stat-bar">
              <div 
                className="stat-fill intimacy"
                style={{ width: `${relationshipStats.intimacy}%` }}
              />
            </div>
            <span className="stat-value">{formatStatValue(relationshipStats.intimacy)}</span>
          </div>

          <div className="stat-card">
            <h4>Compatibility</h4>
            <div className="stat-bar">
              <div 
                className="stat-fill compatibility"
                style={{ width: `${relationshipStats.compatibility}%` }}
              />
            </div>
            <span className="stat-value">{formatStatValue(relationshipStats.compatibility)}</span>
          </div>

          <div className="stat-card">
            <h4>Shared Experiences</h4>
            <div className="stat-number">{relationshipStats.sharedExperiences}</div>
          </div>

          <div className="stat-card">
            <h4>Days Together</h4>
            <div className="stat-number">{relationshipStats.daysTogether}</div>
          </div>

          <div className="stat-card">
            <h4>Conversations</h4>
            <div className="stat-number">{relationshipStats.conversationCount}</div>
          </div>
        </div>
      </div>

      <div className="personality-evolution-section">
        <div className="section-header">
          <h3>Personality Evolution</h3>
          <button
            onClick={() => setShowEvolutionDetails(!showEvolutionDetails)}
            className="toggle-details"
          >
            {showEvolutionDetails ? 'Hide Details' : 'Show Details'}
          </button>
        </div>

        <div className="evolution-summary">
          {personalityEvolution.length === 0 ? (
            <p className="no-evolution">No personality changes yet. Keep interacting to see evolution!</p>
          ) : (
            <div className="evolution-grid">
              {personalityEvolution.map(evolution => {
                const totalChange = evolution.currentValue - evolution.originalValue
                const changePercent = ((totalChange / evolution.originalValue) * 100)
                
                return (
                  <div key={evolution.trait} className="evolution-card">
                    <div className="evolution-header">
                      <h4>{evolution.trait}</h4>
                      <div 
                        className="change-indicator"
                        style={{ color: getPersonalityChangeColor(totalChange) }}
                      >
                        {totalChange > 0 ? '+' : ''}{totalChange.toFixed(1)}
                        <span className="change-percent">
                          ({changePercent > 0 ? '+' : ''}{changePercent.toFixed(1)}%)
                        </span>
                      </div>
                    </div>
                    
                    <div className="evolution-progress">
                      <div className="progress-track">
                        <div 
                          className="original-marker"
                          style={{ left: `${evolution.originalValue}%` }}
                          title={`Original: ${evolution.originalValue}`}
                        />
                        <div 
                          className="current-marker"
                          style={{ left: `${evolution.currentValue}%` }}
                          title={`Current: ${evolution.currentValue}`}
                        />
                      </div>
                    </div>

                    <div className="evolution-actions">
                      <button
                        onClick={() => resetPersonalityTrait(evolution.trait)}
                        className="reset-btn"
                        disabled={Math.abs(totalChange) < 0.1}
                      >
                        Reset
                      </button>
                    </div>

                    {showEvolutionDetails && (
                      <div className="evolution-history">
                        <h5>Change History</h5>
                        <div className="history-list">
                          {evolution.changeHistory.slice(-3).map((change, index) => (
                            <div key={index} className="history-item">
                              <div className="history-date">
                                {change.date.toLocaleDateString()}
                              </div>
                              <div className="history-change">
                                {change.oldValue.toFixed(1)} → {change.newValue.toFixed(1)}
                              </div>
                              <div className="history-reason">
                                {change.reason}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                )
              })}
            </div>
          )}
        </div>
      </div>

      <div className="recent-events-section">
        <h3>Recent Relationship Events</h3>
        <div className="events-list">
          {recentEvents.length === 0 ? (
            <p className="no-events">No recent events</p>
          ) : (
            recentEvents.map(event => (
              <div key={event.id} className={`event-card ${event.type}`}>
                <div className="event-icon">{getEventIcon(event.type)}</div>
                <div className="event-content">
                  <div className="event-header">
                    <h4>{event.title}</h4>
                    <span className="event-date">
                      {event.timestamp.toLocaleDateString()}
                    </span>
                  </div>
                  <p className="event-description">{event.description}</p>
                  
                  {(event.impact.trust !== 0 || event.impact.intimacy !== 0 || 
                    event.impact.compatibility !== 0 || event.impact.mood !== 0) && (
                    <div className="event-impact">
                      <span className="impact-label">Impact:</span>
                      {event.impact.trust !== 0 && (
                        <span className={`impact-value ${event.impact.trust > 0 ? 'positive' : 'negative'}`}>
                          Trust {event.impact.trust > 0 ? '+' : ''}{event.impact.trust}
                        </span>
                      )}
                      {event.impact.intimacy !== 0 && (
                        <span className={`impact-value ${event.impact.intimacy > 0 ? 'positive' : 'negative'}`}>
                          Intimacy {event.impact.intimacy > 0 ? '+' : ''}{event.impact.intimacy}
                        </span>
                      )}
                      {event.impact.compatibility !== 0 && (
                        <span className={`impact-value ${event.impact.compatibility > 0 ? 'positive' : 'negative'}`}>
                          Compatibility {event.impact.compatibility > 0 ? '+' : ''}{event.impact.compatibility}
                        </span>
                      )}
                    </div>
                  )}

                  {event.personalityChanges && event.personalityChanges.length > 0 && (
                    <div className="personality-changes">
                      <span className="changes-label">Personality Changes:</span>
                      {event.personalityChanges.map((change, index) => (
                        <span key={index} className="personality-change">
                          {change.trait}: {change.oldValue} → {change.newValue}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      <div className="relationship-actions">
        <button
          onClick={() => triggerPersonalityEvolution('Recent positive interactions')}
          className="evolution-btn"
        >
          Trigger Personality Evolution
        </button>
        <button
          onClick={() => recordRelationshipEvent({
            type: 'milestone',
            title: 'Special Moment',
            description: 'A memorable moment in our relationship',
            impact: { trust: 5, intimacy: 3, compatibility: 2, mood: 10 }
          })}
          className="milestone-btn"
        >
          Record Milestone
        </button>
      </div>
    </div>
  )
}

export default RelationshipDynamics