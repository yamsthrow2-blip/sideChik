/**
 * Service for interacting with Electron main process
 * Provides a clean interface for all IPC operations
 */

import '../types/electron'

import type {
  FileDialogOptions,
  FileDialogResult,
  SaveDialogOptions,
  SaveDialogResult,
  ModelType,
  ModelInstallResult,
  ModelListResult,
  ModelValidation,
  SystemInfo,
  BackendResponse,
  ThemeType,
  FileOperationResult,
  FileReadResult,
  DirectoryListResult,
  FileStatsResult,
  WindowSize,
  MessageDialogOptions,
  MessageDialogResult
} from '../types/electron'

class ElectronService {
  private get api() {
    if (!window.electronAPI) {
      throw new Error('Electron API not available. Make sure you are running in Electron.')
    }
    return window.electronAPI
  }

  // Fallback for web mode - direct backend communication
  private async webBackendRequest(method: string, endpoint: string, data?: any): Promise<BackendResponse> {
    const baseUrl = 'http://localhost:8000'
    const url = `${baseUrl}${endpoint}`
    
    try {
      const response = await fetch(url, {
        method,
        headers: {
          'Content-Type': 'application/json',
        },
        body: data ? JSON.stringify(data) : undefined,
      })
      
      const result = await response.json()
      return {
        success: response.ok,
        data: result,
        error: response.ok ? undefined : result.detail || 'Request failed'
      }
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Network error'
      }
    }
  }

  // File Dialog Operations
  async selectFile(options?: FileDialogOptions): Promise<FileDialogResult> {
    return await this.api.selectFile(options)
  }

  async selectFolder(): Promise<FileDialogResult> {
    return await this.api.selectFolder()
  }

  async saveFile(options?: SaveDialogOptions): Promise<SaveDialogResult> {
    return await this.api.saveFile(options)
  }

  // File System Operations
  async readFile(filePath: string): Promise<FileReadResult> {
    return await this.api.readFile(filePath)
  }

  async writeFile(filePath: string, content: string): Promise<FileOperationResult> {
    return await this.api.writeFile(filePath, content)
  }

  async listDirectory(dirPath: string): Promise<DirectoryListResult> {
    return await this.api.listDirectory(dirPath)
  }

  async createDirectory(dirPath: string): Promise<FileOperationResult> {
    return await this.api.createDirectory(dirPath)
  }

  async deleteFile(filePath: string): Promise<FileOperationResult> {
    return await this.api.deleteFile(filePath)
  }

  async copyFile(sourcePath: string, destPath: string): Promise<FileOperationResult> {
    return await this.api.copyFile(sourcePath, destPath)
  }

  async moveFile(sourcePath: string, destPath: string): Promise<FileOperationResult> {
    return await this.api.moveFile(sourcePath, destPath)
  }

  async getFileStats(filePath: string): Promise<FileStatsResult> {
    return await this.api.getFileStats(filePath)
  }

  // Model Management
  async installModel(filePath: string, modelType: ModelType): Promise<ModelInstallResult> {
    return await this.api.installModel(filePath, modelType)
  }

  async listModels(modelType?: ModelType): Promise<ModelListResult> {
    return await this.api.listModels(modelType)
  }

  async deleteModel(modelPath: string): Promise<FileOperationResult> {
    return await this.api.deleteModel(modelPath)
  }

  async validateModel(filePath: string): Promise<ModelValidation & FileOperationResult> {
    return await this.api.validateModel(filePath)
  }

  // Drag and Drop Model Installation
  async handleModelDrop(files: FileList): Promise<ModelInstallResult[]> {
    const results: ModelInstallResult[] = []
    
    for (let i = 0; i < files.length; i++) {
      const file = files[i]
      
      // In web mode, we can't access file.path, so we'll use file.name
      const filePath = (file as any).path || file.name
      
      // Validate the model first
      const validation = await this.validateModel(filePath)
      
      if (validation.success && validation.valid) {
        // Install the model
        const result = await this.installModel(filePath, validation.modelType as ModelType)
        results.push(result)
      } else {
        results.push({
          success: false,
          error: `Invalid model file: ${file.name}`
        })
      }
    }
    
    return results
  }

  // Backend Communication
  async backendRequest(method: string, endpoint: string, data?: any): Promise<BackendResponse> {
    if (this.isElectron) {
      return await this.api.backendRequest(method, endpoint, data)
    } else {
      return await this.webBackendRequest(method, endpoint, data)
    }
  }

  async getBackendUrl(): Promise<string> {
    if (this.isElectron) {
      return await this.api.getBackendUrl()
    } else {
      return 'http://localhost:8000'
    }
  }

  // Convenience methods for common backend requests
  async get(endpoint: string): Promise<BackendResponse> {
    return await this.backendRequest('GET', endpoint)
  }

  async post(endpoint: string, data?: any): Promise<BackendResponse> {
    return await this.backendRequest('POST', endpoint, data)
  }

  async put(endpoint: string, data?: any): Promise<BackendResponse> {
    return await this.backendRequest('PUT', endpoint, data)
  }

  async delete(endpoint: string): Promise<BackendResponse> {
    return await this.backendRequest('DELETE', endpoint)
  }

  // App Information
  async getAppVersion(): Promise<string> {
    return await this.api.getAppVersion()
  }

  async getAppPath(name: string): Promise<string> {
    return await this.api.getAppPath(name)
  }

  async getModelsPath(): Promise<string> {
    return await this.api.getModelsPath()
  }

  async getUserDataPath(): Promise<string> {
    return await this.api.getUserDataPath()
  }

  async getSystemInfo(): Promise<SystemInfo> {
    return await this.api.getSystemInfo()
  }

  // Theme Management
  async getTheme(): Promise<ThemeType> {
    return await this.api.getTheme()
  }

  async setTheme(theme: ThemeType): Promise<void> {
    return await this.api.setTheme(theme)
  }

  onThemeChanged(callback: (theme: ThemeType) => void): void {
    this.api.onThemeChanged(callback)
  }

  // Window Controls
  async minimizeWindow(): Promise<void> {
    return await this.api.minimizeWindow()
  }

  async maximizeWindow(): Promise<void> {
    return await this.api.maximizeWindow()
  }

  async closeWindow(): Promise<void> {
    return await this.api.closeWindow()
  }

  async isMaximized(): Promise<boolean> {
    return await this.api.isMaximized()
  }

  async setWindowSize(width: number, height: number): Promise<void> {
    return await this.api.setWindowSize(width, height)
  }

  async getWindowSize(): Promise<WindowSize | null> {
    return await this.api.getWindowSize()
  }

  // External Operations
  async openExternal(url: string): Promise<void> {
    return await this.api.openExternal(url)
  }

  async showItemInFolder(fullPath: string): Promise<void> {
    return await this.api.showItemInFolder(fullPath)
  }

  // Notifications and Dialogs
  async showNotification(title: string, body: string): Promise<void> {
    return await this.api.showNotification(title, body)
  }

  async showErrorDialog(title: string, content: string): Promise<void> {
    if (this.isElectron) {
      return await this.api.showErrorDialog(title, content)
    } else {
      // Fallback for web mode
      console.error(`${title}: ${content}`)
      alert(`${title}: ${content}`)
    }
  }

  async showMessageDialog(options: MessageDialogOptions): Promise<MessageDialogResult> {
    return await this.api.showMessageDialog(options)
  }

  async showConfirmDialog(message: string, title = 'Confirm'): Promise<boolean> {
    const result = await this.showMessageDialog({
      type: 'question',
      buttons: ['Yes', 'No'],
      defaultId: 0,
      title,
      message
    })
    return result.response === 0
  }

  async showInfoDialog(message: string, title = 'Information'): Promise<void> {
    await this.showMessageDialog({
      type: 'info',
      buttons: ['OK'],
      title,
      message
    })
  }

  async showWarningDialog(message: string, title = 'Warning'): Promise<void> {
    await this.showMessageDialog({
      type: 'warning',
      buttons: ['OK'],
      title,
      message
    })
  }

  // Utility Methods
  removeAllListeners(channel: string): void {
    this.api.removeAllListeners(channel)
  }

  // Check if running in Electron
  get isElectron(): boolean {
    return typeof window !== 'undefined' && !!window.electronAPI
  }

  // Model file filters for dialogs
  get modelFileFilters() {
    return [
      {
        name: 'All Model Files',
        extensions: ['gguf', 'bin', 'safetensors', 'onnx', 'pt', 'pth']
      },
      {
        name: 'GGUF Models',
        extensions: ['gguf']
      },
      {
        name: 'Safetensors Models',
        extensions: ['safetensors']
      },
      {
        name: 'Binary Models',
        extensions: ['bin']
      },
      {
        name: 'ONNX Models',
        extensions: ['onnx']
      },
      {
        name: 'PyTorch Models',
        extensions: ['pt', 'pth']
      }
    ]
  }
}

// Create and export a singleton instance
export const electronService = new ElectronService()
export default electronService