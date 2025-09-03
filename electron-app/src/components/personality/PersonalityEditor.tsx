import React, { useState, useCallback } from 'react'
import { PersonalityProfile, PersonalityArchetype, HumorType, VocabularyLevel, MoodType } from '../../types/agent'
import { SliderInput } from '../common/SliderInput'
import { SelectInput } from '../common/SelectInput'
import { MultiSelectInput } from '../common/MultiSelectInput'
import './PersonalityEditor.css'

interface PersonalityEditorProps {
  personality: PersonalityProfile
  onChange: (personality: PersonalityProfile) => void
}

type PersonalitySection = 
  | 'archetypes' 
  | 'core-traits' 
  | 'extended-traits' 
  | 'communication' 
  | 'intelligence' 
  | 'professional-background' 
  | 'behavioral-characteristics' 
  | 'emotional-characteristics' 
  | 'interests' 
  | 'values'

export const PersonalityEditor: React.FC<PersonalityEditorProps> = ({
  personality,
  onChange
}) => {
  const [activeSection, setActiveSection] = useState<PersonalitySection>('archetypes')
  const [searchTerm, setSearchTerm] = useState('')

  const updatePersonality = useCallback((updates: Partial<PersonalityProfile>) => {
    onChange({
      ...personality,
      ...updates
    })
  }, [personality, onChange])

  const updateNestedField = useCallback((
    section: keyof PersonalityProfile,
    field: string,
    value: any
  ) => {
    updatePersonality({
      [section]: {
        ...(personality[section] as any),
        [field]: value
      }
    })
  }, [personality, updatePersonality])

  const sections = [
    { key: 'archetypes', title: 'Personality Archetypes', icon: '🎭' },
    { key: 'core-traits', title: 'Big Five Traits', icon: '🧠' },
    { key: 'extended-traits', title: 'Extended Traits', icon: '✨' },
    { key: 'communication', title: 'Communication Style', icon: '💬' },
    { key: 'intelligence', title: 'Intelligence & Knowledge', icon: '🎓' },
    { key: 'professional-background', title: 'Professional Background', icon: '💼' },
    { key: 'behavioral-characteristics', title: 'Behavioral Characteristics', icon: '🎯' },
    { key: 'emotional-characteristics', title: 'Emotional Characteristics', icon: '❤️' },
    { key: 'interests', title: 'Interests & Hobbies', icon: '🎨' },
    { key: 'values', title: 'Values & Beliefs', icon: '⭐' }
  ]

  const renderArchetypesSection = () => (
    <div className="personality-section">
      <h3>Personality Archetypes</h3>
      <p>Choose primary and secondary personality archetypes that define her core character</p>
      
      <div className="archetype-selection">
        <div className="form-group">
          <label>Primary Archetype *</label>
          <SelectInput
            value={personality.primaryArchetype}
            onChange={(value) => updatePersonality({ primaryArchetype: value as PersonalityArchetype })}
            options={getArchetypeOptions()}
          />
        </div>

        <div className="form-group">
          <label>Secondary Archetype (Optional)</label>
          <SelectInput
            value={personality.secondaryArchetype || ''}
            onChange={(value) => updatePersonality({ 
              secondaryArchetype: value ? value as PersonalityArchetype : undefined 
            })}
            options={[{ value: '', label: 'None' }, ...getArchetypeOptions()]}
          />
        </div>

        <div className="form-group">
          <label>Tertiary Archetype (Optional)</label>
          <SelectInput
            value={personality.tertiaryArchetype || ''}
            onChange={(value) => updatePersonality({ 
              tertiaryArchetype: value ? value as PersonalityArchetype : undefined 
            })}
            options={[{ value: '', label: 'None' }, ...getArchetypeOptions()]}
          />
        </div>
      </div>

      <div className="archetype-descriptions">
        <h4>Archetype Descriptions</h4>
        {getArchetypeDescriptions().map(arch => (
          <div key={arch.type} className="archetype-description">
            <strong>{arch.name}:</strong> {arch.description}
          </div>
        ))}
      </div>
    </div>
  )

  const renderCoreTraitsSection = () => (
    <div className="personality-section">
      <h3>Big Five Personality Traits</h3>
      <p>The fundamental dimensions of personality psychology (0-100 scale)</p>
      
      <div className="traits-grid">
        <div className="trait-group">
          <SliderInput
            label="Openness to Experience"
            value={personality.coreTraits.openness}
            onChange={(value) => updateNestedField('coreTraits', 'openness', value)}
            min={0}
            max={100}
            description="Creativity, curiosity, and openness to new experiences"
          />
        </div>

        <div className="trait-group">
          <SliderInput
            label="Conscientiousness"
            value={personality.coreTraits.conscientiousness}
            onChange={(value) => updateNestedField('coreTraits', 'conscientiousness', value)}
            min={0}
            max={100}
            description="Organization, discipline, and goal-oriented behavior"
          />
        </div>

        <div className="trait-group">
          <SliderInput
            label="Extraversion"
            value={personality.coreTraits.extraversion}
            onChange={(value) => updateNestedField('coreTraits', 'extraversion', value)}
            min={0}
            max={100}
            description="Social energy, assertiveness, and talkativeness"
          />
        </div>

        <div className="trait-group">
          <SliderInput
            label="Agreeableness"
            value={personality.coreTraits.agreeableness}
            onChange={(value) => updateNestedField('coreTraits', 'agreeableness', value)}
            min={0}
            max={100}
            description="Compassion, cooperation, and trust in others"
          />
        </div>

        <div className="trait-group">
          <SliderInput
            label="Neuroticism"
            value={personality.coreTraits.neuroticism}
            onChange={(value) => updateNestedField('coreTraits', 'neuroticism', value)}
            min={0}
            max={100}
            description="Emotional instability, anxiety, and moodiness"
          />
        </div>
      </div>
    </div>
  )

  const renderExtendedTraitsSection = () => (
    <div className="personality-section">
      <h3>Extended Personality Dimensions</h3>
      <p>Additional personality characteristics that define her unique character</p>
      
      <div className="traits-grid">
        {Object.entries(personality.extendedTraits).map(([key, value]) => (
          <div key={key} className="trait-group">
            <SliderInput
              label={formatTraitName(key)}
              value={value}
              onChange={(newValue) => updateNestedField('extendedTraits', key, newValue)}
              min={0}
              max={100}
              description={getTraitDescription(key)}
            />
          </div>
        ))}
      </div>
    </div>
  )

  const renderCommunicationSection = () => (
    <div className="personality-section">
      <h3>Communication Style</h3>
      <p>How she expresses herself and interacts in conversations</p>
      
      <div className="communication-grid">
        <div className="form-group">
          <label>Humor Type</label>
          <SelectInput
            value={personality.communicationStyle.humor}
            onChange={(value) => updateNestedField('communicationStyle', 'humor', value as HumorType)}
            options={getHumorOptions()}
          />
        </div>

        <div className="form-group">
          <label>Vocabulary Level</label>
          <SelectInput
            value={personality.communicationStyle.vocabulary}
            onChange={(value) => updateNestedField('communicationStyle', 'vocabulary', value as VocabularyLevel)}
            options={getVocabularyOptions()}
          />
        </div>

        <div className="trait-group">
          <SliderInput
            label="Formality"
            value={personality.communicationStyle.formality}
            onChange={(value) => updateNestedField('communicationStyle', 'formality', value)}
            min={0}
            max={100}
            description="How formal vs casual her speech is"
          />
        </div>

        <div className="trait-group">
          <SliderInput
            label="Directness"
            value={personality.communicationStyle.directness}
            onChange={(value) => updateNestedField('communicationStyle', 'directness', value)}
            min={0}
            max={100}
            description="How direct vs indirect her communication is"
          />
        </div>

        <div className="trait-group">
          <SliderInput
            label="Emotional Expression"
            value={personality.communicationStyle.emotionalExpression}
            onChange={(value) => updateNestedField('communicationStyle', 'emotionalExpression', value)}
            min={0}
            max={100}
            description="How openly she expresses emotions"
          />
        </div>

        <div className="trait-group">
          <SliderInput
            label="Flirtatiousness"
            value={personality.communicationStyle.flirtatiousness}
            onChange={(value) => updateNestedField('communicationStyle', 'flirtatiousness', value)}
            min={0}
            max={100}
            description="How flirty and romantic her communication is"
          />
        </div>

        <div className="trait-group">
          <SliderInput
            label="Teasing"
            value={personality.communicationStyle.teasing}
            onChange={(value) => updateNestedField('communicationStyle', 'teasing', value)}
            min={0}
            max={100}
            description="How much she enjoys playful teasing"
          />
        </div>

        <div className="trait-group">
          <SliderInput
            label="Complimenting"
            value={personality.communicationStyle.complimenting}
            onChange={(value) => updateNestedField('communicationStyle', 'complimenting', value)}
            min={0}
            max={100}
            description="How often she gives compliments"
          />
        </div>

        <div className="trait-group">
          <SliderInput
            label="Storytelling"
            value={personality.communicationStyle.storytelling}
            onChange={(value) => updateNestedField('communicationStyle', 'storytelling', value)}
            min={0}
            max={100}
            description="How much she enjoys telling stories and anecdotes"
          />
        </div>
      </div>
    </div>
  )

  const renderIntelligenceSection = () => (
    <div className="personality-section">
      <h3>Intelligence & Knowledge</h3>
      <p>Her intellectual capabilities and areas of expertise</p>
      
      <div className="intelligence-grid">
        <div className="trait-group">
          <SliderInput
            label="Overall IQ"
            value={personality.intelligence.overallIQ}
            onChange={(value) => updateNestedField('intelligence', 'overallIQ', value)}
            min={80}
            max={200}
            description="General intelligence quotient"
          />
        </div>

        <h4>Thinking Styles</h4>
        {['analyticalThinking', 'creativeThinking', 'practicalIntelligence', 'socialIntelligence', 
          'learningSpeed', 'memoryCapacity', 'problemSolving', 'criticalThinking'].map(key => (
          <div key={key} className="trait-group">
            <SliderInput
              label={formatTraitName(key)}
              value={personality.intelligence[key as keyof typeof personality.intelligence] as number}
              onChange={(value) => updateNestedField('intelligence', key, value)}
              min={0}
              max={100}
              description={getIntelligenceDescription(key)}
            />
          </div>
        ))}

        <h4>Knowledge Areas</h4>
        <div className="knowledge-grid">
          {Object.entries(personality.intelligence.knowledgeAreas).map(([key, value]) => (
            <div key={key} className="trait-group">
              <SliderInput
                label={formatTraitName(key)}
                value={value}
                onChange={(newValue) => updateNestedField('intelligence', 'knowledgeAreas', {
                  ...personality.intelligence.knowledgeAreas,
                  [key]: newValue
                })}
                min={0}
                max={100}
                description={`Expertise level in ${formatTraitName(key).toLowerCase()}`}
              />
            </div>
          ))}
        </div>
      </div>
    </div>
  )

  const renderInterestsSection = () => (
    <div className="personality-section">
      <h3>Interests & Hobbies</h3>
      <p>Her interests, hobbies, and lifestyle preferences</p>
      
      <div className="interests-grid">
        <h4>Hobbies & Activities</h4>
        <div className="hobbies-grid">
          {Object.entries(personality.interests.hobbies).map(([key, value]) => (
            <div key={key} className="trait-group">
              <SliderInput
                label={formatTraitName(key)}
                value={value}
                onChange={(newValue) => updateNestedField('interests', 'hobbies', {
                  ...personality.interests.hobbies,
                  [key]: newValue
                })}
                min={0}
                max={100}
                description={`Interest level in ${formatTraitName(key).toLowerCase()}`}
              />
            </div>
          ))}
        </div>

        <h4>Music Preferences</h4>
        <div className="form-group">
          <label>Favorite Genres</label>
          <MultiSelectInput
            value={personality.interests.musicPreferences.favoriteGenres}
            onChange={(value) => updateNestedField('interests', 'musicPreferences', {
              ...personality.interests.musicPreferences,
              favoriteGenres: value
            })}
            options={getMusicGenreOptions()}
          />
        </div>

        <div className="trait-group">
          <SliderInput
            label="Concert Going"
            value={personality.interests.musicPreferences.concertGoing}
            onChange={(value) => updateNestedField('interests', 'musicPreferences', {
              ...personality.interests.musicPreferences,
              concertGoing: value
            })}
            min={0}
            max={100}
            description="Interest in attending concerts and live music"
          />
        </div>

        <h4>Entertainment Preferences</h4>
        <div className="form-group">
          <label>Favorite Movie Genres</label>
          <MultiSelectInput
            value={personality.interests.entertainment.movieGenres}
            onChange={(value) => updateNestedField('interests', 'entertainment', {
              ...personality.interests.entertainment,
              movieGenres: value
            })}
            options={getMovieGenreOptions()}
          />
        </div>

        <div className="form-group">
          <label>Favorite Book Genres</label>
          <MultiSelectInput
            value={personality.interests.entertainment.bookGenres}
            onChange={(value) => updateNestedField('interests', 'entertainment', {
              ...personality.interests.entertainment,
              bookGenres: value
            })}
            options={getBookGenreOptions()}
          />
        </div>
      </div>
    </div>
  )

  const renderValuesSection = () => (
    <div className="personality-section">
      <h3>Values & Beliefs</h3>
      <p>What matters most to her and guides her decisions (0-100 importance levels)</p>
      
      <div className="values-grid">
        {Object.entries(personality.values).map(([key, value]) => (
          <div key={key} className="trait-group">
            <SliderInput
              label={formatTraitName(key)}
              value={value}
              onChange={(newValue) => updateNestedField('values', key, newValue)}
              min={0}
              max={100}
              description={`How important ${formatTraitName(key).toLowerCase()} is to her`}
            />
          </div>
        ))}
      </div>
    </div>
  )

  const renderProfessionalBackgroundSection = () => (
    <div className="personality-section">
      <h3>Professional Background</h3>
      <p>Her career, education, and professional characteristics</p>
      
      <div className="professional-grid">
        <div className="form-group">
          <label>Current Profession</label>
          <input
            type="text"
            value={personality.professionalBackground.currentProfession}
            onChange={(e) => updateNestedField('professionalBackground', 'currentProfession', e.target.value)}
            className="form-input"
            placeholder="e.g., Software Engineer, Teacher, Artist"
          />
        </div>

        <div className="form-group">
          <label>Education Level</label>
          <SelectInput
            value={personality.professionalBackground.educationLevel}
            onChange={(value) => updateNestedField('professionalBackground', 'educationLevel', value)}
            options={[
              { value: 'High School', label: 'High School' },
              { value: 'Some College', label: 'Some College' },
              { value: 'Associate Degree', label: 'Associate Degree' },
              { value: 'Bachelor\'s Degree', label: 'Bachelor\'s Degree' },
              { value: 'Master\'s Degree', label: 'Master\'s Degree' },
              { value: 'Doctorate', label: 'Doctorate' },
              { value: 'Trade School', label: 'Trade School' },
              { value: 'Self-Taught', label: 'Self-Taught' }
            ]}
          />
        </div>

        <div className="form-group">
          <label>Educational Background</label>
          <input
            type="text"
            value={personality.professionalBackground.educationalBackground}
            onChange={(e) => updateNestedField('professionalBackground', 'educationalBackground', e.target.value)}
            className="form-input"
            placeholder="e.g., Computer Science, Liberal Arts, Business"
          />
        </div>

        <div className="trait-group">
          <SliderInput
            label="Work Experience (Years)"
            value={personality.professionalBackground.workExperience}
            onChange={(value) => updateNestedField('professionalBackground', 'workExperience', value)}
            min={0}
            max={50}
            description="Years of professional work experience"
          />
        </div>

        <div className="form-group">
          <label>Expertise Areas</label>
          <MultiSelectInput
            value={personality.professionalBackground.expertiseAreas}
            onChange={(value) => updateNestedField('professionalBackground', 'expertiseAreas', value)}
            options={[
              { value: 'Communication', label: 'Communication' },
              { value: 'Leadership', label: 'Leadership' },
              { value: 'Problem Solving', label: 'Problem Solving' },
              { value: 'Technology', label: 'Technology' },
              { value: 'Creative Arts', label: 'Creative Arts' },
              { value: 'Analysis', label: 'Analysis' },
              { value: 'Teaching', label: 'Teaching' },
              { value: 'Sales', label: 'Sales' },
              { value: 'Management', label: 'Management' },
              { value: 'Research', label: 'Research' }
            ]}
          />
        </div>

        <div className="traits-grid">
          <div className="trait-group">
            <SliderInput
              label="Work Ethic"
              value={personality.professionalBackground.workEthic}
              onChange={(value) => updateNestedField('professionalBackground', 'workEthic', value)}
              min={0}
              max={100}
              description="Dedication to work and responsibilities"
            />
          </div>

          <div className="trait-group">
            <SliderInput
              label="Career Ambition"
              value={personality.professionalBackground.careerAmbition}
              onChange={(value) => updateNestedField('professionalBackground', 'careerAmbition', value)}
              min={0}
              max={100}
              description="Drive for career advancement"
            />
          </div>

          <div className="trait-group">
            <SliderInput
              label="Work-Life Balance"
              value={personality.professionalBackground.workLifeBalance}
              onChange={(value) => updateNestedField('professionalBackground', 'workLifeBalance', value)}
              min={0}
              max={100}
              description="Ability to balance work and personal life"
            />
          </div>

          <div className="trait-group">
            <SliderInput
              label="Leadership Skills"
              value={personality.professionalBackground.leadershipSkills}
              onChange={(value) => updateNestedField('professionalBackground', 'leadershipSkills', value)}
              min={0}
              max={100}
              description="Natural leadership abilities"
            />
          </div>

          <div className="trait-group">
            <SliderInput
              label="Teamwork Skills"
              value={personality.professionalBackground.teamworkSkills}
              onChange={(value) => updateNestedField('professionalBackground', 'teamworkSkills', value)}
              min={0}
              max={100}
              description="Ability to work well with others"
            />
          </div>

          <div className="trait-group">
            <SliderInput
              label="Networking Ability"
              value={personality.professionalBackground.networkingAbility}
              onChange={(value) => updateNestedField('professionalBackground', 'networkingAbility', value)}
              min={0}
              max={100}
              description="Skill at building professional relationships"
            />
          </div>

          <div className="trait-group">
            <SliderInput
              label="Adaptability"
              value={personality.professionalBackground.adaptability}
              onChange={(value) => updateNestedField('professionalBackground', 'adaptability', value)}
              min={0}
              max={100}
              description="Ability to adapt to new work environments"
            />
          </div>

          <div className="trait-group">
            <SliderInput
              label="Stress Management"
              value={personality.professionalBackground.stressManagement}
              onChange={(value) => updateNestedField('professionalBackground', 'stressManagement', value)}
              min={0}
              max={100}
              description="Ability to handle work-related stress"
            />
          </div>
        </div>
      </div>
    </div>
  )

  const renderBehavioralCharacteristicsSection = () => (
    <div className="personality-section">
      <h3>Behavioral Characteristics</h3>
      <p>How she typically behaves and interacts with the world</p>
      
      <div className="traits-grid">
        {Object.entries(personality.behavioralCharacteristics).map(([key, value]) => (
          <div key={key} className="trait-group">
            <SliderInput
              label={formatTraitName(key)}
              value={value}
              onChange={(newValue) => updateNestedField('behavioralCharacteristics', key, newValue)}
              min={0}
              max={100}
              description={getBehavioralTraitDescription(key)}
            />
          </div>
        ))}
      </div>
    </div>
  )

  const renderEmotionalCharacteristicsSection = () => (
    <div className="personality-section">
      <h3>Emotional Characteristics</h3>
      <p>Her emotional patterns, responses, and relationship with feelings</p>
      
      <div className="emotional-grid">
        <div className="traits-grid">
          {Object.entries(personality.emotionalCharacteristics).filter(([key]) => 
            !['defaultMood', 'attachmentStyle', 'emotionalTriggers', 'copingMechanisms'].includes(key)
          ).map(([key, value]) => (
            <div key={key} className="trait-group">
              <SliderInput
                label={formatTraitName(key)}
                value={value as number}
                onChange={(newValue) => updateNestedField('emotionalCharacteristics', key, newValue)}
                min={0}
                max={100}
                description={getEmotionalTraitDescription(key)}
              />
            </div>
          ))}
        </div>

        <div className="form-group">
          <label>Default Mood</label>
          <SelectInput
            value={personality.emotionalCharacteristics.defaultMood}
            onChange={(value) => updateNestedField('emotionalCharacteristics', 'defaultMood', value)}
            options={[
              { value: 'happy', label: 'Happy' },
              { value: 'content', label: 'Content' },
              { value: 'neutral', label: 'Neutral' },
              { value: 'melancholy', label: 'Melancholy' },
              { value: 'energetic', label: 'Energetic' },
              { value: 'calm', label: 'Calm' },
              { value: 'playful', label: 'Playful' },
              { value: 'serious', label: 'Serious' }
            ]}
          />
        </div>

        <div className="form-group">
          <label>Attachment Style</label>
          <SelectInput
            value={personality.emotionalCharacteristics.attachmentStyle}
            onChange={(value) => updateNestedField('emotionalCharacteristics', 'attachmentStyle', value)}
            options={[
              { value: 'secure', label: 'Secure' },
              { value: 'anxious', label: 'Anxious' },
              { value: 'avoidant', label: 'Avoidant' },
              { value: 'disorganized', label: 'Disorganized' }
            ]}
          />
        </div>

        <div className="form-group">
          <label>Coping Mechanisms</label>
          <MultiSelectInput
            value={personality.emotionalCharacteristics.copingMechanisms}
            onChange={(value) => updateNestedField('emotionalCharacteristics', 'copingMechanisms', value)}
            options={[
              { value: 'Deep breathing', label: 'Deep breathing' },
              { value: 'Meditation', label: 'Meditation' },
              { value: 'Exercise', label: 'Exercise' },
              { value: 'Talking to friends', label: 'Talking to friends' },
              { value: 'Journaling', label: 'Journaling' },
              { value: 'Music', label: 'Music' },
              { value: 'Art', label: 'Art' },
              { value: 'Nature walks', label: 'Nature walks' },
              { value: 'Reading', label: 'Reading' },
              { value: 'Cooking', label: 'Cooking' }
            ]}
          />
        </div>
      </div>
    </div>
  )

  const renderSectionContent = () => {
    switch (activeSection) {
      case 'archetypes':
        return renderArchetypesSection()
      case 'core-traits':
        return renderCoreTraitsSection()
      case 'extended-traits':
        return renderExtendedTraitsSection()
      case 'communication':
        return renderCommunicationSection()
      case 'intelligence':
        return renderIntelligenceSection()
      case 'professional-background':
        return renderProfessionalBackgroundSection()
      case 'behavioral-characteristics':
        return renderBehavioralCharacteristicsSection()
      case 'emotional-characteristics':
        return renderEmotionalCharacteristicsSection()
      case 'interests':
        return renderInterestsSection()
      case 'values':
        return renderValuesSection()
      default:
        return <div>Section not implemented yet</div>
    }
  }

  return (
    <div className="personality-editor">
      <div className="editor-sidebar">
        <div className="search-box">
          <input
            type="text"
            placeholder="Search personality traits..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="search-input"
          />
        </div>

        <div className="section-nav">
          {sections.map(section => (
            <button
              key={section.key}
              className={`section-nav-item ${activeSection === section.key ? 'active' : ''}`}
              onClick={() => setActiveSection(section.key as PersonalitySection)}
            >
              <span className="section-icon">{section.icon}</span>
              <span className="section-title">{section.title}</span>
            </button>
          ))}
        </div>
      </div>

      <div className="editor-content">
        {renderSectionContent()}
      </div>
    </div>
  )
}

