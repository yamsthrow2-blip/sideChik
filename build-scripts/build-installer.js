#!/usr/bin/env node

/**
 * Comprehensive build script for AI Girlfriend Assistant
 * Handles Python backend packaging, Electron frontend building, and installer creation
 */

const fs = require('fs');
const path = require('path');
const { execSync, spawn } = require('child_process');
const os = require('os');

class BuildManager {
    constructor() {
        this.rootDir = path.resolve(__dirname, '..');
        this.electronDir = path.join(this.rootDir, 'electron-app');
        this.pythonDir = path.join(this.rootDir, 'python-backend');
        this.distDir = path.join(this.rootDir, 'dist');
        this.buildDir = path.join(this.rootDir, 'build');
        
        this.platform = os.platform();
        this.arch = os.arch();
        
        console.log(`Building for ${this.platform}-${this.arch}`);
    }
    
    async build() {
        try {
            console.log('🚀 Starting AI Girlfriend Assistant build process...');
            
            // Clean previous builds
            await this.cleanBuild();
            
            // Check system requirements
            await this.checkRequirements();
            
            // Build Python backend
            await this.buildPythonBackend();
            
            // Build Electron frontend
            await this.buildElectronFrontend();
            
            // Package models and data
            await this.packageModelsAndData();
            
            // Create installer
            await this.createInstaller();
            
            // Verify build
            await this.verifyBuild();
            
            console.log('✅ Build completed successfully!');
            console.log(`📦 Installer created in: ${this.distDir}`);
            
        } catch (error) {
            console.error('❌ Build failed:', error.message);
            process.exit(1);
        }
    }
    
    async cleanBuild() {
        console.log('🧹 Cleaning previous builds...');
        
        const dirsToClean = [this.distDir, this.buildDir];
        
        for (const dir of dirsToClean) {
            if (fs.existsSync(dir)) {
                fs.rmSync(dir, { recursive: true, force: true });
            }
            fs.mkdirSync(dir, { recursive: true });
        }
    }
    
    async checkRequirements() {
        console.log('🔍 Checking system requirements...');
        
        const requirements = [
            { command: 'node --version', name: 'Node.js' },
            { command: 'npm --version', name: 'npm' },
            { command: 'python --version', name: 'Python' },
            { command: 'pip --version', name: 'pip' }
        ];
        
        for (const req of requirements) {
            try {
                const version = execSync(req.command, { encoding: 'utf8' }).trim();
                console.log(`  ✅ ${req.name}: ${version}`);
            } catch (error) {
                throw new Error(`${req.name} is not installed or not in PATH`);
            }
        }
    }
    
    async buildPythonBackend() {
        console.log('🐍 Building Python backend...');
        
        const pythonBuildDir = path.join(this.buildDir, 'python-backend');
        fs.mkdirSync(pythonBuildDir, { recursive: true });
        
        // Copy Python source files
        this.copyDirectory(this.pythonDir, pythonBuildDir);
        
        // Install Python dependencies
        console.log('  📦 Installing Python dependencies...');
        execSync('pip install -r requirements.txt', { 
            cwd: pythonBuildDir,
            stdio: 'inherit'
        });
        
        // Create Python executable using PyInstaller
        console.log('  🔨 Creating Python executable...');
        
        const pyinstallerCommand = [
            'pyinstaller',
            '--onefile',
            '--windowed',
            '--name=ai-girlfriend-backend',
            '--distpath=../dist/backend',
            '--workpath=../build/python-work',
            '--specpath=../build',
            '--add-data=models;models',
            '--add-data=services;services',
            '--add-data=api;api',
            '--hidden-import=uvicorn',
            '--hidden-import=fastapi',
            '--hidden-import=sqlite3',
            '--hidden-import=chromadb',
            '--hidden-import=transformers',
            '--hidden-import=torch',
            '--hidden-import=PIL',
            '--hidden-import=whisper',
            'api/main.py'
        ].join(' ');
        
        try {
            execSync(pyinstallerCommand, { 
                cwd: pythonBuildDir,
                stdio: 'inherit'
            });
        } catch (error) {
            console.log('  ⚠️  PyInstaller failed, copying Python files directly...');
            // Fallback: copy Python files directly
            const backendDistDir = path.join(this.distDir, 'backend');
            fs.mkdirSync(backendDistDir, { recursive: true });
            this.copyDirectory(pythonBuildDir, backendDistDir);
        }
    }
    
