/**
 * Auto-updater service for AI Girlfriend Assistant
 * Handles application updates and model updates
 */

import { ipcRenderer } from 'electron';

export interface UpdateInfo {
    version: string;
    releaseDate: string;
    releaseNotes: string;
    downloadUrl: string;
    size: number;
    mandatory: boolean;
}

export interface ModelUpdateInfo {
    modelName: string;
    version: string;
    size: number;
    downloadUrl: string;
    description: string;
    improvements: string[];
}

export interface UpdateProgress {
    percent: number;
    bytesPerSecond: number;
    total: number;
    transferred: number;
}

export class UpdaterService {
    private updateCheckInterval: NodeJS.Timeout | null = null;
    private readonly CHECK_INTERVAL = 24 * 60 * 60 * 1000; // 24 hours
    
    constructor() {
        this.setupEventListeners();
    }
    
    private setupEventListeners() {
        // Listen for update events from main process
        ipcRenderer.on('update-available', (event, updateInfo: UpdateInfo) => {
            this.onUpdateAvailable(updateInfo);
        });
        
        ipcRenderer.on('update-not-available', () => {
            this.onUpdateNotAvailable();
        });
        
        ipcRenderer.on('update-error', (event, error: string) => {
            this.onUpdateError(error);
        });
        
        ipcRenderer.on('download-progress', (event, progress: UpdateProgress) => {
            this.onDownloadProgress(progress);
        });
        
        ipcRenderer.on('update-downloaded', (event, updateInfo: UpdateInfo) => {
            this.onUpdateDownloaded(updateInfo);
        });
        
        // Model update events
        ipcRenderer.on('model-update-available', (event, modelInfo: ModelUpdateInfo) => {
            this.onModelUpdateAvailable(modelInfo);
        });
        
        ipcRenderer.on('model-download-progress', (event, modelName: string, progress: UpdateProgress) => {
            this.onModelDownloadProgress(modelName, progress);
        });
        
        ipcRenderer.on('model-update-complete', (event, modelName: string) => {
            this.onModelUpdateComplete(modelName);
        });
    }
    
    /**
     * Start automatic update checking
     */
    public startAutoUpdateCheck() {
        // Check for updates immediately
        this.checkForUpdates();
        
        // Set up periodic checking
        this.updateCheckInterval = setInterval(() => {
            this.checkForUpdates();
        }, this.CHECK_INTERVAL);
    }
    
    /**
     * Stop automatic update checking
     */
    public stopAutoUpdateCheck() {
        if (this.updateCheckInterval) {
            clearInterval(this.updateCheckInterval);
            this.updateCheckInterval = null;
        }
    }
    
    /**
     * Manually check for application updates
     */
    public async checkForUpdates(): Promise<void> {
        try {
            await ipcRenderer.invoke('check-for-updates');
        } catch (error) {
            console.error('Failed to check for updates:', error);
            this.onUpdateError(error instanceof Error ? error.message : 'Unknown error');
        }
    }
    
    /**
     * Download and install available update
     */
    public async downloadUpdate(): Promise<void> {
        try {
            await ipcRenderer.invoke('download-update');
        } catch (error) {
            console.error('Failed to download update:', error);
            this.onUpdateError(error instanceof Error ? error.message : 'Unknown error');
        }
    }
    
    /**
     * Install downloaded update and restart application
     */
    public async installUpdate(): Promise<void> {
        try {
            await ipcRenderer.invoke('install-update');
        } catch (error) {
            console.error('Failed to install update:', error);
            this.onUpdateError(error instanceof Error ? error.message : 'Unknown error');
        }
    }
    
    /**
     * Check for model updates
     */
    public async checkForModelUpdates(): Promise<ModelUpdateInfo[]> {
        try {
            return await ipcRenderer.invoke('check-for-model-updates');
        } catch (error) {
            console.error('Failed to check for model updates:', error);
            return [];
        }
    }
    
    /**
     * Download and install model update
     */
    public async downloadModelUpdate(modelName: string): Promise<void> {
        try {
            await ipcRenderer.invoke('download-model-update', modelName);
        } catch (error) {
            console.error('Failed to download model update:', error);
            throw error;
        }
    }
    
    /**
     * Get current application version
     */
    public async getCurrentVersion(): Promise<string> {
        try {
            return await ipcRenderer.invoke('get-current-version');
        } catch (error) {
            console.error('Failed to get current version:', error);
            return 'Unknown';
        }
    }
    
