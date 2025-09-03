import React from 'react'
import { AgentProfile } from '../types/agent'
import { VisualPreview } from './VisualPreview'
import './AgentPreview.css'

interface AgentPreviewProps {
  agent: AgentProfile
  onEdit: (section: string) => void
  compact?: boolean
}

export const AgentPreview: React.FC<AgentPreviewProps> = ({
  agent,
  onEdit,
  compact = false
}) => {
  const getPersonalityDescription = () => {
    const traits = []
    
    if (agent.personality.primaryArchetype) {
      traits.push(agent.personality.primaryArchetype)
    }
    
    // Add some key traits based on values
    if (agent.personality.coreTraits.extraversion > 70) {
      traits.push('outgoing')
    } else if (agent.personality.coreTraits.extraversion < 30) {
      traits.push('introverted')
    }
    
    if (agent.personality.coreTraits.agreeableness > 70) {
      traits.push('caring')
    }
    
    if (agent.personality.coreTraits.openness > 70) {
      traits.push('creative')
    }
    
    return traits.join(', ')
  }

  const getAppearanceDescription = () => {
    const { physical, hair, body } = agent.appearance
    return `${physical.age} years old, ${physical.height}cm tall, ${hair.length} ${hair.color} hair, ${body.bodyType} build`
  }

  return (
    <div className={`agent-preview ${compact ? 'compact' : ''}`}>
      {!compact && (
        <div className="preview-header">
          <h2>Preview Your AI Girlfriend</h2>
          <p>Review {agent.name}'s profile and make any final adjustments</p>
        </div>
      )}

      <div className="preview-content">
        <div className="preview-card main-card">
          <div className="agent-visual-preview">
            <VisualPreview
              appearance={agent.appearance}
              agentName={agent.name}
              nsfw={true}
              compact={compact}
            />
          </div>
          
          <div className="agent-info">
            <h3>{agent.name}</h3>
            <p className="agent-tagline">{getPersonalityDescription()}</p>
            <p className="agent-description">{getAppearanceDescription()}</p>
          </div>
        </div>

        <div className="preview-sections">
          <div className="preview-section">
            <div className="section-header">
              <h4>🎭 Personality</h4>
              <button 
                className="btn btn-secondary btn-sm"
                onClick={() => onEdit('personality')}
              >
                Edit
              </button>
            </div>
            <div className="section-content">
              <div className="trait-summary">
                <div className="trait-item">
                  <span className="trait-label">Primary Type:</span>
                  <span className="trait-value">{agent.personality.primaryArchetype}</span>
                </div>
                <div className="trait-item">
                  <span className="trait-label">Communication:</span>
                  <span className="trait-value">{agent.personality.communicationStyle.humor} humor, {agent.personality.communicationStyle.vocabulary} vocabulary</span>
                </div>
                <div className="trait-item">
                  <span className="trait-label">Intelligence:</span>
                  <span className="trait-value">IQ {agent.personality.intelligence.overallIQ}</span>
                </div>
              </div>
            </div>
          </div>

          <div className="preview-section">
            <div className="section-header">
              <h4>👤 Appearance</h4>
              <button 
                className="btn btn-secondary btn-sm"
                onClick={() => onEdit('appearance')}
              >
                Edit
              </button>
            </div>
            <div className="section-content">
              <div className="appearance-summary">
                <div className="appearance-item">
                  <span className="label">Physical:</span>
                  <span className="value">{agent.appearance.physical.age}y, {agent.appearance.physical.height}cm, {agent.appearance.physical.ethnicity}</span>
                </div>
                <div className="appearance-item">
                  <span className="label">Hair:</span>
                  <span className="value">{agent.appearance.hair.length} {agent.appearance.hair.texture} hair</span>
                </div>
                <div className="appearance-item">
                  <span className="label">Body:</span>
                  <span className="value">{agent.appearance.body.bodyType}, {agent.appearance.body.bustSize} cup</span>
                </div>
              </div>
            </div>
          </div>

          <div className="preview-section">
            <div className="section-header">
              <h4>🎤 Voice</h4>
              <button 
                className="btn btn-secondary btn-sm"
                onClick={() => onEdit('voice')}
              >
                Edit
              </button>
            </div>
            <div className="section-content">
              <div className="voice-summary">
                <div className="voice-item">
                  <span className="label">Model:</span>
                  <span className="value">{agent.voice.voiceId}</span>
                </div>
                <div className="voice-item">
                  <span className="label">Style:</span>
                  <span className="value">{agent.voice.accent} accent, {agent.voice.speed}x speed</span>
                </div>
                <div className="voice-item">
                  <span className="label">Expression:</span>
                  <span className="value">{agent.voice.emotionalRange}% emotional range</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div className="preview-stats">
          <h4>Personality Breakdown</h4>
          <div className="stats-grid">
            <div className="stat-item">
              <div className="stat-label">Openness</div>
              <div className="stat-bar">
                <div 
                  className="stat-fill" 
                  style={{ width: `${agent.personality.coreTraits.openness}%` }}
                ></div>
              </div>
              <div className="stat-value">{agent.personality.coreTraits.openness}</div>
            </div>
            
            <div className="stat-item">
              <div className="stat-label">Extraversion</div>
              <div className="stat-bar">
                <div 
                  className="stat-fill" 
                  style={{ width: `${agent.personality.coreTraits.extraversion}%` }}
                ></div>
              </div>
              <div className="stat-value">{agent.personality.coreTraits.extraversion}</div>
            </div>
            
            <div className="stat-item">
              <div className="stat-label">Agreeableness</div>
              <div className="stat-bar">
                <div 
                  className="stat-fill" 
                  style={{ width: `${agent.personality.coreTraits.agreeableness}%` }}
                ></div>
              </div>
              <div className="stat-value">{agent.personality.coreTraits.agreeableness}</div>
            </div>
            
            <div className="stat-item">
              <div className="stat-label">Emotional Stability</div>
              <div className="stat-bar">
                <div 
                  className="stat-fill" 
                  style={{ width: `${100 - agent.personality.coreTraits.neuroticism}%` }}
                ></div>
              </div>
              <div className="stat-value">{100 - agent.personality.coreTraits.neuroticism}</div>
            </div>
          </div>
        </div>

        <div className="preview-sample">
          <h4>Sample Conversation</h4>
          <div className="sample-chat">
            <div className="sample-message user">
              <div className="message-content">Hi there! What's your name?</div>
            </div>
            <div className="sample-message assistant">
              <div className="message-avatar">
                <div className="avatar-placeholder">{agent.name[0]}</div>
              </div>
              <div className="message-content">
                Hi! I'm {agent.name}! {
                  agent.personality.coreTraits.extraversion > 70 
                    ? "I'm so excited to meet you! I love meeting new people and having great conversations. What would you like to talk about?" 
                    : agent.personality.coreTraits.extraversion < 30
                    ? "Nice to meet you... I'm a bit shy, but I'd love to get to know you better. What brings you here today?"
                    : "It's nice to meet you! I'm looking forward to our conversation. How are you doing today?"
                }
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}