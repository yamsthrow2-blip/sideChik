/**
 * Main process updater handler for AI Girlfriend Assistant
 * Handles auto-updates using electron-updater
 */

import { app, ipcMain, BrowserWindow, dialog } from 'electron';
import { autoUpdater } from 'electron-updater';
import * as path from 'path';
import * as fs from 'fs';
import axios from 'axios';

export interface UpdateSettings {
    autoCheck: boolean;
    autoDownload: boolean;
    autoInstall: boolean;
    includePrerelease: boolean;
}

export class UpdaterManager {
    private mainWindow: BrowserWindow | null = null;
    private settings: UpdateSettings;
    private updateCheckInterval: NodeJS.Timeout | null = null;
    
    constructor() {
        this.settings = this.loadSettings();
        this.setupAutoUpdater();
        this.setupIpcHandlers();
    }
    
    public setMainWindow(window: BrowserWindow) {
        this.mainWindow = window;
    }
    
    private loadSettings(): UpdateSettings {
        const settingsPath = path.join(app.getPath('userData'), 'update-settings.json');
        
        try {
            if (fs.existsSync(settingsPath)) {
                const data = fs.readFileSync(settingsPath, 'utf8');
                return { ...this.getDefaultSettings(), ...JSON.parse(data) };
            }
        } catch (error) {
            console.error('Failed to load update settings:', error);
        }
        
        return this.getDefaultSettings();
    }
    
    private saveSettings() {
        const settingsPath = path.join(app.getPath('userData'), 'update-settings.json');
        
        try {
            fs.writeFileSync(settingsPath, JSON.stringify(this.settings, null, 2));
        } catch (error) {
            console.error('Failed to save update settings:', error);
        }
    }
    
    private getDefaultSettings(): UpdateSettings {
        return {
            autoCheck: true,
            autoDownload: false,
            autoInstall: false,
            includePrerelease: false
        };
    }
    
    private setupAutoUpdater() {
        // Configure auto-updater
        autoUpdater.checkForUpdatesAndNotify = false; // We'll handle notifications manually
        autoUpdater.autoDownload = this.settings.autoDownload;
        autoUpdater.allowPrerelease = this.settings.includePrerelease;
        
        // Set update server URL (replace with your actual update server)
        autoUpdater.setFeedURL({
            provider: 'github',
            owner: 'ai-girlfriend-assistant',
            repo: 'ai-girlfriend-assistant',
            private: false
        });
        
        // Auto-updater event handlers
        autoUpdater.on('checking-for-update', () => {
            console.log('Checking for update...');
        });
        
        autoUpdater.on('update-available', (info) => {
            console.log('Update available:', info);
            this.sendToRenderer('update-available', {
                version: info.version,
                releaseDate: info.releaseDate,
                releaseNotes: info.releaseNotes || 'No release notes available',
                downloadUrl: info.files?.[0]?.url || '',
                size: info.files?.[0]?.size || 0,
                mandatory: false
            });
            
            if (this.settings.autoDownload) {
                autoUpdater.downloadUpdate();
            }
        });
        
        autoUpdater.on('update-not-available', (info) => {
            console.log('Update not available:', info);
            this.sendToRenderer('update-not-available');
        });
        
        autoUpdater.on('error', (err) => {
            console.error('Auto-updater error:', err);
            this.sendToRenderer('update-error', err.message);
        });
        
        autoUpdater.on('download-progress', (progressObj) => {
            console.log('Download progress:', progressObj);
            this.sendToRenderer('download-progress', {
                percent: progressObj.percent,
                bytesPerSecond: progressObj.bytesPerSecond,
                total: progressObj.total,
                transferred: progressObj.transferred
            });
        });
        
        autoUpdater.on('update-downloaded', (info) => {
            console.log('Update downloaded:', info);
            this.sendToRenderer('update-downloaded', {
                version: info.version,
                releaseDate: info.releaseDate,
                releaseNotes: info.releaseNotes || 'No release notes available',
                downloadUrl: '',
                size: 0,
                mandatory: false
            });
            
            if (this.settings.autoInstall) {
                this.installUpdate();
            }
        });
    }
    
    private setupIpcHandlers() {
        ipcMain.handle('check-for-updates', async () => {
            try {
                await autoUpdater.checkForUpdates();
            } catch (error) {
                console.error('Failed to check for updates:', error);
                throw error;
            }
        });
        
        ipcMain.handle('download-update', async () => {
            try {
                await autoUpdater.downloadUpdate();
            } catch (error) {
                console.error('Failed to download update:', error);
                throw error;
            }
        });
        
        ipcMain.handle('install-update', async () => {
            this.installUpdate();
        });
        
        ipcMain.handle('get-current-version', () => {
            return app.getVersion();
        });
        
        ipcMain.handle('get-update-settings', () => {
            return this.settings;
        });
        
        ipcMain.handle('update-settings', (event, newSettings: Partial<UpdateSettings>) => {
            this.settings = { ...this.settings, ...newSettings };
            this.saveSettings();
            
            // Update auto-updater configuration
            autoUpdater.autoDownload = this.settings.autoDownload;
            autoUpdater.allowPrerelease = this.settings.includePrerelease;
            
            // Start or stop auto-checking
            if (this.settings.autoCheck) {
                this.startAutoUpdateCheck();
            } else {
                this.stopAutoUpdateCheck();
            }
        });
        
        // Model update handlers
        ipcMain.handle('check-for-model-updates', async () => {
            return await this.checkForModelUpdates();
        });
        
        ipcMain.handle('download-model-update', async (event, modelName: string) => {
            return await this.downloadModelUpdate(modelName);
        });
    }
    
