import { app, BrowserWindow, ipcMain, dialog, shell, nativeTheme } from 'electron'
import { join } from 'path'
import { spawn, ChildProcess } from 'child_process'
import { existsSync, promises as fs, createReadStream, createWriteStream } from 'fs'
import { pipeline } from 'stream/promises'
import * as path from 'path'
import * as os from 'os'

class AIGirlfriendApp {
  private mainWindow: BrowserWindow | null = null
  private backendProcess: ChildProcess | null = null
  private isDev = process.env.NODE_ENV === 'development'
  private backendUrl = 'http://127.0.0.1:8000'
  private backendStartupTimeout = 30000 // 30 seconds
  private appDataPath: string
  private modelsPath: string
  private userDataPath: string

  constructor() {
    // Initialize paths
    this.appDataPath = app.getPath('userData')
    this.modelsPath = join(this.appDataPath, 'models')
    this.userDataPath = join(this.appDataPath, 'data')
    
    this.setupApp()
    this.ensureDirectories()
  }

  private async ensureDirectories() {
    // Create necessary directories
    const directories = [
      this.modelsPath,
      this.userDataPath,
      join(this.modelsPath, 'language'),
      join(this.modelsPath, 'image'),
      join(this.modelsPath, 'lora'),
      join(this.modelsPath, 'voice'),
      join(this.userDataPath, 'agents'),
      join(this.userDataPath, 'conversations'),
      join(this.userDataPath, 'generated'),
      join(this.userDataPath, 'database')
    ]

    for (const dir of directories) {
      try {
        await fs.mkdir(dir, { recursive: true })
      } catch (error) {
        console.error(`Failed to create directory ${dir}:`, error)
      }
    }
  }

  private setupApp() {
    app.whenReady().then(() => {
      this.createWindow()
      this.startBackend()
      this.setupIPC()
    })

    app.on('window-all-closed', () => {
      this.cleanup()
      if (process.platform !== 'darwin') {
        app.quit()
      }
    })

    app.on('activate', () => {
      if (BrowserWindow.getAllWindows().length === 0) {
        this.createWindow()
      }
    })

    app.on('before-quit', () => {
      this.cleanup()
    })
  }

  private createWindow() {
    this.mainWindow = new BrowserWindow({
      width: 1400,
      height: 900,
      minWidth: 1200,
      minHeight: 800,
      webPreferences: {
        nodeIntegration: false,
        contextIsolation: true,
        preload: join(__dirname, '../preload/preload.js'),
      },
      icon: join(__dirname, '../../assets/icon.png'),
      titleBarStyle: 'default',
      show: false,
    })

    // Load the app
    if (this.isDev) {
      this.mainWindow.loadURL('http://localhost:3000')
      this.mainWindow.webContents.openDevTools()
    } else {
      this.mainWindow.loadFile(join(__dirname, '../renderer/index.html'))
    }

    this.mainWindow.once('ready-to-show', () => {
      this.mainWindow?.show()
    })

    // Handle external links
    this.mainWindow.webContents.setWindowOpenHandler(({ url }) => {
      shell.openExternal(url)
      return { action: 'deny' }
    })
  }

  private async startBackend() {
    if (this.isDev) {
      // In development, backend is started separately
      // Wait for backend to be available
      await this.waitForBackend()
      return
    }

    // In production, start the packaged backend
    const backendPath = join(process.resourcesPath, 'backend', 'main.exe')
    
    if (existsSync(backendPath)) {
      this.backendProcess = spawn(backendPath, [], {
        stdio: 'pipe',
        cwd: join(process.resourcesPath, 'backend'),
        env: {
          ...process.env,
          MODELS_PATH: this.modelsPath,
          DATA_PATH: this.userDataPath
        }
      })

      this.backendProcess.on('error', (error) => {
        console.error('Backend process error:', error)
        this.showBackendError('Failed to start backend process')
      })

      this.backendProcess.on('exit', (code) => {
        console.log('Backend process exited with code:', code)
        if (code !== 0) {
          this.showBackendError(`Backend process exited with code ${code}`)
        }
      })

      // Wait for backend to be ready
      await this.waitForBackend()
    } else {
      this.showBackendError('Backend executable not found')
    }
  }

  private async waitForBackend(): Promise<void> {
    const startTime = Date.now()
    
    while (Date.now() - startTime < this.backendStartupTimeout) {
      try {
        const response = await fetch(`${this.backendUrl}/api/health`)
        if (response.ok) {
          console.log('Backend is ready')
          return
        }
      } catch (error) {
        // Backend not ready yet, continue waiting
      }
      
      await new Promise(resolve => setTimeout(resolve, 1000))
    }
    
    throw new Error('Backend startup timeout')
  }

  private showBackendError(message: string) {
    dialog.showErrorBox('Backend Error', message)
  }

