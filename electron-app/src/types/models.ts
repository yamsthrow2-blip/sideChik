// Model Management Types
export interface ModelInfo {
  id: string
  name: string
  type: ModelType
  format: ModelFormat
  path: string
  size: number                  // bytes
  description?: string
  version?: string
  author?: string
  license?: string
  tags: string[]
  isActive: boolean
  isDefault: boolean
  downloadUrl?: string
  installedAt: Date
  lastUsed?: Date
  usageCount: number
  performance: ModelPerformance
  compatibility: ModelCompatibility
  metadata: ModelMetadata
}

export interface ModelPerformance {
  averageLoadTime: number       // milliseconds
  averageInferenceTime: number  // milliseconds
  memoryUsage: number           // MB
  gpuUsage?: number             // MB
  qualityScore?: number         // 0-100
  speedScore?: number           // 0-100
  benchmarkResults?: BenchmarkResult[]
}

export interface ModelCompatibility {
  minRam: number                // GB
  minVram?: number              // GB
  supportedOS: string[]
  requiredLibraries: string[]
  gpuRequired: boolean
  cpuArchitecture: string[]
}

export interface ModelMetadata {
  trainingData?: string
  parameters?: number           // Model parameter count
  contextLength?: number        // Maximum context length
  languages?: string[]
  specializations?: string[]
  nsfwCapable?: boolean
  uncensored?: boolean
  finetunedFor?: string[]
  baseModel?: string
  quantization?: string
  precision?: string
}

export interface BenchmarkResult {
  testName: string
  score: number
  unit: string
  timestamp: Date
  systemInfo: SystemInfo
}

export interface SystemInfo {
  cpu: string
  gpu?: string
  ram: number                   // GB
  os: string
  pythonVersion: string
  torchVersion?: string
}

// Model Validation
export interface ModelValidationResult {
  isValid: boolean
  type?: ModelType
  format?: ModelFormat
  size?: number
  errors: ValidationError[]
  warnings: ValidationWarning[]
  recommendations: string[]
  estimatedPerformance?: PerformanceEstimate
}

export interface ValidationError {
  code: string
  message: string
  severity: 'error' | 'warning' | 'info'
  field?: string
}

export interface ValidationWarning {
  code: string
  message: string
  suggestion?: string
}

export interface PerformanceEstimate {
  loadTime: number              // milliseconds
  inferenceTime: number         // milliseconds
  memoryUsage: number           // MB
  compatibility: number         // 0-100
}

// Model Configuration
export interface ModelConfig {
  language: LanguageModelConfig
  image: ImageModelConfig
  voice: VoiceModelConfig
  embedding: EmbeddingModelConfig
}

export interface LanguageModelConfig {
  defaultModel: string
  models: LanguageModelSettings[]
  globalSettings: LanguageGlobalSettings
}

export interface LanguageModelSettings {
  modelId: string
  contextLength: number
  temperature: number           // 0-2
  topP: number                  // 0-1
  topK: number
  repeatPenalty: number         // 0-2
  maxTokens: number
  stopSequences: string[]
  systemPrompt?: string
  personalityPrompt?: string
  nsfwEnabled: boolean
  useGpu: boolean
  gpuLayers?: number
  threads?: number
}

export interface LanguageGlobalSettings {
  defaultTemperature: number
  defaultTopP: number
  defaultMaxTokens: number
  enableMemoryContext: boolean
  maxContextMemories: number
  personalityConsistency: number // 0-100
  responseFiltering: boolean
  nsfwFiltering: boolean
}

export interface ImageModelConfig {
  defaultModel: string
  models: ImageModelSettings[]
  globalSettings: ImageGlobalSettings
}

export interface ImageModelSettings {
  modelId: string
  width: number
  height: number
  steps: number
  guidanceScale: number         // 1-30
  sampler: string
  scheduler: string
  enableNSFW: boolean
  safetyChecker: boolean
  useGpu: boolean
  precision: 'fp16' | 'fp32'
  enableXformers: boolean
  loraSettings: LoraConfig[]
}

export interface ImageGlobalSettings {
  defaultWidth: number
  defaultHeight: number
  defaultSteps: number
  defaultGuidanceScale: number
  qualityPreset: 'draft' | 'standard' | 'high' | 'ultra'
  batchSize: number
  enableUpscaling: boolean
  upscaleModel?: string
  watermarkEnabled: boolean
  metadataEnabled: boolean
}

export interface LoraConfig {
  name: string
  path: string
  weight: number                // 0-2
  triggerWords: string[]
  category: string
  description?: string
  enabled: boolean
}

export interface VoiceModelConfig {
  sttModel: string
  ttsModel: string
  models: VoiceModelSettings[]
  globalSettings: VoiceGlobalSettings
}

export interface VoiceModelSettings {
  modelId: string
  type: 'stt' | 'tts'
  language: string
  voiceId?: string
  speed: number                 // 0.5-2.0
  pitch: number                 // -1 to 1
  volume: number                // 0-1
  quality: 'low' | 'medium' | 'high'
  useGpu: boolean
}

