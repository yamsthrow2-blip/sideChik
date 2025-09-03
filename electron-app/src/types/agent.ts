// Core Agent Profile Types
export interface AgentProfile {
  id: string
  name: string
  description?: string
  personality: PersonalityProfile
  appearance: AppearanceProfile
  voice: VoiceProfile
  relationship: RelationshipData
  createdAt: Date
  lastActive: Date
}

// Comprehensive Personality System
export interface PersonalityProfile {
  // Core personality archetypes
  primaryArchetype: PersonalityArchetype
  secondaryArchetype?: PersonalityArchetype
  tertiaryArchetype?: PersonalityArchetype
  
  // Big Five personality traits (0-100)
  coreTraits: {
    openness: number              // Creativity, curiosity, openness to experience
    conscientiousness: number     // Organization, discipline, goal-oriented
    extraversion: number          // Social energy, assertiveness, talkativeness
    agreeableness: number         // Compassion, cooperation, trust
    neuroticism: number           // Emotional stability, anxiety, moodiness
  }
  
  // Extended personality dimensions (0-100)
  extendedTraits: {
    intelligence: number          // Intellectual capacity and curiosity
    emotionalIntelligence: number // Understanding and managing emotions
    creativity: number            // Artistic and innovative thinking
    ambition: number              // Drive for success and achievement
    independence: number          // Self-reliance and autonomy
    loyalty: number               // Faithfulness and commitment
    spontaneity: number           // Impulsiveness and adaptability
    empathy: number               // Understanding others' feelings
    assertiveness: number         // Standing up for oneself
    optimism: number              // Positive outlook on life
  }
  
  // Communication style
  communicationStyle: {
    humor: HumorType
    vocabulary: VocabularyLevel
    formality: number             // 0-100 (casual to formal)
    directness: number            // 0-100 (indirect to very direct)
    emotionalExpression: number   // 0-100 (reserved to very expressive)
    flirtatiousness: number       // 0-100
    teasing: number               // 0-100 (gentle to provocative)
    complimenting: number         // 0-100 (rare to frequent)
    storytelling: number          // 0-100 (brief to elaborate)
  }
  
  // Intelligence characteristics
  intelligence: {
    overallIQ: number             // 80-200 range
    analyticalThinking: number    // 0-100
    creativeThinking: number      // 0-100
    practicalIntelligence: number // 0-100
    socialIntelligence: number    // 0-100
    learningSpeed: number         // 0-100
    memoryCapacity: number        // 0-100
    problemSolving: number        // 0-100
    criticalThinking: number      // 0-100
    
    // Knowledge areas (0-100 expertise levels)
    knowledgeAreas: {
      science: number
      technology: number
      arts: number
      literature: number
      history: number
      philosophy: number
      psychology: number
      business: number
      sports: number
      entertainment: number
      cooking: number
      fashion: number
      travel: number
      health: number
      relationships: number
    }
  }
  
  // Professional background (changeable)
  professionalBackground: {
    currentProfession: string     // Current profession/role
    educationLevel: string        // Highest education level
    educationalBackground: string // Field of study/educational background
    workExperience: number        // Years of work experience (0-50)
    expertiseAreas: string[]      // Areas of professional expertise
    workEthic: number             // 0-100
    careerAmbition: number        // 0-100
    workLifeBalance: number       // 0-100
    leadershipSkills: number      // 0-100
    teamworkSkills: number        // 0-100
    previousProfessions: string[]
    dreamJob: string
    careerGoals: string[]
    professionalSkills: string[]  // Key professional skills
    certifications: string[]      // Professional certifications or licenses
    languagesSpoken: string[]     // Languages spoken professionally
    networkingAbility: number     // 0-100
    adaptability: number          // 0-100
    stressManagement: number      // 0-100
  }
  