  private setupIPC() {
    // File operations
    ipcMain.handle('select-file', async (event, options) => {
      const result = await dialog.showOpenDialog(this.mainWindow!, options)
      return result
    })

    ipcMain.handle('select-folder', async () => {
      const result = await dialog.showOpenDialog(this.mainWindow!, {
        properties: ['openDirectory']
      })
      return result
    })

    ipcMain.handle('save-file', async (event, options) => {
      const result = await dialog.showSaveDialog(this.mainWindow!, options)
      return result
    })

    // Model management
    ipcMain.handle('install-model', async (event, filePath: string, modelType: string) => {
      return await this.installModel(filePath, modelType)
    })

    ipcMain.handle('list-models', async (event, modelType?: string) => {
      return await this.listModels(modelType)
    })

    ipcMain.handle('delete-model', async (event, modelPath: string) => {
      return await this.deleteModel(modelPath)
    })

    ipcMain.handle('validate-model', async (event, filePath: string) => {
      return await this.validateModel(filePath)
    })

    // File system operations
    ipcMain.handle('read-file', async (event, filePath: string) => {
      try {
        const content = await fs.readFile(filePath, 'utf-8')
        return { success: true, content }
      } catch (error) {
        return { success: false, error: (error as Error).message }
      }
    })

    ipcMain.handle('write-file', async (event, filePath: string, content: string) => {
      try {
        await fs.writeFile(filePath, content, 'utf-8')
        return { success: true }
      } catch (error) {
        return { success: false, error: (error as Error).message }
      }
    })

    ipcMain.handle('list-directory', async (event, dirPath: string) => {
      try {
        const items = await fs.readdir(dirPath, { withFileTypes: true })
        const result = items.map(item => ({
          name: item.name,
          isDirectory: item.isDirectory(),
          path: join(dirPath, item.name)
        }))
        return { success: true, items: result }
      } catch (error) {
        return { success: false, error: (error as Error).message }
      }
    })

    ipcMain.handle('create-directory', async (event, dirPath: string) => {
      try {
        await fs.mkdir(dirPath, { recursive: true })
        return { success: true }
      } catch (error) {
        return { success: false, error: (error as Error).message }
      }
    })

    ipcMain.handle('delete-file', async (event, filePath: string) => {
      try {
        await fs.unlink(filePath)
        return { success: true }
      } catch (error) {
        return { success: false, error: (error as Error).message }
      }
    })

    ipcMain.handle('copy-file', async (event, sourcePath: string, destPath: string) => {
      try {
        await fs.copyFile(sourcePath, destPath)
        return { success: true }
      } catch (error) {
        return { success: false, error: (error as Error).message }
      }
    })

    ipcMain.handle('move-file', async (event, sourcePath: string, destPath: string) => {
      try {
        await fs.rename(sourcePath, destPath)
        return { success: true }
      } catch (error) {
        return { success: false, error: (error as Error).message }
      }
    })

    ipcMain.handle('get-file-stats', async (event, filePath: string) => {
      try {
        const stats = await fs.stat(filePath)
        return {
          success: true,
          stats: {
            size: stats.size,
            isFile: stats.isFile(),
            isDirectory: stats.isDirectory(),
            mtime: stats.mtime,
            ctime: stats.ctime
          }
        }
      } catch (error) {
        return { success: false, error: (error as Error).message }
      }
    })

    // Backend communication
    ipcMain.handle('backend-request', async (event, method: string, endpoint: string, data?: any) => {
      return await this.makeBackendRequest(method, endpoint, data)
    })

    ipcMain.handle('get-backend-url', () => {
      return this.backendUrl
    })

    // App info and paths
    ipcMain.handle('get-app-version', () => {
      return app.getVersion()
    })

    ipcMain.handle('get-app-path', (event, name) => {
      return app.getPath(name as any)
    })

    ipcMain.handle('get-models-path', () => {
      return this.modelsPath
    })

    ipcMain.handle('get-user-data-path', () => {
      return this.userDataPath
    })

    ipcMain.handle('get-system-info', () => {
      return {
        platform: process.platform,
        arch: process.arch,
        version: process.version,
        versions: process.versions,
        cpus: os.cpus().length,
        memory: os.totalmem(),
        freeMemory: os.freemem(),
        uptime: os.uptime()
      }
    })

    // Theme and appearance
    ipcMain.handle('get-theme', () => {
      return nativeTheme.shouldUseDarkColors ? 'dark' : 'light'
    })

    ipcMain.handle('set-theme', (event, theme: 'light' | 'dark' | 'system') => {
      nativeTheme.themeSource = theme
    })

    // Listen for theme changes
    nativeTheme.on('updated', () => {
      const theme = nativeTheme.shouldUseDarkColors ? 'dark' : 'light'
      this.mainWindow?.webContents.send('theme-changed', theme)
    })

    // Window controls
    ipcMain.handle('minimize-window', () => {
      this.mainWindow?.minimize()
    })

    ipcMain.handle('maximize-window', () => {
      if (this.mainWindow?.isMaximized()) {
        this.mainWindow.unmaximize()
      } else {
        this.mainWindow?.maximize()
      }
    })

    ipcMain.handle('close-window', () => {
      this.mainWindow?.close()
    })

    ipcMain.handle('is-maximized', () => {
      return this.mainWindow?.isMaximized() || false
    })

    ipcMain.handle('set-window-size', (event, width: number, height: number) => {
      this.mainWindow?.setSize(width, height)
    })

    ipcMain.handle('get-window-size', () => {
      const size = this.mainWindow?.getSize()
      return size ? { width: size[0], height: size[1] } : null
    })

    // External links
    ipcMain.handle('open-external', async (event, url: string) => {
      await shell.openExternal(url)
    })

    ipcMain.handle('show-item-in-folder', (event, fullPath: string) => {
      shell.showItemInFolder(fullPath)
    })

    // Notifications
    ipcMain.handle('show-notification', (event, title: string, body: string) => {
      const notification = new Notification(title, { body })
      // Notification shows automatically when created in Electron
    })

    // Error dialogs
    ipcMain.handle('show-error-dialog', (event, title: string, content: string) => {
      dialog.showErrorBox(title, content)
    })

    ipcMain.handle('show-message-dialog', async (event, options: any) => {
      const result = await dialog.showMessageBox(this.mainWindow!, options)
      return result
    })
  }