export interface VoiceGlobalSettings {
  defaultSpeed: number
  defaultPitch: number
  defaultVolume: number
  noiseReduction: boolean
  autoGainControl: boolean
  echoCancellation: boolean
  voiceActivityDetection: boolean
  silenceThreshold: number      // 0-100
}

export interface EmbeddingModelConfig {
  defaultModel: string
  models: EmbeddingModelSettings[]
  globalSettings: EmbeddingGlobalSettings
}

export interface EmbeddingModelSettings {
  modelId: string
  dimensions: number
  maxSequenceLength: number
  useGpu: boolean
  batchSize: number
  normalization: boolean
}

export interface EmbeddingGlobalSettings {
  similarityThreshold: number   // 0-1
  maxResults: number
  enableCaching: boolean
  cacheSize: number             // MB
}

// Model Download and Installation
export interface ModelDownload {
  id: string
  modelInfo: ModelInfo
  status: DownloadStatus
  progress: number              // 0-100
  downloadedBytes: number
  totalBytes: number
  speed: number                 // bytes/second
  eta: number                   // seconds
  startedAt: Date
  completedAt?: Date
  error?: string
  retryCount: number
  maxRetries: number
}

export interface ModelInstallation {
  id: string
  modelId: string
  status: InstallationStatus
  progress: number              // 0-100
  currentStep: string
  steps: InstallationStep[]
  startedAt: Date
  completedAt?: Date
  error?: string
  logs: string[]
}

export interface InstallationStep {
  name: string
  description: string
  completed: boolean
  progress: number              // 0-100
  error?: string
}

// Model Repository Integration
export interface ModelRepository {
  name: string
  url: string
  type: 'huggingface' | 'civitai' | 'local' | 'custom'
  apiKey?: string
  enabled: boolean
  categories: string[]
  searchFilters: RepositoryFilter[]
}

export interface RepositoryFilter {
  name: string
  type: 'category' | 'tag' | 'author' | 'license' | 'size'
  values: string[]
  multiSelect: boolean
}

export interface ModelSearchResult {
  id: string
  name: string
  description: string
  author: string
  repository: string
  downloadUrl: string
  size: number
  rating?: number
  downloads?: number
  tags: string[]
  license: string
  lastUpdated: Date
  thumbnailUrl?: string
  modelType: ModelType
  compatibility: ModelCompatibility
}

export interface ModelSearchQuery {
  query?: string
  type?: ModelType
  category?: string
  tags?: string[]
  author?: string
  minRating?: number
  maxSize?: number
  sortBy: 'relevance' | 'rating' | 'downloads' | 'updated' | 'size'
  sortOrder: 'asc' | 'desc'
  limit: number
  offset: number
}

// Enums and Union Types
export type ModelType = 
  | 'language' | 'image' | 'lora' | 'voice_stt' | 'voice_tts' 
  | 'embedding' | 'upscaler' | 'controlnet' | 'vae'

export type ModelFormat = 
  | 'gguf' | 'safetensors' | 'bin' | 'ckpt' | 'onnx' | 'tflite' | 'pytorch'

export type DownloadStatus = 
  | 'pending' | 'downloading' | 'paused' | 'completed' | 'failed' | 'cancelled'

export type InstallationStatus = 
  | 'pending' | 'installing' | 'completed' | 'failed' | 'cancelled'

// Model Management Operations
export interface ModelOperation {
  id: string
  type: ModelOperationType
  modelId: string
  status: OperationStatus
  progress: number              // 0-100
  startedAt: Date
  completedAt?: Date
  error?: string
  result?: any
}

export type ModelOperationType = 
  | 'download' | 'install' | 'uninstall' | 'update' | 'validate' 
  | 'benchmark' | 'optimize' | 'convert' | 'quantize'

export type OperationStatus = 
  | 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'

// Model Optimization
export interface ModelOptimization {
  modelId: string
  optimizations: OptimizationType[]
  settings: OptimizationSettings
  estimatedImprovement: PerformanceImprovement
}

export type OptimizationType = 
  | 'quantization' | 'pruning' | 'distillation' | 'compilation' | 'caching'

export interface OptimizationSettings {
  quantization?: QuantizationSettings
  pruning?: PruningSettings
  compilation?: CompilationSettings
  caching?: CachingSettings
}

export interface QuantizationSettings {
  precision: 'int8' | 'int4' | 'fp16'
  calibrationDataset?: string
  preserveAccuracy: boolean
}

export interface PruningSettings {
  sparsity: number              // 0-1
  structured: boolean
  gradual: boolean
}

export interface CompilationSettings {
  backend: 'tensorrt' | 'onnx' | 'openvino' | 'tvm'
  optimizationLevel: number     // 0-3
  targetDevice: string
}

export interface CachingSettings {
  enableKVCache: boolean
  cacheSize: number             // MB
  persistentCache: boolean
}

export interface PerformanceImprovement {
  speedIncrease: number         // percentage
  memoryReduction: number       // percentage
  accuracyLoss: number          // percentage
  sizeReduction: number         // percentage
}