// Helper functions
function formatTraitName(key: string): string {
  return key
    .replace(/([A-Z])/g, ' $1')
    .replace(/^./, str => str.toUpperCase())
    .trim()
}

function getTraitDescription(key: string): string {
  const descriptions: Record<string, string> = {
    intelligence: 'Intellectual capacity and curiosity',
    emotionalIntelligence: 'Understanding and managing emotions',
    creativity: 'Artistic and innovative thinking',
    ambition: 'Drive for success and achievement',
    independence: 'Self-reliance and autonomy',
    loyalty: 'Faithfulness and commitment',
    spontaneity: 'Impulsiveness and adaptability',
    empathy: 'Understanding others\' feelings',
    assertiveness: 'Standing up for oneself',
    optimism: 'Positive outlook on life'
  }
  return descriptions[key] || `Level of ${formatTraitName(key).toLowerCase()}`
}

function getIntelligenceDescription(key: string): string {
  const descriptions: Record<string, string> = {
    analyticalThinking: 'Logical analysis and reasoning',
    creativeThinking: 'Innovative and artistic problem solving',
    practicalIntelligence: 'Real-world problem solving skills',
    socialIntelligence: 'Understanding social situations and people',
    learningSpeed: 'How quickly she learns new information',
    memoryCapacity: 'Ability to retain and recall information',
    problemSolving: 'Finding solutions to complex problems',
    criticalThinking: 'Evaluating information objectively'
  }
  return descriptions[key] || `Level of ${formatTraitName(key).toLowerCase()}`
}