  // Model management methods
  private async installModel(filePath: string, modelType: string): Promise<any> {
    try {
      const fileName = path.basename(filePath)
      const destDir = join(this.modelsPath, modelType)
      const destPath = join(destDir, fileName)

      // Ensure destination directory exists
      await fs.mkdir(destDir, { recursive: true })

      // Copy file to models directory
      await pipeline(
        createReadStream(filePath),
        createWriteStream(destPath)
      )

      return {
        success: true,
        modelPath: destPath,
        modelName: fileName,
        modelType
      }
    } catch (error) {
      return {
        success: false,
        error: (error as Error).message
      }
    }
  }

  private async listModels(modelType?: string): Promise<any> {
    try {
      const models: any[] = []
      const searchDirs = modelType 
        ? [join(this.modelsPath, modelType)]
        : [
            join(this.modelsPath, 'language'),
            join(this.modelsPath, 'image'),
            join(this.modelsPath, 'lora'),
            join(this.modelsPath, 'voice')
          ]

      for (const dir of searchDirs) {
        try {
          const items = await fs.readdir(dir, { withFileTypes: true })
          const dirType = path.basename(dir)
          
          for (const item of items) {
            if (item.isFile()) {
              const filePath = join(dir, item.name)
              const stats = await fs.stat(filePath)
              
              models.push({
                name: item.name,
                path: filePath,
                type: dirType,
                size: stats.size,
                modified: stats.mtime
              })
            }
          }
        } catch (error) {
          // Directory doesn't exist or can't be read, skip
        }
      }

      return { success: true, models }
    } catch (error) {
      return { success: false, error: (error as Error).message }
    }
  }

  private async deleteModel(modelPath: string): Promise<any> {
    try {
      await fs.unlink(modelPath)
      return { success: true }
    } catch (error) {
      return { success: false, error: (error as Error).message }
    }
  }

  private async validateModel(filePath: string): Promise<any> {
    try {
      const stats = await fs.stat(filePath)
      const ext = path.extname(filePath).toLowerCase()
      
      // Basic validation based on file extension and size
      const validExtensions = ['.gguf', '.bin', '.safetensors', '.onnx', '.pt', '.pth']
      const isValidExtension = validExtensions.includes(ext)
      const isValidSize = stats.size > 1024 * 1024 // At least 1MB
      
      let modelType = 'unknown'
      if (ext === '.gguf') modelType = 'language'
      else if (ext === '.safetensors' || ext === '.bin') modelType = 'image'
      else if (ext === '.onnx') modelType = 'voice'

      return {
        success: true,
        valid: isValidExtension && isValidSize,
        modelType,
        size: stats.size,
        extension: ext
      }
    } catch (error) {
      return { success: false, error: (error as Error).message }
    }
  }

  // Backend communication
  private async makeBackendRequest(method: string, endpoint: string, data?: any): Promise<any> {
    try {
      const url = `${this.backendUrl}${endpoint}`
      const options: RequestInit = {
        method: method.toUpperCase(),
        headers: {
          'Content-Type': 'application/json'
        }
      }

      if (data && (method.toLowerCase() === 'post' || method.toLowerCase() === 'put')) {
        options.body = JSON.stringify(data)
      }

      const response = await fetch(url, options)
      const result = await response.json()

      return {
        success: response.ok,
        status: response.status,
        data: result
      }
    } catch (error) {
      return {
        success: false,
        error: (error as Error).message
      }
    }
  }

  private cleanup() {
    if (this.backendProcess) {
      this.backendProcess.kill()
      this.backendProcess = null
    }
  }
}

// Create the application
new AIGirlfriendApp()