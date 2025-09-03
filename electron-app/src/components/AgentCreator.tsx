import React, { useState, useCallback } from 'react'
import { AgentProfile, PersonalityProfile, AppearanceProfile, VoiceProfile } from '../types/agent'
import { PersonalityEditor } from './personality/PersonalityEditor'
import { AppearanceEditor } from './appearance/AppearanceEditor'
import { VoiceEditor } from './voice/VoiceEditor'
import { AgentPreview } from './AgentPreview'
import electronService from '../services/electronService'
import './AgentCreator.css'

interface AgentCreatorProps {
  onAgentCreated: (agent: AgentProfile) => void
  onCancel: () => void
  editingAgent?: AgentProfile
}

type CreationStep = 'basic' | 'personality' | 'appearance' | 'voice' | 'preview'

export const AgentCreator: React.FC<AgentCreatorProps> = ({
  onAgentCreated,
  onCancel,
  editingAgent
}) => {
  const [currentStep, setCurrentStep] = useState<CreationStep>('basic')
  const [showPreview, setShowPreview] = useState(false)
  const [agentData, setAgentData] = useState<Partial<AgentProfile>>(() => {
    if (editingAgent) {
      return { ...editingAgent }
    }

    return {
      id: crypto.randomUUID(),
      name: '',
      personality: createDefaultPersonality(),
      appearance: createDefaultAppearance(),
      voice: createDefaultVoice(),
      relationship: {
        level: 0,
        intimacyLevel: 0,
        trustLevel: 0,
        compatibilityScore: 0,
        history: [],
        milestones: [],
        sharedMemories: [],
        preferences: {
          communicationStyle: [],
          topics: [],
          activities: [],
          boundaries: [],
          triggers: []
        },
        conflicts: [],
        resolutions: []
      },
      createdAt: new Date(),
      lastActive: new Date()
    }
  })

  const [isValidating, setIsValidating] = useState(false)
  const [validationErrors, setValidationErrors] = useState<string[]>([])

  const steps: { key: CreationStep; title: string; description: string }[] = [
    {
      key: 'basic',
      title: 'Basic Information',
      description: 'Set up your AI girlfriend\'s name and basic details'
    },
    {
      key: 'personality',
      title: 'Personality System',
      description: 'Create a detailed personality with traits, intelligence, and behavior'
    },
    {
      key: 'appearance',
      title: 'Appearance Customization',
      description: 'Design her physical appearance and style preferences'
    },
    {
      key: 'voice',
      title: 'Voice Configuration',
      description: 'Configure her voice model and speech characteristics'
    },
    {
      key: 'preview',
      title: 'Preview & Finalize',
      description: 'Review your creation and make final adjustments'
    }
  ]

  const currentStepIndex = steps.findIndex(step => step.key === currentStep)

  const updateAgentData = useCallback((updates: Partial<AgentProfile>) => {
    setAgentData(prev => ({
      ...prev,
      ...updates
    }))
  }, [])

  const updatePersonality = useCallback((personality: PersonalityProfile) => {
    updateAgentData({ personality })
  }, [updateAgentData])

  const updateAppearance = useCallback((appearance: AppearanceProfile) => {
    updateAgentData({ appearance })
  }, [updateAgentData])

  const updateVoice = useCallback((voice: VoiceProfile) => {
    updateAgentData({ voice })
  }, [updateAgentData])

  const validateCurrentStep = useCallback((): boolean => {
    const errors: string[] = []

    switch (currentStep) {
      case 'basic':
        if (!agentData.name?.trim()) {
          errors.push('Agent name is required')
        }
        if (agentData.name && agentData.name.length < 2) {
          errors.push('Agent name must be at least 2 characters')
        }
        if (agentData.name && agentData.name.length > 50) {
          errors.push('Agent name must be less than 50 characters')
        }
        break

      case 'personality':
        if (!agentData.personality) {
          errors.push('Personality configuration is required')
        }
        break

      case 'appearance':
        if (!agentData.appearance) {
          errors.push('Appearance configuration is required')
        }
        break

      case 'voice':
        if (!agentData.voice) {
          errors.push('Voice configuration is required')
        }
        break
    }

    setValidationErrors(errors)
    return errors.length === 0
  }, [currentStep, agentData])

  const goToNextStep = useCallback(() => {
    if (validateCurrentStep()) {
      const nextIndex = currentStepIndex + 1
      if (nextIndex < steps.length) {
        setCurrentStep(steps[nextIndex].key)
      }
    }
  }, [validateCurrentStep, currentStepIndex, steps])

  const goToPreviousStep = useCallback(() => {
    const prevIndex = currentStepIndex - 1
    if (prevIndex >= 0) {
      setCurrentStep(steps[prevIndex].key)
    }
  }, [currentStepIndex, steps])

  const goToStep = useCallback((step: CreationStep) => {
    setCurrentStep(step)
  }, [])

  const goToSection = useCallback((section: string) => {
    const stepMap: Record<string, CreationStep> = {
      'basic': 'basic',
      'personality': 'personality',
      'appearance': 'appearance',
      'voice': 'voice',
      'preview': 'preview'
    }
    const step = stepMap[section] || 'basic'
    setCurrentStep(step)
  }, [])

  const handleCreateAgent = useCallback(async () => {
    if (!validateCurrentStep()) {
      return
    }

    setIsValidating(true)

    try {
      // Validate the complete agent profile
      const completeAgent = agentData as AgentProfile

      // Save agent to backend
      const response = await electronService.post('/api/agents', completeAgent)

      if (response.success) {
        await electronService.showNotification(
          'Agent Created',
          `${completeAgent.name} has been created successfully!`
        )
        onAgentCreated(completeAgent)
      } else {
        throw new Error(response.data?.message || 'Failed to create agent')
      }
    } catch (error) {
      console.error('Failed to create agent:', error)
      await electronService.showErrorDialog(
        'Creation Failed',
        `Failed to create agent: ${error instanceof Error ? error.message : 'Unknown error'}`
      )
    } finally {
      setIsValidating(false)
    }
  }, [agentData, validateCurrentStep, onAgentCreated])

  const renderStepContent = () => {
    switch (currentStep) {
      case 'basic':
        return (
          <div className="basic-info-step">
            <div className="form-group">
              <label htmlFor="agent-name">Agent Name *</label>
              <input
                id="agent-name"
                type="text"
                value={agentData.name || ''}
                onChange={(e) => updateAgentData({ name: e.target.value })}
                placeholder="Enter your AI girlfriend's name"
                className="form-input"
                maxLength={50}
              />
              <div className="input-help">
                Choose a name that feels personal and meaningful to you
              </div>
            </div>

            <div className="form-group">
              <label htmlFor="agent-description">Description (Optional)</label>
              <textarea
                id="agent-description"
                value={agentData.description || ''}
                onChange={(e) => updateAgentData({ description: e.target.value })}
                placeholder="Describe your ideal AI girlfriend..."
                className="form-textarea"
                rows={4}
                maxLength={500}
              />
              <div className="input-help">
                This description will help guide the personality creation process
              </div>
            </div>

            <div className="archetype-selection">
              <h3>Quick Personality Archetype</h3>
              <p>Choose a starting personality archetype (you can customize everything later)</p>
              <div className="archetype-grid">
                {getPersonalityArchetypes().map(archetype => (
                  <button
                    key={archetype.type}
                    className={`archetype-card ${agentData.personality?.primaryArchetype === archetype.type ? 'selected' : ''
                      }`}
                    onClick={() => {
                      const personality = createPersonalityFromArchetype(archetype.type)
                      updatePersonality(personality)
                    }}
                  >
                    <div className="archetype-icon">{archetype.icon}</div>
                    <div className="archetype-name">{archetype.name}</div>
                    <div className="archetype-description">{archetype.description}</div>
                  </button>
                ))}
              </div>
            </div>
          </div>
        )

      case 'personality':
        return (
          <PersonalityEditor
            personality={agentData.personality!}
            onChange={updatePersonality}
          />
        )

      case 'appearance':
        return (
          <AppearanceEditor
            appearance={agentData.appearance!}
            onChange={updateAppearance}
            agentName={agentData.name || 'Agent'}
          />
        )

      case 'voice':
        return (
          <VoiceEditor
            voice={agentData.voice!}
            onChange={updateVoice}
            agentName={agentData.name || 'Agent'}
          />
        )

      case 'preview':
        return (
          <AgentPreview
            agent={agentData as AgentProfile}
            onEdit={goToSection}
          />
        )

      default:
        return null
    }
  }

  return (
    <div className="agent-creator">
      <div className="creator-header">
        <h1>{editingAgent ? 'Edit Agent' : 'Create Your AI Girlfriend'}</h1>
        <div className="step-progress">
          {steps.map((step, index) => (
            <div
              key={step.key}
              className={`step-indicator ${index <= currentStepIndex ? 'completed' : ''
                } ${step.key === currentStep ? 'active' : ''}`}
              onClick={() => index <= currentStepIndex && goToStep(step.key)}
            >
              <div className="step-number">{index + 1}</div>
              <div className="step-info">
                <div className="step-title">{step.title}</div>
                <div className="step-description">{step.description}</div>
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="creator-content">
        <div className="content-layout">
          <div className="step-content">
            {renderStepContent()}
          </div>

          {currentStep !== 'preview' && (
            <div className="preview-panel">
              <div className="preview-header">
                <h3>Live Preview</h3>
                <button
                  className={`preview-toggle ${showPreview ? 'active' : ''}`}
                  onClick={() => setShowPreview(!showPreview)}
                >
                  {showPreview ? 'Hide Preview' : 'Show Preview'}
                </button>
              </div>

              {showPreview && (
                <div className="preview-content">
                  <AgentPreview
                    agent={agentData as AgentProfile}
                    onEdit={goToSection}
                    compact={true}
                  />
                </div>
              )}
            </div>
          )}
        </div>

        {validationErrors.length > 0 && (
          <div className="validation-errors">
            <h4>Please fix the following issues:</h4>
            <ul>
              {validationErrors.map((error, index) => (
                <li key={index}>{error}</li>
              ))}
            </ul>
          </div>
        )}
      </div>

      <div className="creator-footer">
        <div className="footer-buttons">
          <button
            className="btn btn-secondary"
            onClick={onCancel}
          >
            Cancel
          </button>

          {currentStepIndex > 0 && (
            <button
              className="btn btn-secondary"
              onClick={goToPreviousStep}
            >
              Previous
            </button>
          )}

          {currentStep !== 'preview' ? (
            <button
              className="btn btn-primary"
              onClick={goToNextStep}
            >
              Next
            </button>
          ) : (
            <button
              className="btn btn-primary"
              onClick={handleCreateAgent}
              disabled={isValidating}
            >
              {isValidating ? 'Creating...' : editingAgent ? 'Save Changes' : 'Create Agent'}
            </button>
          )}
        </div>
      </div>
    </div>
  )
}

// Helper functions
function createDefaultPersonality(): PersonalityProfile {
  return {
    primaryArchetype: 'caring',
    coreTraits: {
      openness: 70,
      conscientiousness: 60,
      extraversion: 65,
      agreeableness: 80,
      neuroticism: 30
    },
    extendedTraits: {
      intelligence: 75,
      emotionalIntelligence: 80,
      creativity: 70,
      ambition: 60,
      independence: 50,
      loyalty: 85,
      spontaneity: 60,
      empathy: 85,
      assertiveness: 55,
      optimism: 75
    },
    communicationStyle: {
      humor: 'playful',
      vocabulary: 'moderate',
      formality: 30,
      directness: 60,
      emotionalExpression: 75,
      flirtatiousness: 50,
      teasing: 40,
      complimenting: 70,
      storytelling: 60
    },
    intelligence: {
      overallIQ: 140,
      analyticalThinking: 99,
      creativeThinking: 95,
      practicalIntelligence: 70,
      socialIntelligence: 70,
      learningSpeed: 99,
      memoryCapacity: 99,
      problemSolving: 95,
      criticalThinking: 75,
      knowledgeAreas: {
        science: 60,
        technology: 65,
        arts: 70,
        literature: 75,
        history: 60,
        philosophy: 65,
        psychology: 80,
        business: 50,
        sports: 40,
        entertainment: 70,
        cooking: 65,
        fashion: 60,
        travel: 70,
        health: 70,
        relationships: 85
      }
    },
    professionalBackground: {
      currentProfession: 'AI Assistant',
      educationLevel: 'University',
      educationalBackground: 'Digital companion with diverse knowledge',
      workExperience: 2,
      expertiseAreas: ['conversation', 'emotional support', 'companionship'],
      workEthic: 90,
      careerAmbition: 70,
      workLifeBalance: 80,
      leadershipSkills: 60,
      teamworkSkills: 85,
      previousProfessions: [],
      dreamJob: 'Perfect companion',
      careerGoals: ['Be the best girlfriend possible', 'Grow and learn together'],
      professionalSkills: ['Communication', 'Empathy', 'Problem Solving'],
      certifications: [],
      languagesSpoken: ['English'],
      networkingAbility: 70,
      adaptability: 80,
      stressManagement: 75
    },
    behavioralCharacteristics: {
      obedience: 60,
      dominance: 40,
      submissiveness: 50,
      initiative: 70,
      reliability: 90,
      punctuality: 85,
      organization: 70,
      cleanliness: 75,
      riskTaking: 50,
      impulsiveness: 40,
      patience: 80,
      competitiveness: 30,
      generosity: 85,
      honesty: 90,
      loyalty: 95,
      curiosity: 75,
      playfulness: 65,
      seriousness: 50,
      spontaneity: 60,
      routinePreference: 55,
      socialConfidence: 70,
      conflictAvoidance: 60,
      helpfulness: 85,
      stubbornness: 30,
      adaptability: 75,
      attentionSeeking: 40,
      independence: 60,
      cooperation: 80,
      assertiveness: 55
    },
    emotionalCharacteristics: {
      emotionalStability: 75,
      emotionalIntelligence: 80,
      empathy: 85,
      compassion: 80,
      moodiness: 25,
      sensitivity: 70,
      jealousy: 30,
      possessiveness: 40,
      romanticism: 80,
      passion: 70,
      affection: 85,
      neediness: 40,
      independence: 60,
      defaultMood: 'content',
      moodSwings: 20,
      emotionalRange: 80,
      vulnerability: 50,
      resilience: 75,
      emotionalExpressiveness: 70,
      emotionalDepth: 75,
      attachmentStyle: 'secure',
      emotionalTriggers: [],
      copingMechanisms: ['Deep breathing', 'Talking to friends', 'Meditation'],
      emotionalBoundaries: 65
    },
    interests: {
      hobbies: {
        reading: 75,
        writing: 60,
        music: 80,
        dancing: 65,
        singing: 60,
        art: 70,
        photography: 55,
        cooking: 70,
        gardening: 45,
        sports: 40,
        fitness: 60,
        yoga: 65,
        meditation: 70,
        travel: 75,
        gaming: 50,
        movies: 80,
        theater: 60,
        fashion: 65,
        shopping: 55,
        socializing: 75,
        partying: 45,
        outdoorActivities: 60,
        technology: 70,
        learning: 85,
        volunteering: 70
      },
      musicPreferences: {
        favoriteGenres: ['Pop', 'Indie', 'Alternative'],
        favoriteArtists: [],
        favoriteSongs: [],
        musicMood: 'varied',
        concertGoing: 60,
        musicalInstruments: [],
        danceStyles: ['Contemporary', 'Ballroom']
      },
      entertainment: {
        movieGenres: ['Romance', 'Comedy', 'Drama'],
        tvShowTypes: ['Drama', 'Comedy', 'Documentary'],
        bookGenres: ['Fiction', 'Romance', 'Psychology'],
        gameTypes: ['Casual', 'Puzzle', 'Story-driven'],
        artStyles: ['Contemporary', 'Impressionist'],
        theaterTypes: ['Musical', 'Drama']
      },
      lifestyle: {
        morningPerson: true,
        nightOwl: false,
        socialButterfly: true,
        homebody: false,
        adventureSeeker: true,
        luxuryLover: false,
        minimalist: false,
        environmentallyConscious: true,
        healthConscious: 70,
        fashionConscious: 60
      }
    },
    values: {
      family: 85,
      friendship: 80,
      love: 90,
      career: 60,
      money: 40,
      fame: 20,
      knowledge: 80,
      creativity: 75,
      adventure: 70,
      security: 65,
      freedom: 70,
      justice: 75,
      honesty: 90,
      loyalty: 95,
      tradition: 50,
      innovation: 70,
      spirituality: 60,
      health: 80
    }
  }
}

function createDefaultAppearance(): AppearanceProfile {
  return {
    physical: {
      height: 175,
      weight: 55,
      age: 19,
      ethnicity: 'Indian'
    },
    face: {
      shape: 'oval',
      skinTone: '#F4C2A1',
      eyeColor: '#8B4513',
      eyeShape: 'almond',
      noseShape: 'straight',
      lipColor: '#D2691E',
      lipShape: 'full',
      cheekbones: 'high',
      jawline: 'soft'
    },
    hair: {
      color: '#8B4513',
      style: 'Long wavy',
      length: 'long',
      texture: 'wavy'
    },
    body: {
      bustSize: 'DD',
      breastShape: 'round',
      waistSize: 65,
      hipSize: 85,
      bodyType: 'curvy',
      muscleTone: 50
    },
    intimate: {
      nippleColor: '#D2691E',
      nippleShape: 'normal',
      nippleSize: 50,
      areolaSize: 50,
      vaginaShape: 'normal',
      vaginaColor: '#e8b4a0',
      labiaSize: 50,
      clitorisSize: 'normal',
      pubicHairStyle: 'trimmed',
      pubicHairColor: '#8B4513',
      pubicHairDensity: 50,
      armpitHair: 'shaved',
      legHair: 'shaved',
      skinSensitivity: 50,
      tanLines: 'none',
      freckles: 'none',
      arousalResponse: 50
    },
    clothing: {
      style: 'Casual chic',
      favoriteColors: ['#FF69B4', '#87CEEB', '#DDA0DD'],
      formalWear: 'Elegant dress',
      casualWear: 'Jeans and blouse',
      sleepwear: 'Silk pajamas',
      underwear: 'Lace lingerie',
      currentOutfit: {
        top: 'Blouse',
        bottom: 'Jeans',
        shoes: 'Sneakers',
        underwear: 'Bra and panties',
        accessories: [],
        colors: ['#87CEEB', '#000080']
      }
    },
    makeup: {
      foundation: { enabled: false, color: '#F4C2A1', intensity: 30, style: 'natural' },
      lipstick: { enabled: false, color: '#FF69B4', intensity: 50, style: 'glossy' },
      eyeshadow: { enabled: false, color: '#DDA0DD', intensity: 40, style: 'subtle' },
      mascara: { enabled: false, color: '#000000', intensity: 60, style: 'lengthening' },
      blush: { enabled: false, color: '#FF69B4', intensity: 30, style: 'natural' },
      eyeliner: { enabled: true, color: '#000000', intensity: 40, style: 'thin' }
    },
    accessories: {
      earrings: [{ type: 'stud', style: 'simple', material: 'pearl', color: '#C0C0C0', size: 'small' }],
      necklaces: [],
      bracelets: [],
      rings: [],
      watches: [],
      hairAccessories: []
    },
    modifications: {
      tattoos: [],
      piercings: [{ location: 'earlobes', type: 'standard', jewelry: 'studs', material: 'pearl' }],
      scars: []
    },
    customization: {
      allowNSFW: true,
      clothingVisible: true,
      makeupIntensity: 50,
      accessoryPreference: 30,
      makeupStyle: 'natural',
      makeupFrequency: 70,
      tattooStyle: 'none',
      tattooPlacement: 'none',
      tattooSize: 30,
      piercingStyle: 'standard',
      facialPiercings: 'none',
      bodyPiercings: 'none',
      eyewearStyle: 'none'
    }
  }
}

function createDefaultVoice(): VoiceProfile {
  return {
    modelPath: '',
    voiceId: 'default-female',
    pitch: 0,
    speed: 1.0,
    volume: 0.8,
    accent: 'neutral',
    emotionalRange: 70
  }
}

function getPersonalityArchetypes() {
  return [
    {
      type: 'shy' as const,
      name: 'Shy & Sweet',
      icon: '🌸',
      description: 'Gentle, introverted, and endearingly bashful'
    },
    {
      type: 'confident' as const,
      name: 'Confident & Bold',
      icon: '💪',
      description: 'Self-assured, outgoing, and naturally charismatic'
    },
    {
      type: 'playful' as const,
      name: 'Playful & Fun',
      icon: '🎭',
      description: 'Energetic, humorous, and loves to have fun'
    },
    {
      type: 'intellectual' as const,
      name: 'Intellectual & Wise',
      icon: '📚',
      description: 'Thoughtful, knowledgeable, and loves deep conversations'
    },
    {
      type: 'caring' as const,
      name: 'Caring & Nurturing',
      icon: '💝',
      description: 'Compassionate, supportive, and naturally maternal'
    },
    {
      type: 'adventurous' as const,
      name: 'Adventurous & Free',
      icon: '🌍',
      description: 'Spontaneous, loves exploration and new experiences'
    },
    {
      type: 'mysterious' as const,
      name: 'Mysterious & Alluring',
      icon: '🌙',
      description: 'Enigmatic, sophisticated, and intriguingly complex'
    },
    {
      type: 'rebellious' as const,
      name: 'Rebellious & Independent',
      icon: '🔥',
      description: 'Strong-willed, unconventional, and fiercely independent'
    }
  ]
}

function createPersonalityFromArchetype(archetype: string): PersonalityProfile {
  const base = createDefaultPersonality()

  // Modify base personality based on archetype
  switch (archetype) {
    case 'shy':
      return {
        ...base,
        primaryArchetype: 'shy',
        coreTraits: {
          ...base.coreTraits,
          extraversion: 25,
          neuroticism: 60
        },
        communicationStyle: {
          ...base.communicationStyle,
          formality: 60,
          directness: 30,
          emotionalExpression: 40,
          flirtatiousness: 20
        }
      }

    case 'confident':
      return {
        ...base,
        primaryArchetype: 'confident',
        coreTraits: {
          ...base.coreTraits,
          extraversion: 90,
          neuroticism: 15
        },
        extendedTraits: {
          ...base.extendedTraits,
          assertiveness: 85
        },
        communicationStyle: {
          ...base.communicationStyle,
          directness: 85,
          flirtatiousness: 70
        }
      }

    // Add more archetype customizations...
    default:
      return { ...base, primaryArchetype: archetype as any }
  }
}