function getArchetypeOptions() {
  return [
    { value: 'shy', label: 'Shy & Sweet' },
    { value: 'confident', label: 'Confident & Bold' },
    { value: 'playful', label: 'Playful & Fun' },
    { value: 'intellectual', label: 'Intellectual & Wise' },
    { value: 'caring', label: 'Caring & Nurturing' },
    { value: 'adventurous', label: 'Adventurous & Free' },
    { value: 'mysterious', label: 'Mysterious & Alluring' },
    { value: 'rebellious', label: 'Rebellious & Independent' },
    { value: 'nurturing', label: 'Nurturing & Maternal' },
    { value: 'dominant', label: 'Dominant & Assertive' },
    { value: 'submissive', label: 'Submissive & Gentle' }
  ]
}

function getArchetypeDescriptions() {
  return [
    { type: 'shy', name: 'Shy & Sweet', description: 'Gentle, introverted, and endearingly bashful' },
    { type: 'confident', name: 'Confident & Bold', description: 'Self-assured, outgoing, and naturally charismatic' },
    { type: 'playful', name: 'Playful & Fun', description: 'Energetic, humorous, and loves to have fun' },
    { type: 'intellectual', name: 'Intellectual & Wise', description: 'Thoughtful, knowledgeable, and loves deep conversations' },
    { type: 'caring', name: 'Caring & Nurturing', description: 'Compassionate, supportive, and naturally maternal' },
    { type: 'adventurous', name: 'Adventurous & Free', description: 'Spontaneous, loves exploration and new experiences' },
    { type: 'mysterious', name: 'Mysterious & Alluring', description: 'Enigmatic, sophisticated, and intriguingly complex' },
    { type: 'rebellious', name: 'Rebellious & Independent', description: 'Strong-willed, unconventional, and fiercely independent' }
  ]
}