    private sendToRenderer(channel: string, ...args: any[]) {
        if (this.mainWindow && !this.mainWindow.isDestroyed()) {
            this.mainWindow.webContents.send(channel, ...args);
        }
    }
    
    public startAutoUpdateCheck() {
        if (this.updateCheckInterval) {
            clearInterval(this.updateCheckInterval);
        }
        
        if (this.settings.autoCheck) {
            // Check immediately
            setTimeout(() => {
                autoUpdater.checkForUpdates().catch(console.error);
            }, 5000); // Wait 5 seconds after app start
            
            // Check every 6 hours
            this.updateCheckInterval = setInterval(() => {
                autoUpdater.checkForUpdates().catch(console.error);
            }, 6 * 60 * 60 * 1000);
        }
    }
    
    public stopAutoUpdateCheck() {
        if (this.updateCheckInterval) {
            clearInterval(this.updateCheckInterval);
            this.updateCheckInterval = null;
        }
    }
    
    private installUpdate() {
        // Show confirmation dialog
        if (this.mainWindow) {
            const response = dialog.showMessageBoxSync(this.mainWindow, {
                type: 'question',
                buttons: ['Install and Restart', 'Cancel'],
                defaultId: 0,
                message: 'Update Ready',
                detail: 'The update has been downloaded and is ready to install. The application will restart to complete the installation.'
            });
            
            if (response === 0) {
                autoUpdater.quitAndInstall();
            }
        } else {
            autoUpdater.quitAndInstall();
        }
    }
    
    private async checkForModelUpdates() {
        try {
            // This would typically check a remote server for model updates
            // For now, we'll return a mock response
            const response = await axios.get('https://api.example.com/model-updates', {
                timeout: 10000
            });
            
            return response.data.models || [];
        } catch (error) {
            console.error('Failed to check for model updates:', error);
            
            // Return mock data for development
            return [
                {
                    modelName: 'language-model-v2',
                    version: '2.1.0',
                    size: 4294967296, // 4GB
                    downloadUrl: 'https://example.com/models/language-model-v2.gguf',
                    description: 'Improved language model with better conversation quality',
                    improvements: [
                        'Better context understanding',
                        'More natural responses',
                        'Improved personality consistency'
                    ]
                },
                {
                    modelName: 'image-generation-model',
                    version: '1.5.0',
                    size: 2147483648, // 2GB
                    downloadUrl: 'https://example.com/models/image-model-v1.5.safetensors',
                    description: 'Enhanced image generation with better quality',
                    improvements: [
                        'Higher resolution output',
                        'Better facial features',
                        'Improved clothing details'
                    ]
                }
            ];
        }
    }
    
    private async downloadModelUpdate(modelName: string) {
        try {
            // Get model info
            const modelUpdates = await this.checkForModelUpdates();
            const modelInfo = modelUpdates.find(m => m.modelName === modelName);
            
            if (!modelInfo) {
                throw new Error(`Model ${modelName} not found`);
            }
            
            // Create models directory if it doesn't exist
            const modelsDir = path.join(app.getPath('userData'), 'models');
            if (!fs.existsSync(modelsDir)) {
                fs.mkdirSync(modelsDir, { recursive: true });
            }
            
            const modelPath = path.join(modelsDir, path.basename(modelInfo.downloadUrl));
            
            // Download model with progress tracking
            const response = await axios({
                method: 'GET',
                url: modelInfo.downloadUrl,
                responseType: 'stream',
                timeout: 0 // No timeout for large downloads
            });
            
            const totalSize = parseInt(response.headers['content-length'] || '0');
            let downloadedSize = 0;
            
            const writer = fs.createWriteStream(modelPath);
            
            response.data.on('data', (chunk: Buffer) => {
                downloadedSize += chunk.length;
                const percent = (downloadedSize / totalSize) * 100;
                
                this.sendToRenderer('model-download-progress', modelName, {
                    percent,
                    bytesPerSecond: 0, // Could calculate this
                    total: totalSize,
                    transferred: downloadedSize
                });
            });
            
            response.data.pipe(writer);
            
            return new Promise((resolve, reject) => {
                writer.on('finish', () => {
                    this.sendToRenderer('model-update-complete', modelName);
                    resolve(modelPath);
                });
                
                writer.on('error', (error) => {
                    // Clean up partial download
                    if (fs.existsSync(modelPath)) {
                        fs.unlinkSync(modelPath);
                    }
                    reject(error);
                });
            });
            
        } catch (error) {
            console.error(`Failed to download model ${modelName}:`, error);
            throw error;
        }
    }
    
    public async checkForUpdatesOnStartup() {
        if (this.settings.autoCheck) {
            // Wait a bit before checking to let the app fully load
            setTimeout(() => {
                autoUpdater.checkForUpdates().catch(console.error);
            }, 10000);
        }
    }
}

// Export singleton instance
export const updaterManager = new UpdaterManager();