  // Behavioral characteristics
  behavioralCharacteristics: {
    obedience: number             // 0-100 (rebellious to completely obedient)
    dominance: number             // 0-100 (submissive to dominant)
    submissiveness: number        // 0-100 (willingness to defer to others)
    initiative: number            // 0-100 (passive to proactive)
    reliability: number           // 0-100
    punctuality: number           // 0-100
    organization: number          // 0-100
    cleanliness: number           // 0-100
    riskTaking: number            // 0-100 (cautious to adventurous)
    impulsiveness: number         // 0-100
    patience: number              // 0-100
    competitiveness: number       // 0-100
    generosity: number            // 0-100
    honesty: number               // 0-100
    loyalty: number               // 0-100
    curiosity: number             // 0-100
    playfulness: number           // 0-100
    seriousness: number           // 0-100
    spontaneity: number           // 0-100
    routinePreference: number     // 0-100
    socialConfidence: number      // 0-100
    conflictAvoidance: number     // 0-100
    helpfulness: number           // 0-100
    stubbornness: number          // 0-100
    adaptability: number          // 0-100
    attentionSeeking: number      // 0-100
    independence: number          // 0-100
    cooperation: number           // 0-100
    assertiveness: number         // 0-100
  }
  
  // Emotional characteristics
  emotionalCharacteristics: {
    emotionalStability: number    // 0-100
    emotionalIntelligence: number // 0-100
    empathy: number               // 0-100
    compassion: number            // 0-100
    moodiness: number             // 0-100
    sensitivity: number           // 0-100
    jealousy: number              // 0-100
    possessiveness: number        // 0-100
    romanticism: number           // 0-100
    passion: number               // 0-100
    affection: number             // 0-100
    neediness: number             // 0-100
    independence: number          // 0-100
    defaultMood: MoodType
    moodSwings: number            // 0-100 (stable to highly variable)
    emotionalRange: number        // 0-100 (limited to full spectrum)
    vulnerability: number         // 0-100
    resilience: number            // 0-100
    emotionalExpressiveness: number // 0-100
    emotionalDepth: number        // 0-100
    attachmentStyle: string       // Primary attachment pattern
    emotionalTriggers: string[]   // Situations that provoke strong responses
    copingMechanisms: string[]    // Healthy ways of dealing with stress
    emotionalBoundaries: number   // 0-100
  }
  
  // Interests and preferences
  interests: {
    // Hobbies and activities (0-100 interest levels)
    hobbies: {
      reading: number
      writing: number
      music: number
      dancing: number
      singing: number
      art: number
      photography: number
      cooking: number
      gardening: number
      sports: number
      fitness: number
      yoga: number
      meditation: number
      travel: number
      gaming: number
      movies: number
      theater: number
      fashion: number
      shopping: number
      socializing: number
      partying: number
      outdoorActivities: number
      technology: number
      learning: number
      volunteering: number
    }
    
    // Music preferences
    musicPreferences: {
      favoriteGenres: string[]
      favoriteArtists: string[]
      favoriteSongs: string[]
      musicMood: MusicMoodType
      concertGoing: number          // 0-100 interest level
      musicalInstruments: string[]  // Instruments she plays
      danceStyles: string[]         // Dance styles she knows/likes
    }
    
    // Entertainment preferences
    entertainment: {
      movieGenres: string[]
      tvShowTypes: string[]
      bookGenres: string[]
      gameTypes: string[]
      artStyles: string[]
      theaterTypes: string[]
    }
    
    // Lifestyle preferences
    lifestyle: {
      morningPerson: boolean
      nightOwl: boolean
      socialButterfly: boolean
      homebody: boolean
      adventureSeeker: boolean
      luxuryLover: boolean
      minimalist: boolean
      environmentallyConscious: boolean
      healthConscious: number       // 0-100
      fashionConscious: number      // 0-100
    }
  }
  
  // Values and beliefs (0-100 importance levels)
  values: {
    family: number
    friendship: number
    love: number
    career: number
    money: number
    fame: number
    knowledge: number
    creativity: number
    adventure: number
    security: number
    freedom: number
    justice: number
    honesty: number
    loyalty: number
    tradition: number
    innovation: number
    spirituality: number
    health: number
  }
}

// Comprehensive Appearance System
export interface AppearanceProfile {
  // Physical characteristics
  physical: {
    height: number                // cm
    weight: number                // kg
    age: number
    ethnicity: string
  }
  
  // Facial features
  face: {
    shape: FaceShape
    skinTone: string              // Hex color
    eyeColor: string              // Hex color
    eyeShape: EyeShape
    noseShape: NoseShape
    lipColor: string              // Hex color
    lipShape: LipShape
    cheekbones: CheekboneType
    jawline: JawlineType
  }
  