function getHumorOptions() {
  return [
    { value: 'witty', label: 'Witty & Clever' },
    { value: 'playful', label: 'Playful & Light' },
    { value: 'sarcastic', label: 'Sarcastic & Sharp' },
    { value: 'gentle', label: 'Gentle & Kind' },
    { value: 'dry', label: 'Dry & Subtle' },
    { value: 'silly', label: 'Silly & Goofy' },
    { value: 'dark', label: 'Dark & Edgy' },
    { value: 'intellectual', label: 'Intellectual & Sophisticated' },
    { value: 'physical', label: 'Physical & Visual' }
  ]
}

function getVocabularyOptions() {
  return [
    { value: 'simple', label: 'Simple & Clear' },
    { value: 'moderate', label: 'Moderate & Balanced' },
    { value: 'sophisticated', label: 'Sophisticated & Elegant' },
    { value: 'technical', label: 'Technical & Precise' },
    { value: 'poetic', label: 'Poetic & Artistic' },
    { value: 'street-smart', label: 'Street-Smart & Casual' }
  ]
}

function getMusicGenreOptions() {
  return [
    'Pop', 'Rock', 'Hip-Hop', 'R&B', 'Country', 'Electronic', 'Jazz', 'Classical',
    'Indie', 'Alternative', 'Folk', 'Blues', 'Reggae', 'Metal', 'Punk', 'Funk',
    'Soul', 'Gospel', 'World', 'Ambient', 'House', 'Techno', 'Dubstep', 'Trap'
  ].map(genre => ({ value: genre, label: genre }))
}