    /**
     * Get update settings
     */
    public async getUpdateSettings(): Promise<{
        autoCheck: boolean;
        autoDownload: boolean;
        autoInstall: boolean;
        includePrerelease: boolean;
    }> {
        try {
            return await ipcRenderer.invoke('get-update-settings');
        } catch (error) {
            console.error('Failed to get update settings:', error);
            return {
                autoCheck: true,
                autoDownload: false,
                autoInstall: false,
                includePrerelease: false
            };
        }
    }
    
    /**
     * Update settings
     */
    public async updateSettings(settings: {
        autoCheck?: boolean;
        autoDownload?: boolean;
        autoInstall?: boolean;
        includePrerelease?: boolean;
    }): Promise<void> {
        try {
            await ipcRenderer.invoke('update-settings', settings);
            
            // Restart or stop auto-checking based on new settings
            if (settings.autoCheck === false) {
                this.stopAutoUpdateCheck();
            } else if (settings.autoCheck === true && !this.updateCheckInterval) {
                this.startAutoUpdateCheck();
            }
        } catch (error) {
            console.error('Failed to update settings:', error);
            throw error;
        }
    }
    
    // Event handlers (can be overridden by consumers)
    protected onUpdateAvailable(updateInfo: UpdateInfo) {
        console.log('Update available:', updateInfo);
        
        // Show update notification
        this.showUpdateNotification(updateInfo);
    }
    
    protected onUpdateNotAvailable() {
        console.log('No updates available');
    }
    
    protected onUpdateError(error: string) {
        console.error('Update error:', error);
        
        // Show error notification
        this.showErrorNotification('Update Error', error);
    }
    
    protected onDownloadProgress(progress: UpdateProgress) {
        console.log('Download progress:', progress);
        
        // Update progress UI
        this.updateProgressUI(progress);
    }
    
    protected onUpdateDownloaded(updateInfo: UpdateInfo) {
        console.log('Update downloaded:', updateInfo);
        
        // Show install prompt
        this.showInstallPrompt(updateInfo);
    }
    
    protected onModelUpdateAvailable(modelInfo: ModelUpdateInfo) {
        console.log('Model update available:', modelInfo);
        
        // Show model update notification
        this.showModelUpdateNotification(modelInfo);
    }
    
    protected onModelDownloadProgress(modelName: string, progress: UpdateProgress) {
        console.log(`Model ${modelName} download progress:`, progress);
        
        // Update model download progress UI
        this.updateModelProgressUI(modelName, progress);
    }
    
    protected onModelUpdateComplete(modelName: string) {
        console.log(`Model ${modelName} update complete`);
        
        // Show completion notification
        this.showModelUpdateCompleteNotification(modelName);
    }
    
    // UI helper methods
    private showUpdateNotification(updateInfo: UpdateInfo) {
        // Create update notification
        const notification = document.createElement('div');
        notification.className = 'update-notification';
        notification.innerHTML = `
            <div class="update-notification-content">
                <h3>Update Available</h3>
                <p>Version ${updateInfo.version} is available</p>
                <p>${updateInfo.releaseNotes}</p>
                <div class="update-notification-actions">
                    <button onclick="updaterService.downloadUpdate()" class="btn-primary">
                        Download Update
                    </button>
                    <button onclick="this.parentElement.parentElement.parentElement.remove()" class="btn-secondary">
                        Later
                    </button>
                </div>
            </div>
        `;
        
        document.body.appendChild(notification);
        
        // Auto-remove after 30 seconds if not interacted with
        setTimeout(() => {
            if (notification.parentElement) {
                notification.remove();
            }
        }, 30000);
    }
    
    private showErrorNotification(title: string, message: string) {
        // Create error notification
        const notification = document.createElement('div');
        notification.className = 'error-notification';
        notification.innerHTML = `
            <div class="error-notification-content">
                <h3>${title}</h3>
                <p>${message}</p>
                <button onclick="this.parentElement.parentElement.remove()" class="btn-primary">
                    OK
                </button>
            </div>
        `;
        
        document.body.appendChild(notification);
    }
    
