import React, { useState, useEffect } from 'react'
import { AgentCreator } from './components/AgentCreator'
import { ChatInterface } from './components/ChatInterface'
import AgentManager from './components/AgentManager'
import SettingsPanel from './components/SettingsPanel'
import { AgentProfile } from './types/agent'
import electronService from './services/electronService'
import './App.css'

interface Agent {
  id: string
  name: string
  personality: string
  avatar?: string
}

type AppView = 'loading' | 'agent-creation' | 'agent-management' | 'chat'

function App() {
  const [currentView, setCurrentView] = useState<AppView>('loading')
  const [agents, setAgents] = useState<AgentProfile[]>([])
  const [selectedAgent, setSelectedAgent] = useState<AgentProfile | null>(null)

  const [showAgentCreator, setShowAgentCreator] = useState(false)
  const [showAgentManager, setShowAgentManager] = useState(false)
  const [showSettings, setShowSettings] = useState(false)

  useEffect(() => {
    // Load agents on startup
    initializeApp()
  }, [])

  const initializeApp = async () => {
    try {
      await loadAgents()
    } catch (error) {
      console.error('Failed to initialize app:', error)
      setCurrentView('agent-creation')
    }
  }

  const loadAgents = async () => {
    try {
      const response = await electronService.get('/api/agents')
      if (response.success && response.data) {
        const agentList = response.data.agents || []
        setAgents(agentList)
        
        if (agentList.length > 0) {
          setSelectedAgent(agentList[0])
          setCurrentView('chat')
        } else {
          // No agents exist, show agent creation
          setCurrentView('agent-creation')
        }
      } else {
        // Failed to load agents, show creation
        setCurrentView('agent-creation')
      }
    } catch (error) {
      console.error('Failed to load agents:', error)
      setCurrentView('agent-creation')
    }
  }

  const handleAgentCreated = async (agent: AgentProfile) => {
    setAgents(prev => [...prev, agent])
    setSelectedAgent(agent)
    setShowAgentCreator(false)
    setCurrentView('chat')
    
    // Show success notification
    await electronService.showNotification(
      'Agent Created',
      `${agent.name} has been created successfully!`
    )
  }

  const handleCancelAgentCreation = () => {
    setShowAgentCreator(false)
    if (agents.length > 0) {
      setCurrentView('chat')
    }
  }

  const startAgentCreation = () => {
    setShowAgentCreator(true)
    setShowAgentManager(false)
    setCurrentView('agent-creation')
  }

  const startAgentManagement = () => {
    setShowAgentManager(true)
    setShowAgentCreator(false)
    setCurrentView('agent-management')
  }

  const handleAgentSelect = (agent: AgentProfile) => {
    setSelectedAgent(agent)
    setShowAgentManager(false)
    setCurrentView('chat')
  }



  // Show loading screen
  if (currentView === 'loading') {
    return (
      <div className="app loading-screen">
        <div className="loading-content">
          <h1>AI Girlfriend Assistant</h1>
          <div className="loading-spinner"></div>
          <p>Loading your AI companions...</p>
        </div>
      </div>
    )
  }

  // Show agent creation workflow
  if (currentView === 'agent-creation' || showAgentCreator) {
    return (
      <div className="app">
        <AgentCreator
          onAgentCreated={handleAgentCreated}
          onCancel={handleCancelAgentCreation}
        />
      </div>
    )
  }

  // Show agent management
  if (currentView === 'agent-management' || showAgentManager) {
    return (
      <div className="app">
        <AgentManager
          onAgentSelect={handleAgentSelect}
          onCreateNew={startAgentCreation}
          currentAgentId={selectedAgent?.id}
        />
      </div>
    )
  }

  // Show settings panel
  if (showSettings) {
    return (
      <div className="app">
        <SettingsPanel onClose={() => setShowSettings(false)} />
      </div>
    )
  }

  // Show main chat interface
  return (
    <div className="app">
      <div className="sidebar">
        <div className="sidebar-header">
          <h3>Your AI Girlfriends</h3>
          <div className="sidebar-actions">
            <button 
              className="btn btn-secondary btn-sm"
              onClick={() => setShowSettings(true)}
              title="Settings"
            >
              ⚙️ Settings
            </button>
            <button 
              className="btn btn-secondary btn-sm"
              onClick={startAgentManagement}
              title="Manage Agents"
            >
              👥 Manage
            </button>
            <button 
              className="btn btn-primary btn-sm"
              onClick={startAgentCreation}
            >
              + Create New
            </button>
          </div>
        </div>
        
        <div className="agent-list">
          {agents.map(agent => (
            <div
              key={agent.id}
              className={`agent-item ${selectedAgent?.id === agent.id ? 'selected' : ''}`}
              onClick={() => setSelectedAgent(agent)}
            >
              <div className="agent-avatar">
                <div className="avatar-placeholder">{agent.name[0]}</div>
              </div>
              <div className="agent-details">
                <div className="agent-name">{agent.name}</div>
                <div className="agent-personality">
                  {agent.personality?.primaryArchetype || 'Custom'}
                </div>
                <div className="agent-status">Online</div>
              </div>
            </div>
          ))}
        </div>
        
        {agents.length === 0 && (
          <div className="no-agents">
            <div className="no-agents-icon">💝</div>
            <h4>No AI Girlfriends Yet</h4>
            <p>Create your first AI companion to get started!</p>
            <button 
              className="btn btn-primary"
              onClick={startAgentCreation}
            >
              Create Your First Agent
            </button>
          </div>
        )}
      </div>

      <div className="main-content">
        {selectedAgent ? (
          <ChatInterface 
            agent={selectedAgent}
            onAgentChange={(updatedAgent) => {
              setAgents(prev => prev.map(a => a.id === updatedAgent.id ? updatedAgent : a))
              setSelectedAgent(updatedAgent)
            }}
          />
        ) : (
          <div className="no-agent-selected">
            <div className="no-agent-icon">💬</div>
            <h3>Select an AI Girlfriend</h3>
            <p>Choose one of your AI companions from the sidebar to start chatting</p>
          </div>
        )}
      </div>
    </div>
  )
}

export default App