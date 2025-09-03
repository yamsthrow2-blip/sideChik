import { contextBridge, ipcRenderer } from 'electron'

// Define the API interface
export interface ElectronAPI {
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
  getSystemInfo: () => Promise<any>

  // Theme and appearance
  getTheme: () => Promise<'light' | 'dark'>
  setTheme: (theme: 'light' | 'dark' | 'system') => Promise<void>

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

  // Notifications and dialogs
  showNotification: (title: string, body: string) => Promise<void>
  showErrorDialog: (title: string, content: string) => Promise<void>
  showMessageDialog: (options: any) => Promise<any>

  // Event listeners
  onThemeChanged: (callback: (theme: 'light' | 'dark') => void) => void
  removeAllListeners: (channel: string) => void
}

// Create the API object
const electronAPI: ElectronAPI = {
  // File operations
  selectFile: (options) => ipcRenderer.invoke('select-file', options),
  selectFolder: () => ipcRenderer.invoke('select-folder'),
  saveFile: (options) => ipcRenderer.invoke('save-file', options),
  readFile: (filePath) => ipcRenderer.invoke('read-file', filePath),
  writeFile: (filePath, content) => ipcRenderer.invoke('write-file', filePath, content),
  listDirectory: (dirPath) => ipcRenderer.invoke('list-directory', dirPath),
  createDirectory: (dirPath) => ipcRenderer.invoke('create-directory', dirPath),
  deleteFile: (filePath) => ipcRenderer.invoke('delete-file', filePath),
  copyFile: (sourcePath, destPath) => ipcRenderer.invoke('copy-file', sourcePath, destPath),
  moveFile: (sourcePath, destPath) => ipcRenderer.invoke('move-file', sourcePath, destPath),
  getFileStats: (filePath) => ipcRenderer.invoke('get-file-stats', filePath),

  // Model management
  installModel: (filePath, modelType) => ipcRenderer.invoke('install-model', filePath, modelType),
  listModels: (modelType) => ipcRenderer.invoke('list-models', modelType),
  deleteModel: (modelPath) => ipcRenderer.invoke('delete-model', modelPath),
  validateModel: (filePath) => ipcRenderer.invoke('validate-model', filePath),

  // Backend communication
  backendRequest: (method, endpoint, data) => ipcRenderer.invoke('backend-request', method, endpoint, data),
  getBackendUrl: () => ipcRenderer.invoke('get-backend-url'),

  // App info and paths
  getAppVersion: () => ipcRenderer.invoke('get-app-version'),
  getAppPath: (name) => ipcRenderer.invoke('get-app-path', name),
  getModelsPath: () => ipcRenderer.invoke('get-models-path'),
  getUserDataPath: () => ipcRenderer.invoke('get-user-data-path'),
  getSystemInfo: () => ipcRenderer.invoke('get-system-info'),

  // Theme and appearance
  getTheme: () => ipcRenderer.invoke('get-theme'),
  setTheme: (theme) => ipcRenderer.invoke('set-theme', theme),

  // Window controls
  minimizeWindow: () => ipcRenderer.invoke('minimize-window'),
  maximizeWindow: () => ipcRenderer.invoke('maximize-window'),
  closeWindow: () => ipcRenderer.invoke('close-window'),
  isMaximized: () => ipcRenderer.invoke('is-maximized'),
  setWindowSize: (width, height) => ipcRenderer.invoke('set-window-size', width, height),
  getWindowSize: () => ipcRenderer.invoke('get-window-size'),

  // External operations
  openExternal: (url) => ipcRenderer.invoke('open-external', url),
  showItemInFolder: (fullPath) => ipcRenderer.invoke('show-item-in-folder', fullPath),

  // Notifications and dialogs
  showNotification: (title, body) => ipcRenderer.invoke('show-notification', title, body),
  showErrorDialog: (title, content) => ipcRenderer.invoke('show-error-dialog', title, content),
  showMessageDialog: (options) => ipcRenderer.invoke('show-message-dialog', options),

  // Event listeners
  onThemeChanged: (callback) => {
    ipcRenderer.on('theme-changed', (_, theme) => callback(theme))
  },
  removeAllListeners: (channel) => {
    ipcRenderer.removeAllListeners(channel)
  }
}

// Expose the API to the renderer process
contextBridge.exposeInMainWorld('electronAPI', electronAPI)

// Also expose it as a global type for TypeScript
declare global {
  interface Window {
    electronAPI: ElectronAPI
  }
}