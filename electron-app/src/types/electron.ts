// Electron API types for the renderer process

export interface FileDialogOptions {
  title?: string
  defaultPath?: string
  buttonLabel?: string
  filters?: Array<{
    name: string
    extensions: string[]
  }>
  properties?: Array<
    | 'openFile'
    | 'openDirectory'
    | 'multiSelections'
    | 'showHiddenFiles'
    | 'createDirectory'
    | 'promptToCreate'
    | 'noResolveAliases'
    | 'treatPackageAsDirectory'
    | 'dontAddToRecent'
  >
}

export interface FileDialogResult {
  canceled: boolean
  filePaths: string[]
}

export interface SaveDialogOptions {
  title?: string
  defaultPath?: string
  buttonLabel?: string
  filters?: Array<{
    name: string
    extensions: string[]
  }>
  properties?: Array<
    | 'showHiddenFiles'
    | 'createDirectory'
    | 'treatPackageAsDirectory'
    | 'showOverwriteConfirmation'
    | 'dontAddToRecent'
  >
}

export interface SaveDialogResult {
  canceled: boolean
  filePath?: string
}

export interface FileStats {
  size: number
  isFile: boolean
  isDirectory: boolean
  mtime: Date
  ctime: Date
}

export interface DirectoryItem {
  name: string
  isDirectory: boolean
  path: string
}

export interface ModelInfo {
  name: string
  path: string
  type: string
  size: number
  modified: Date
}

export interface ModelValidation {
  valid: boolean
  modelType: string
  size: number
  extension: string
}

export interface SystemInfo {
  platform: string
  arch: string
  version: string
  versions: NodeJS.ProcessVersions
  cpus: number
  memory: number
  freeMemory: number
  uptime: number
}

export interface BackendResponse {
  success: boolean
  status?: number
  data?: any
  error?: string
}

export interface WindowSize {
  width: number
  height: number
}

export interface MessageDialogOptions {
  type?: 'none' | 'info' | 'error' | 'question' | 'warning'
  buttons?: string[]
  defaultId?: number
  title?: string
  message: string
  detail?: string
  checkboxLabel?: string
  checkboxChecked?: boolean
  icon?: string
  cancelId?: number
  noLink?: boolean
  normalizeAccessKeys?: boolean
}

export interface MessageDialogResult {
  response: number
  checkboxChecked?: boolean
}

// Model types for drag and drop
export type ModelType = 'language' | 'image' | 'lora' | 'voice'

export interface ModelInstallResult {
  success: boolean
  modelPath?: string
  modelName?: string
  modelType?: string
  error?: string
}

// Theme types
export type ThemeType = 'light' | 'dark' | 'system'

// File operation results
export interface FileOperationResult {
  success: boolean
  error?: string
}

export interface FileReadResult extends FileOperationResult {
  content?: string
}

export interface DirectoryListResult extends FileOperationResult {
  items?: DirectoryItem[]
}

export interface FileStatsResult extends FileOperationResult {
  stats?: FileStats
}

export interface ModelListResult extends FileOperationResult {
  models?: ModelInfo[]
}

// Utility types for API responses
export type APIResult<T = any> = {
  success: boolean
  error?: string
} & T

// Global window interface declaration
declare global {
  interface Window {
    electronAPI: {
      // File operations
      selectFile: (options?: any) => Promise<any>
      selectFolder: () => Promise<any>
      saveFile: (options?: any) => Promise<any>
      readFile: (filePath: string) => Promise<{ success: boolean; content?: string; error?: string }>
      writeFile: (filePath: string, content: string) => Promise<{ success: boolean; error?: string }>
      listDirectory: (dirPath: string) => Promise<{ success: boolean; items?: any[]; error?: string }>
      createDirectory: (dirPath: string) => Promise<{ success: boolean; error?: string }>
      deleteFile: (filePath: string) => Promise<{ success: boolean; error?: string }>
      copyFile: (sourcePath: string, destPath: string) => Promise<{ success: boolean; error?: string }>
      moveFile: (sourcePath: string, destPath: string) => Promise<{ success: boolean; error?: string }>
      getFileStats: (filePath: string) => Promise<{ success: boolean; stats?: any; error?: string }>
      fileExists: (path: string) => Promise<boolean>

      // Model management
      installModel: (filePath: string, modelType: string) => Promise<any>
      listModels: (modelType?: string) => Promise<any>
      deleteModel: (modelPath: string) => Promise<any>
      validateModel: (filePath: string) => Promise<any>

      // Backend communication
      backendRequest: (method: string, endpoint: string, data?: any) => Promise<any>
      getBackendUrl: () => Promise<string>

      // App info and paths
      getAppVersion: () => Promise<string>
      getAppPath: (name: string) => Promise<string>
      getModelsPath: () => Promise<string>
      getUserDataPath: () => Promise<string>
      getSystemInfo: () => Promise<SystemInfo>

      // Theme and appearance
      getTheme: () => Promise<'light' | 'dark'>
      setTheme: (theme: 'light' | 'dark' | 'system') => Promise<void>
      onThemeChanged: (callback: (theme: string) => void) => void

      // Window controls
      minimizeWindow: () => Promise<void>
      maximizeWindow: () => Promise<void>
      closeWindow: () => Promise<void>
      isMaximized: () => Promise<boolean>
      setWindowSize: (width: number, height: number) => Promise<void>
      getWindowSize: () => Promise<{ width: number; height: number } | null>

      // External operations
      openExternal: (url: string) => Promise<void>
      showItemInFolder: (fullPath: string) => Promise<void>

      // Dialogs and notifications
      showNotification: (title: string, body: string) => Promise<void>
      showErrorDialog: (title: string, content: string) => Promise<void>
      showMessageDialog: (options: MessageDialogOptions) => Promise<MessageDialogResult>
      showOpenDialog: (options: FileDialogOptions) => Promise<FileDialogResult>
      showSaveDialog: (options: SaveDialogOptions) => Promise<SaveDialogResult>
      showMessageBox: (options: MessageDialogOptions) => Promise<MessageDialogResult>
      
      // App operations
      quit: () => void
      minimize: () => void
      maximize: () => void
      close: () => void
      
      // Development
      openDevTools: () => void
      reload: () => void
      
      // IPC
      invoke: (channel: string, ...args: any[]) => Promise<any>
      send: (channel: string, ...args: any[]) => void
      on: (channel: string, callback: (...args: any[]) => void) => void
      removeAllListeners: (channel: string) => void
    }
  }
}

export {}