    async buildElectronFrontend() {
        console.log('⚛️  Building Electron frontend...');
        
        // Install dependencies
        console.log('  📦 Installing frontend dependencies...');
        execSync('npm install', { 
            cwd: this.electronDir,
            stdio: 'inherit'
        });
        
        // Build React app
        console.log('  🔨 Building React application...');
        execSync('npm run build', { 
            cwd: this.electronDir,
            stdio: 'inherit'
        });
        
        // Build Electron main process
        console.log('  🔨 Building Electron main process...');
        execSync('tsc', { 
            cwd: this.electronDir,
            stdio: 'inherit'
        });
    }
    
    async packageModelsAndData() {
        console.log('📁 Packaging models and data...');
        
        // Create models directory in build
        const modelsDir = path.join(this.rootDir, 'data', 'models');
        const buildModelsDir = path.join(this.buildDir, 'models');
        
        if (fs.existsSync(modelsDir)) {
            console.log('  📦 Copying model files...');
            this.copyDirectory(modelsDir, buildModelsDir);
        } else {
            console.log('  📝 Creating empty models directory...');
            fs.mkdirSync(buildModelsDir, { recursive: true });
            
            // Create model download script
            const downloadScript = `
# AI Girlfriend Assistant - Model Download Script
# This script will download the required AI models on first run

echo "Downloading AI models..."
echo "This may take a while depending on your internet connection."

# Create models directory structure
mkdir -p models/language
mkdir -p models/image
mkdir -p models/voice
mkdir -p models/lora

# Download default models (these would be actual download commands)
echo "Models will be downloaded automatically when the application starts."
echo "You can also manually place model files in the models directory."
`;
            
            fs.writeFileSync(
                path.join(buildModelsDir, 'download-models.sh'),
                downloadScript
            );
        }
        
        // Create default data structure
        const dataDir = path.join(this.buildDir, 'data');
        fs.mkdirSync(dataDir, { recursive: true });
        
        const dataStructure = [
            'data/images',
            'data/voice',
            'data/cache',
            'data/backups',
            'data/logs',
            'data/exports'
        ];
        
        dataStructure.forEach(dir => {
            fs.mkdirSync(path.join(this.buildDir, dir), { recursive: true });
        });
        
        // Create default configuration
        const defaultConfig = {
            version: "1.0.0",
            first_run: true,
            models: {
                language_model: null,
                image_model: null,
                voice_model: null
            },
            settings: {
                theme: "dark",
                auto_backup: true,
                backup_interval_hours: 6,
                max_backups: 10
            }
        };
        
        fs.writeFileSync(
            path.join(dataDir, 'default-config.json'),
            JSON.stringify(defaultConfig, null, 2)
        );
    }
    