    private updateProgressUI(progress: UpdateProgress) {
        // Find or create progress bar
        let progressBar = document.querySelector('.update-progress-bar') as HTMLElement;
        
        if (!progressBar) {
            progressBar = document.createElement('div');
            progressBar.className = 'update-progress-bar';
            progressBar.innerHTML = `
                <div class="progress-bar-container">
                    <div class="progress-bar-fill"></div>
                    <div class="progress-bar-text">Downloading update...</div>
                </div>
            `;
            document.body.appendChild(progressBar);
        }
        
        // Update progress
        const fill = progressBar.querySelector('.progress-bar-fill') as HTMLElement;
        const text = progressBar.querySelector('.progress-bar-text') as HTMLElement;
        
        if (fill && text) {
            fill.style.width = `${progress.percent}%`;
            text.textContent = `Downloading update... ${Math.round(progress.percent)}%`;
        }
    }
    
    private showInstallPrompt(updateInfo: UpdateInfo) {
        // Create install prompt
        const prompt = document.createElement('div');
        prompt.className = 'install-prompt';
        prompt.innerHTML = `
            <div class="install-prompt-content">
                <h3>Update Ready to Install</h3>
                <p>Version ${updateInfo.version} has been downloaded and is ready to install.</p>
                <p>The application will restart to complete the installation.</p>
                <div class="install-prompt-actions">
                    <button onclick="updaterService.installUpdate()" class="btn-primary">
                        Install and Restart
                    </button>
                    <button onclick="this.parentElement.parentElement.parentElement.remove()" class="btn-secondary">
                        Install Later
                    </button>
                </div>
            </div>
        `;
        
        document.body.appendChild(prompt);
    }
    
    private showModelUpdateNotification(modelInfo: ModelUpdateInfo) {
        // Create model update notification
        const notification = document.createElement('div');
        notification.className = 'model-update-notification';
        notification.innerHTML = `
            <div class="model-update-notification-content">
                <h3>Model Update Available</h3>
                <p><strong>${modelInfo.modelName}</strong> version ${modelInfo.version}</p>
                <p>${modelInfo.description}</p>
                <ul>
                    ${modelInfo.improvements.map(improvement => `<li>${improvement}</li>`).join('')}
                </ul>
                <div class="model-update-notification-actions">
                    <button onclick="updaterService.downloadModelUpdate('${modelInfo.modelName}')" class="btn-primary">
                        Download Update (${this.formatBytes(modelInfo.size)})
                    </button>
                    <button onclick="this.parentElement.parentElement.parentElement.remove()" class="btn-secondary">
                        Skip
                    </button>
                </div>
            </div>
        `;
        
        document.body.appendChild(notification);
    }
    
    private updateModelProgressUI(modelName: string, progress: UpdateProgress) {
        // Find or create model progress bar
        let progressBar = document.querySelector(`.model-progress-bar[data-model="${modelName}"]`) as HTMLElement;
        
        if (!progressBar) {
            progressBar = document.createElement('div');
            progressBar.className = 'model-progress-bar';
            progressBar.setAttribute('data-model', modelName);
            progressBar.innerHTML = `
                <div class="progress-bar-container">
                    <div class="progress-bar-fill"></div>
                    <div class="progress-bar-text">Downloading ${modelName}...</div>
                </div>
            `;
            document.body.appendChild(progressBar);
        }
        
        // Update progress
        const fill = progressBar.querySelector('.progress-bar-fill') as HTMLElement;
        const text = progressBar.querySelector('.progress-bar-text') as HTMLElement;
        
        if (fill && text) {
            fill.style.width = `${progress.percent}%`;
            text.textContent = `Downloading ${modelName}... ${Math.round(progress.percent)}%`;
        }
    }
    
    private showModelUpdateCompleteNotification(modelName: string) {
        // Remove progress bar
        const progressBar = document.querySelector(`.model-progress-bar[data-model="${modelName}"]`);
        if (progressBar) {
            progressBar.remove();
        }
        
        // Show completion notification
        const notification = document.createElement('div');
        notification.className = 'success-notification';
        notification.innerHTML = `
            <div class="success-notification-content">
                <h3>Model Update Complete</h3>
                <p><strong>${modelName}</strong> has been successfully updated.</p>
                <button onclick="this.parentElement.parentElement.remove()" class="btn-primary">
                    OK
                </button>
            </div>
        `;
        
        document.body.appendChild(notification);
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (notification.parentElement) {
                notification.remove();
            }
        }, 5000);
    }
    
    private formatBytes(bytes: number): string {
        if (bytes === 0) return '0 Bytes';
        
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }
}

// Global instance
export const updaterService = new UpdaterService();