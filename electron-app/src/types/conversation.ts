// Conversation and Message Types
export interface Conversation {
  id: string
  agentId: string
  title: string
  messages: Message[]
  startedAt: Date
  lastMessageAt: Date
  context: ConversationContext
  summary?: string
  tags: string[]
  archived: boolean
}

export interface Message {
  id: string
  conversationId: string
  type: MessageType
  sender: MessageSender
  content: string
  metadata?: MessageMetadata
  timestamp: Date
  edited: boolean
  editHistory?: MessageEdit[]
  reactions?: MessageReaction[]
  importance: number            // 0-100
  emotionalWeight: number       // -100 to 100
}

export interface MessageMetadata {
  // Voice data
  voiceData?: string            // Base64 encoded audio
  voiceDuration?: number        // seconds
  voiceTranscript?: string      // Auto-generated transcript
  
  // Image data
  imageData?: string            // Base64 encoded image
  imagePrompt?: string          // Generation prompt used
  imageSettings?: ImageGenerationSettings
  
  // Image generation status and progress
  imageGenerationStatus?: 'queued' | 'processing' | 'completed' | 'failed' | 'cancelled'
  imageRequestId?: string       // Unique ID for tracking image generation requests
  imageProgress?: number        // Progress from 0 to 1
  imageError?: string           // Error message if generation failed
  queuePosition?: number        // Position in generation queue
  
  // Emotional analysis
  emotions?: EmotionData
  mood?: string
  sentiment?: number            // -1 to 1
  
  // Context
  nsfw?: boolean
  roleplayScenario?: string
  characterConsistency?: number // 0-100
  
  // Generation metadata
  modelUsed?: string
  generationTime?: number       // milliseconds
  temperature?: number
  tokens?: number
}

export interface ConversationContext {
  currentMood: string
  dominantTopic: string
  intimacyLevel: number         // 0-100
  nsfwMode: boolean
  roleplayActive: boolean
  roleplayScenario?: RoleplayScenario
  recentTopics: string[]
  emotionalState: EmotionalState
  relationshipDynamics: RelationshipDynamics
}

export interface EmotionData {
  primary: string               // Primary emotion
  secondary?: string            // Secondary emotion
  intensity: number             // 0-100
  valence: number               // -1 to 1 (negative to positive)
  arousal: number               // 0-1 (calm to excited)
  confidence: number            // 0-100 (AI confidence in detection)
}

export interface EmotionalState {
  currentMood: string
  moodIntensity: number         // 0-100
  moodStability: number         // 0-100
  emotionalHistory: EmotionHistoryEntry[]
  triggers: EmotionalTrigger[]
}

export interface RelationshipDynamics {
  powerBalance: number          // -100 to 100 (submissive to dominant)
  intimacyComfort: number       // 0-100
  trustLevel: number            // 0-100
  conflictTension: number       // 0-100
  playfulness: number           // 0-100
  seriousness: number           // 0-100
}

export interface RoleplayScenario {
  id: string
  name: string
  description: string
  setting: string
  characters: RoleplayCharacter[]
  rules: string[]
  startedAt: Date
  active: boolean
}

export interface RoleplayCharacter {
  name: string
  role: string
  personality: string[]
  background: string
  goals: string[]
}

export interface MessageEdit {
  timestamp: Date
  previousContent: string
  reason?: string
}

export interface MessageReaction {
  type: ReactionType
  timestamp: Date
  intensity: number             // 0-100
}

export interface EmotionHistoryEntry {
  timestamp: Date
  emotion: string
  intensity: number
  trigger?: string
  duration: number              // minutes
}

export interface EmotionalTrigger {
  keyword: string
  emotion: string
  intensity: number             // 0-100
  type: 'positive' | 'negative' | 'neutral'
}

// Image Generation Types
export interface ImageGenerationSettings {
  prompt: string
  negativePrompt?: string
  width: number
  height: number
  steps: number
  guidanceScale: number
  guidance?: number             // Alternative name for guidanceScale
  seed?: number
  sampler: string
  model: string
  lora?: LoraSettings[]
  nsfw: boolean
  style?: string
  quality: 'draft' | 'standard' | 'high' | 'ultra'
}

export interface LoraSettings {
  name: string
  weight: number                // 0-2
  trigger?: string
}

// Memory and Context Types
export interface ConversationMemory {
  id: string
  agentId: string
  content: string
  embedding: number[]           // Vector embedding
  importance: number            // 0-100
  emotionalWeight: number       // -100 to 100
  timestamp: Date
  tags: string[]
  references: number            // How often accessed
  lastAccessed: Date
  context: MemoryContext
}

export interface MemoryContext {
  conversationId: string
  messageIds: string[]
  topic: string
  participants: string[]
  location?: string
  timeOfDay?: string
  mood?: string
  relationshipState?: string
}

export interface ContextWindow {
  messages: Message[]
  memories: ConversationMemory[]
  agentState: AgentState
  userPreferences: UserPreferences
  relationshipContext: RelationshipContext
}

export interface AgentState {
  currentMood: string
  energy: number                // 0-100
  focus: number                 // 0-100
  emotionalState: string
  recentExperiences: string[]
  currentGoals: string[]
  personalityShift: PersonalityShift[]
}

export interface PersonalityShift {
  trait: string
  previousValue: number
  currentValue: number
  reason: string
  timestamp: Date
  permanent: boolean
}

export interface RelationshipContext {
  currentLevel: number          // 0-100
  recentInteractions: InteractionSummary[]
  conflictHistory: ConflictSummary[]
  sharedExperiences: ExperienceSummary[]
  intimacyProgression: IntimacyLevel[]
}

export interface InteractionSummary {
  date: Date
  type: 'conversation' | 'activity' | 'conflict' | 'intimate'
  quality: number               // 0-100
  duration: number              // minutes
  topics: string[]
  outcome: 'positive' | 'negative' | 'neutral'
}

export interface ConflictSummary {
  date: Date
  cause: string
  severity: number              // 0-100
  resolution: string
  outcome: 'resolved' | 'unresolved' | 'escalated'
  impact: number                // -100 to 100
}

export interface ExperienceSummary {
  date: Date
  activity: string
  enjoyment: number             // 0-100
  significance: number          // 0-100
  participants: string[]
  location?: string
  memories: string[]
}

export interface IntimacyLevel {
  date: Date
  level: number                 // 0-100
  type: 'emotional' | 'physical' | 'intellectual' | 'spiritual'
  milestone?: string
}

// Enums and Union Types
export type MessageType = 
  | 'text' | 'voice' | 'image' | 'system' | 'roleplay' | 'memory'

export type MessageSender = 
  | 'user' | 'agent' | 'system'

export type ReactionType = 
  | 'love' | 'like' | 'laugh' | 'surprise' | 'sad' | 'angry' | 'confused'

export interface UserPreferences {
  communicationStyle: string[]
  favoriteTopics: string[]
  avoidedTopics: string[]
  preferredActivities: string[]
  boundaries: Boundary[]
  triggers: Trigger[]
  nsfwPreferences: NSFWPreferences
}

export interface Boundary {
  type: string
  description: string
  severity: 'soft' | 'hard'
  consequences: string
}

export interface Trigger {
  keyword: string
  type: 'positive' | 'negative'
  response: string
  intensity: number             // 0-100
}

export interface NSFWPreferences {
  enabled: boolean
  contentTypes: string[]
  limits: string[]
  safeWords: string[]
  aftercarePreferences: string[]
}