    async createInstaller() {
        console.log('📦 Creating installer...');
        
        // Update package.json with build info
        const packagePath = path.join(this.electronDir, 'package.json');
        const packageJson = JSON.parse(fs.readFileSync(packagePath, 'utf8'));
        
        // Update build configuration
        packageJson.build = {
            ...packageJson.build,
            directories: {
                output: path.relative(this.electronDir, this.distDir)
            },
            extraResources: [
                {
                    from: path.relative(this.electronDir, path.join(this.buildDir, 'python-backend')),
                    to: 'backend'
                },
                {
                    from: path.relative(this.electronDir, path.join(this.buildDir, 'models')),
                    to: 'models'
                },
                {
                    from: path.relative(this.electronDir, path.join(this.buildDir, 'data')),
                    to: 'data'
                }
            ]
        };
        
        // Platform-specific configurations
        if (this.platform === 'win32') {
            packageJson.build.win = {
                target: [
                    {
                        target: 'nsis',
                        arch: ['x64']
                    }
                ],
                icon: 'public/icon.ico'
            };
            
            packageJson.build.nsis = {
                oneClick: false,
                allowToChangeInstallationDirectory: true,
                allowElevation: true,
                createDesktopShortcut: true,
                createStartMenuShortcut: true,
                shortcutName: 'AI Girlfriend Assistant',
                uninstallDisplayName: 'AI Girlfriend Assistant',
                license: '../LICENSE',
                installerIcon: 'public/icon.ico',
                uninstallerIcon: 'public/icon.ico',
                installerHeaderIcon: 'public/icon.ico',
                deleteAppDataOnUninstall: true,
                runAfterFinish: true,
                include: 'build-scripts/installer.nsh'
            };
        } else if (this.platform === 'darwin') {
            packageJson.build.mac = {
                target: [
                    {
                        target: 'dmg',
                        arch: ['x64', 'arm64']
                    }
                ],
                icon: 'public/icon.icns',
                category: 'public.app-category.entertainment'
            };
            
            packageJson.build.dmg = {
                title: 'AI Girlfriend Assistant',
                icon: 'public/icon.icns',
                background: 'build-scripts/dmg-background.png',
                contents: [
                    {
                        x: 130,
                        y: 220
                    },
                    {
                        x: 410,
                        y: 220,
                        type: 'link',
                        path: '/Applications'
                    }
                ]
            };
        } else if (this.platform === 'linux') {
            packageJson.build.linux = {
                target: [
                    {
                        target: 'AppImage',
                        arch: ['x64']
                    },
                    {
                        target: 'deb',
                        arch: ['x64']
                    }
                ],
                icon: 'public/icon.png',
                category: 'Entertainment'
            };
        }
        
        // Write updated package.json
        fs.writeFileSync(packagePath, JSON.stringify(packageJson, null, 2));
        
        // Build installer
        console.log('  🔨 Building installer with electron-builder...');
        execSync('npm run electron:dist', { 
            cwd: this.electronDir,
            stdio: 'inherit'
        });
    }
    
    async verifyBuild() {
        console.log('🔍 Verifying build...');
        
        const expectedFiles = [];
        
        if (this.platform === 'win32') {
            expectedFiles.push('AI Girlfriend Assistant Setup 1.0.0.exe');
        } else if (this.platform === 'darwin') {
            expectedFiles.push('AI Girlfriend Assistant-1.0.0.dmg');
        } else if (this.platform === 'linux') {
            expectedFiles.push('AI Girlfriend Assistant-1.0.0.AppImage');
            expectedFiles.push('ai-girlfriend-assistant_1.0.0_amd64.deb');
        }
        
        for (const file of expectedFiles) {
            const filePath = path.join(this.distDir, file);
            if (fs.existsSync(filePath)) {
                const stats = fs.statSync(filePath);
                console.log(`  ✅ ${file} (${this.formatBytes(stats.size)})`);
            } else {
                console.log(`  ❌ ${file} - Not found`);
            }
        }
    }
    
    copyDirectory(src, dest) {
        if (!fs.existsSync(src)) return;
        
        fs.mkdirSync(dest, { recursive: true });
        
        const entries = fs.readdirSync(src, { withFileTypes: true });
        
        for (const entry of entries) {
            const srcPath = path.join(src, entry.name);
            const destPath = path.join(dest, entry.name);
            
            if (entry.isDirectory()) {
                this.copyDirectory(srcPath, destPath);
            } else {
                fs.copyFileSync(srcPath, destPath);
            }
        }
    }
    
    formatBytes(bytes) {
        if (bytes === 0) return '0 Bytes';
        
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }
}

// Run build if called directly
if (require.main === module) {
    const buildManager = new BuildManager();
    buildManager.build().catch(console.error);
}

module.exports = BuildManager;