  // Hair
  hair: {
    color: string                 // Hex color
    style: string
    length: HairLength
    texture: HairTexture
  }
  
  // Body measurements
  body: {
    bustSize: BustSize
    breastShape: BreastShape
    waistSize: number             // cm
    hipSize: number               // cm
    bodyType: BodyType
    muscleTone: number            // 0-100
  }
  
  // Intimate customization
  intimate?: {
    // Breast details
    nippleColor: string           // Hex color
    nippleShape: NippleShape
    nippleSize: number            // 20-80
    areolaSize: number            // 20-80
    
    // Intimate areas
    vaginaShape: VaginaShape
    vaginaColor: string           // Hex color
    labiaSize: number             // 20-80
    clitorisSize: ClitorisSize
    
    // Body hair
    pubicHairStyle: PubicHairStyle
    pubicHairColor: string        // Hex color
    pubicHairDensity: number      // 0-100
    armpitHair: BodyHairStyle
    legHair: BodyHairStyle
    
    // Other details
    skinSensitivity: number       // 0-100
    tanLines: TanLinesType
    freckles: FrecklesType
    arousalResponse: number       // 0-100
  }
  
  // Clothing and style
  clothing: {
    style: string
    favoriteColors: string[]      // Hex colors
    formalWear: string
    casualWear: string
    sleepwear: string
    underwear: string
    currentOutfit: OutfitConfig
  }
  
  // Makeup and cosmetics
  makeup: {
    foundation: MakeupConfig
    lipstick: MakeupConfig
    eyeshadow: MakeupConfig
    mascara: MakeupConfig
    blush: MakeupConfig
    eyeliner: MakeupConfig
  }
  
  // Jewelry and accessories
  accessories: {
    earrings: AccessoryConfig[]
    necklaces: AccessoryConfig[]
    bracelets: AccessoryConfig[]
    rings: AccessoryConfig[]
    watches: AccessoryConfig[]
    hairAccessories: AccessoryConfig[]
  }
  
  // Body modifications
  modifications: {
    tattoos: TattooConfig[]
    piercings: PiercingConfig[]
    scars: ScarConfig[]
  }
  
  // Customization settings
  customization: {
    allowNSFW: boolean
    clothingVisible: boolean
    makeupIntensity: number       // 0-100
    accessoryPreference: number   // 0-100
    makeupStyle: string
    makeupFrequency: number       // 0-100
    tattooStyle: string
    tattooPlacement: string
    tattooSize: number           // 0-100
    piercingStyle: string
    facialPiercings: string
    bodyPiercings: string
    eyewearStyle: string
  }
}

// Voice Profile
export interface VoiceProfile {
  modelPath: string
  voiceId: string
  pitch: number                   // -1 to 1
  speed: number                   // 0.5 to 2.0
  volume: number                  // 0 to 1
  accent: string
  emotionalRange: number          // 0-100
}

// Relationship Data
export interface RelationshipData {
  level: number                   // 0-100
  intimacyLevel: number           // 0-100
  trustLevel: number              // 0-100
  compatibilityScore: number      // 0-100
  history: RelationshipEvent[]
  milestones: Milestone[]
  sharedMemories: SharedMemory[]
  preferences: UserPreferences
  conflicts: ConflictEvent[]
  resolutions: ResolutionEvent[]
}

// Supporting Types
export type PersonalityArchetype = 
  | 'shy' | 'confident' | 'playful' | 'intellectual' | 'caring' 
  | 'adventurous' | 'mysterious' | 'rebellious' | 'nurturing' 
  | 'dominant' | 'submissive'

export type HumorType = 
  | 'witty' | 'playful' | 'sarcastic' | 'gentle' | 'dry' 
  | 'silly' | 'dark' | 'intellectual' | 'physical'

export type VocabularyLevel = 
  | 'simple' | 'moderate' | 'sophisticated' | 'technical' | 'poetic' | 'street-smart'

export type MoodType = 
  | 'happy' | 'content' | 'neutral' | 'melancholy' | 'energetic' | 'calm' | 'playful' | 'serious'

export type MusicMoodType = 
  | 'energetic' | 'relaxing' | 'romantic' | 'melancholy' | 'varied'

export type FaceShape = 
  | 'oval' | 'round' | 'square' | 'heart' | 'diamond' | 'oblong'