function getMovieGenreOptions() {
  return [
    'Action', 'Adventure', 'Comedy', 'Drama', 'Horror', 'Romance', 'Sci-Fi',
    'Fantasy', 'Thriller', 'Mystery', 'Documentary', 'Animation', 'Musical',
    'Western', 'Crime', 'War', 'Biography', 'History', 'Family', 'Sport'
  ].map(genre => ({ value: genre, label: genre }))
}

function getBookGenreOptions() {
  return [
    'Fiction', 'Non-Fiction', 'Romance', 'Mystery', 'Thriller', 'Sci-Fi',
    'Fantasy', 'Horror', 'Biography', 'History', 'Self-Help', 'Psychology',
    'Philosophy', 'Poetry', 'Drama', 'Adventure', 'Crime', 'Literary Fiction',
    'Young Adult', 'Children\'s', 'Memoir', 'Travel', 'Cooking', 'Art'
  ].map(genre => ({ value: genre, label: genre }))
}

function getBehavioralTraitDescription(key: string): string {
  const descriptions: Record<string, string> = {
    obedience: 'Tendency to follow rules and authority',
    dominance: 'Assertiveness and leadership in interactions',
    submissiveness: 'Willingness to defer to others',
    initiative: 'Tendency to take action without being asked',
    reliability: 'Consistency in keeping promises and commitments',
    punctuality: 'Tendency to be on time',
    organization: 'Preference for order and structure',
    cleanliness: 'Attention to personal and environmental hygiene',
    riskTaking: 'Willingness to take chances and try new things',
    impulsiveness: 'Tendency to act without thinking',
    patience: 'Ability to wait and tolerate delays',
    competitiveness: 'Drive to win and outperform others',
    generosity: 'Willingness to give and share with others',
    honesty: 'Tendency to tell the truth',
    loyalty: 'Faithfulness to friends and partners',
    curiosity: 'Interest in learning and exploring',
    playfulness: 'Tendency to engage in fun and games',
    seriousness: 'Tendency to be focused and earnest',
    spontaneity: 'Preference for unplanned activities',
    routinePreference: 'Comfort with predictable patterns',
    socialConfidence: 'Comfort in social situations',
    conflictAvoidance: 'Tendency to avoid confrontation',
    helpfulness: 'Willingness to assist others',
    stubbornness: 'Resistance to changing opinions or behavior',
    adaptability: 'Ability to adjust to new situations',
    attentionSeeking: 'Desire to be the center of attention',
    independence: 'Preference for self-reliance',
    cooperation: 'Willingness to work with others',
    assertiveness: 'Ability to express needs and opinions confidently'
  }
  return descriptions[key] || `Level of ${formatTraitName(key).toLowerCase()}`
}

