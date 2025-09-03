import React, { useState } from 'react'
import './SettingsPanel.css'

interface SettingsPanelProps {
  onClose: () => void
}

const SettingsPanel: React.FC<SettingsPanelProps> = ({ onClose }) => {
  const [activeSection, setActiveSection] = useState<string>('general')

  const sections = [
    { key: 'general', title: 'General', icon: '⚙️' },
    { key: 'privacy', title: 'Privacy', icon: '🔒' },
    { key: 'models', title: 'AI Models', icon: '🤖' },
    { key: 'interface', title: 'Interface', icon: '🎨' },
  ]

  return (
    <div className="settings-panel">
      <div className="settings-header">
        <h2>Settings</h2>
        <button onClick={onClose} className="close-btn">×</button>
      </div>

      <div className="settings-content">
        <div className="settings-sidebar">
          {sections.map(section => (
            <button
              key={section.key}
              className={`section-btn ${activeSection === section.key ? 'active' : ''}`}
              onClick={() => setActiveSection(section.key)}
            >
              <span className="section-icon">{section.icon}</span>
              <span className="section-title">{section.title}</span>
            </button>
          ))}
        </div>

        <div className="settings-main">
          {activeSection === 'general' && (
            <div className="settings-section">
              <h3>General Settings</h3>
              <div className="setting-group">
                <label className="setting-label">
                  <input type="checkbox" defaultChecked />
                  <span>Enable notifications</span>
                </label>
              </div>
              <div className="setting-group">
                <label className="setting-label">
                  <input type="checkbox" defaultChecked />
                  <span>Auto-save conversations</span>
                </label>
              </div>
            </div>
          )}

          {activeSection === 'privacy' && (
            <div className="settings-section">
              <h3>Privacy & Security</h3>
              <div className="setting-group">
                <label className="setting-label">
                  <input type="checkbox" defaultChecked />
                  <span>Enable data encryption</span>
                </label>
              </div>
              <div className="setting-group">
                <label className="setting-label">
                  <input type="checkbox" defaultChecked />
                  <span>Local storage only</span>
                </label>
              </div>
            </div>
          )}

          {activeSection === 'models' && (
            <div className="settings-section">
              <h3>AI Models</h3>
              <div className="setting-group">
                <label>Language Model:</label>
                <select defaultValue="default">
                  <option value="default">Default Model</option>
                  <option value="gpt-3.5">GPT-3.5</option>
                  <option value="llama-2">Llama 2</option>
                </select>
              </div>
              <div className="setting-group">
                <label>Image Model:</label>
                <select defaultValue="stable-diffusion">
                  <option value="stable-diffusion">Stable Diffusion</option>
                  <option value="dalle">DALL-E</option>
                </select>
              </div>
            </div>
          )}

          {activeSection === 'interface' && (
            <div className="settings-section">
              <h3>Interface</h3>
              <div className="setting-group">
                <label>Theme:</label>
                <select defaultValue="dark">
                  <option value="light">Light</option>
                  <option value="dark">Dark</option>
                  <option value="auto">Auto</option>
                </select>
              </div>
              <div className="setting-group">
                <label className="setting-label">
                  <input type="checkbox" defaultChecked />
                  <span>Show avatar by default</span>
                </label>
              </div>
            </div>
          )}
        </div>
      </div>

      <div className="settings-footer">
        <button onClick={onClose} className="cancel-btn">
          Cancel
        </button>
        <button className="save-btn">
          Save Settings
        </button>
      </div>
    </div>
  )
}

export default SettingsPanel