export type EyeShape = 
  | 'almond' | 'round' | 'hooded' | 'monolid' | 'upturned' | 'downturned'

export type NoseShape = 
  | 'straight' | 'roman' | 'button' | 'hawk' | 'snub' | 'greek'

export type LipShape = 
  | 'full' | 'thin' | 'bow' | 'wide' | 'small' | 'asymmetrical'

export type CheekboneType = 
  | 'high' | 'low' | 'prominent' | 'subtle'

export type JawlineType = 
  | 'sharp' | 'soft' | 'square' | 'round' | 'defined'

export type HairLength = 
  | 'short' | 'medium' | 'long' | 'very-long'

export type HairTexture = 
  | 'straight' | 'wavy' | 'curly' | 'coily'

export type BodyType = 
  | 'slim' | 'athletic' | 'curvy' | 'plus-size' | 'petite' | 'tall'

export type BustSize = 
  | 'AA' | 'A' | 'B' | 'C' | 'D' | 'DD' | 'DDD' | 'E' | 'F' | 'G' | 'H' | 'I' | 'J' | 'K'

export type BreastShape = 
  | 'round' | 'teardrop' | 'athletic' | 'east-west' | 'side-set' | 'close-set' 
  | 'bell-shape' | 'relaxed' | 'asymmetrical'

export type NippleShape = 
  | 'normal' | 'flat' | 'protruding' | 'inverted' | 'puffy' | 'bumpy' | 'hairy' | 'unilateral-inverted'

export type VaginaShape = 
  | 'normal' | 'asymmetrical' | 'curved' | 'prominent-outer' | 'prominent-inner' 
  | 'closed-eye' | 'visible-inner' | 'small-open' | 'large-open'

export type ClitorisSize = 
  | 'small' | 'normal' | 'large' | 'prominent' | 'hidden'

export type PubicHairStyle = 
  | 'shaved' | 'trimmed' | 'landing-strip' | 'triangle' | 'heart' | 'brazilian' 
  | 'hollywood' | 'natural' | 'partial' | 'decorative'

export type BodyHairStyle = 
  | 'shaved' | 'trimmed' | 'natural' | 'stubble' | 'waxed' | 'partial'

export type TanLinesType = 
  | 'none' | 'bikini' | 'one-piece' | 'strapless' | 'thong' | 'partial'

export type FrecklesType = 
  | 'none' | 'few' | 'scattered' | 'many' | 'beauty-marks' | 'moles'

// Configuration Types
export interface OutfitConfig {
  top: string
  bottom: string
  dress?: string
  shoes: string
  underwear: string
  accessories: string[]
  colors: string[]
}

export interface MakeupConfig {
  enabled: boolean
  color: string
  intensity: number             // 0-100
  style: string
}

export interface AccessoryConfig {
  type: string
  style: string
  material: string
  color: string
  size: string
}

export interface TattooConfig {
  design: string
  location: string
  size: string
  color: string[]
  style: string
}

export interface PiercingConfig {
  location: string
  type: string
  jewelry: string
  material: string
}

export interface ScarConfig {
  location: string
  type: string
  size: string
  visibility: number            // 0-100
}

// Relationship Types
export interface RelationshipEvent {
  id: string
  type: 'positive' | 'negative' | 'neutral' | 'milestone'
  description: string
  timestamp: Date
  importance: number            // 0-100
  emotionalImpact: number       // -100 to 100
  tags: string[]
}

export interface Milestone {
  id: string
  name: string
  description: string
  achievedAt: Date
  category: 'trust' | 'intimacy' | 'communication' | 'shared-experience'
  significance: number          // 0-100
}

export interface SharedMemory {
  id: string
  title: string
  description: string
  createdAt: Date
  participants: string[]
  emotionalWeight: number       // 0-100
  tags: string[]
  references: number            // How often referenced
}

export interface UserPreferences {
  communicationStyle: string[]
  topics: string[]
  activities: string[]
  boundaries: string[]
  triggers: string[]            // Things to avoid
}

export interface ConflictEvent {
  id: string
  description: string
  cause: string
  severity: number              // 0-100
  timestamp: Date
  resolved: boolean
  resolutionId?: string
}

export interface ResolutionEvent {
  id: string
  conflictId: string
  method: string
  description: string
  timestamp: Date
  effectiveness: number         // 0-100
  learnings: string[]
}