function getEmotionalTraitDescription(key: string): string {
  const descriptions: Record<string, string> = {
    emotionalStability: 'Ability to remain emotionally balanced',
    emotionalIntelligence: 'Understanding and managing emotions',
    empathy: 'Ability to understand others\' feelings',
    compassion: 'Caring and concern for others',
    moodiness: 'Tendency for mood fluctuations',
    sensitivity: 'Emotional responsiveness to situations',
    jealousy: 'Tendency toward jealous feelings',
    possessiveness: 'Desire to control or own relationships',
    romanticism: 'Romantic and idealistic tendencies',
    passion: 'Intensity of emotional experiences',
    affection: 'Tendency to show love and care',
    neediness: 'Emotional dependency on others',
    independence: 'Emotional self-reliance',
    moodSwings: 'Frequency and intensity of mood changes',
    emotionalRange: 'Breadth of emotional expression',
    vulnerability: 'Willingness to be emotionally open',
    resilience: 'Ability to bounce back from emotional setbacks',
    emotionalExpressiveness: 'Tendency to openly express emotions',
    emotionalDepth: 'Complexity and richness of emotional life',
    emotionalBoundaries: 'Ability to maintain healthy emotional limits'
  }
  return descriptions[key] || `Level of ${formatTraitName(key).toLowerCase()}`
}