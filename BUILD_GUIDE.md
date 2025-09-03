# AI Girlfriend Assistant - Build Guide

This guide explains how to build and package the AI Girlfriend Assistant application for distribution.

## Prerequisites

### System Requirements

- **Operating System**: Windows 10+, macOS 10.14+, or Ubuntu 18.04+
- **Architecture**: x64 (ARM64 supported on macOS)
- **RAM**: 8GB minimum, 16GB recommended
- **Disk Space**: 10GB minimum, 50GB recommended
- **CPU**: 4 cores minimum, 8 cores recommended

### Software Dependencies

- **Node.js**: 16.0.0 or later
- **Python**: 3.8.0 or later
- **Git**: Latest version
- **Visual Studio Build Tools** (Windows only)

### Optional (for GPU acceleration)

- **NVIDIA GPU**: 4GB VRAM minimum, 8GB recommended
- **CUDA Toolkit**: 11.8 or later
- **cuDNN**: Compatible with CUDA version

## Quick Start

1. **Check System Requirements**
   ```bash
   npm run check-requirements
   ```

2. **Build Complete Installer**
   ```bash
   npm run build-full
   ```

3. **Find Your Installer**
   - Windows: `dist/AI Girlfriend Assistant Setup 1.0.0.exe`
   - macOS: `dist/AI Girlfriend Assistant-1.0.0.dmg`
   - Linux: `dist/AI Girlfriend Assistant-1.0.0.AppImage`

## Detailed Build Process

### 1. Environment Setup

```bash
# Clone the repository
git clone https://github.com/ai-girlfriend-assistant/ai-girlfriend-assistant.git
cd ai-girlfriend-assistant

# Install Node.js dependencies
cd electron-app
npm install

# Install Python dependencies
cd ../python-backend
pip install -r requirements.txt
```

### 2. Development Build

For development and testing:

```bash
# Start development server
cd electron-app
npm run dev

# In another terminal, start Electron
npm run electron:dev
```

### 3. Production Build

#### Automatic Build (Recommended)

```bash
cd electron-app
npm run build-full
```

This will:
- Check system requirements
- Build Python backend
- Build Electron frontend
- Package models and data
- Create platform-specific installer
- Verify the build

#### Manual Build Steps

If you need more control over the build process:

```bash
# 1. Check requirements
npm run check-requirements

# 2. Build frontend
npm run build

# 3. Build installer
npm run build-installer
```

### 4. Platform-Specific Instructions

#### Windows

**Prerequisites:**
- Visual Studio Build Tools 2019 or later
- Windows SDK
- NSIS (for installer creation)

**Build Command:**
```bash
npm run build-full
```

**Output:**
- `dist/AI Girlfriend Assistant Setup 1.0.0.exe` - NSIS installer
- `dist/win-unpacked/` - Unpacked application files

#### macOS

**Prerequisites:**
- Xcode Command Line Tools
- Apple Developer account (for code signing)

**Build Command:**
```bash
npm run build-full
```

**Output:**
- `dist/AI Girlfriend Assistant-1.0.0.dmg` - DMG installer
- `dist/mac/` - Application bundle

#### Linux

**Prerequisites:**
- Build essentials
- AppImage tools

**Build Command:**
```bash
npm run build-full
```

**Output:**
- `dist/AI Girlfriend Assistant-1.0.0.AppImage` - Portable AppImage
- `dist/ai-girlfriend-assistant_1.0.0_amd64.deb` - Debian package

## Build Configuration

### Electron Builder Configuration

The build configuration is defined in `electron-app/package.json` under the `build` section:

```json
{
  "build": {
    "appId": "com.aigirlfriend.assistant",
    "productName": "AI Girlfriend Assistant",
    "directories": {
      "output": "../../dist"
    },
    "files": [
      "dist/**/*",
      "node_modules/**/*"
    ],
    "extraResources": [
      {
        "from": "../python-backend/dist",
        "to": "backend"
      },
      {
        "from": "../models",
        "to": "models"
      },
      {
        "from": "../data",
        "to": "data"
      }
    ]
  }
}
```

### Python Backend Packaging

The Python backend is packaged using PyInstaller:

```bash
pyinstaller --onefile --windowed --name=ai-girlfriend-backend api/main.py
```

### Model Packaging

Models are handled differently based on size:
- **Small models** (< 100MB): Included in installer
- **Large models** (> 100MB): Downloaded on first run
- **Custom models**: User-installable via drag-and-drop

## Troubleshooting

### Common Build Issues

#### "Python not found"
```bash
# Windows
where python
# macOS/Linux
which python3

# Install Python if missing
# Windows: Download from python.org
# macOS: brew install python3
# Ubuntu: sudo apt install python3
```

#### "Node.js version too old"
```bash
# Update Node.js
# Windows: Download from nodejs.org
# macOS: brew install node
# Ubuntu: curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
```

#### "Insufficient disk space"
```bash
# Check available space
df -h  # Linux/macOS
dir   # Windows

# Clean up space
npm cache clean --force
pip cache purge
```

#### "NVIDIA GPU not detected"
- Install latest NVIDIA drivers
- Install CUDA Toolkit
- Verify with `nvidia-smi`

### Build Optimization

#### Faster Builds
```bash
# Use parallel builds
export ELECTRON_BUILDER_ALLOW_UNRESOLVED_DEPENDENCIES=true

# Skip unnecessary files
echo "node_modules/\n*.log\n*.tmp" > .electronignore
```

#### Smaller Installers
```bash
# Enable compression
"nsis": {
  "oneClick": false,
  "allowToChangeInstallationDirectory": true,
  "compression": "maximum"
}
```

## Code Signing

### Windows Code Signing

1. Obtain a code signing certificate
2. Configure in `package.json`:
```json
{
  "build": {
    "win": {
      "certificateFile": "path/to/certificate.p12",
      "certificatePassword": "password"
    }
  }
}
```

### macOS Code Signing

1. Join Apple Developer Program
2. Create certificates in Keychain Access
3. Configure in `package.json`:
```json
{
  "build": {
    "mac": {
      "identity": "Developer ID Application: Your Name"
    }
  }
}
```

## Distribution

### Auto-Updates

The application includes auto-update functionality:

1. **Configure update server** in `electron-app/src/main/updater.ts`
2. **Upload releases** to GitHub Releases or custom server
3. **Users receive notifications** when updates are available

### Manual Distribution

1. **Upload installers** to your distribution platform
2. **Provide checksums** for verification:
   ```bash
   # Generate checksums
   sha256sum dist/*.exe > checksums.txt
   ```
3. **Create release notes** with changelog

## CI/CD Integration

### GitHub Actions

Create `.github/workflows/build.yml`:

```yaml
name: Build and Release

on:
  push:
    tags:
      - 'v*'

jobs:
  build:
    runs-on: ${{ matrix.os }}
    strategy:
      matrix:
        os: [windows-latest, macos-latest, ubuntu-latest]
    
    steps:
    - uses: actions/checkout@v3
    - uses: actions/setup-node@v3
      with:
        node-version: '18'
    - uses: actions/setup-python@v4
      with:
        python-version: '3.9'
    
    - name: Install dependencies
      run: |
        cd electron-app
        npm install
        cd ../python-backend
        pip install -r requirements.txt
    
    - name: Build application
      run: |
        cd electron-app
        npm run build-full
    
    - name: Upload artifacts
      uses: actions/upload-artifact@v3
      with:
        name: installers-${{ matrix.os }}
        path: dist/
```

## Support

For build issues:

1. **Check the logs** in `build-scripts/logs/`
2. **Run system requirements check** with `npm run check-requirements`
3. **Review troubleshooting section** above
4. **Open an issue** on GitHub with build logs

## Contributing

When contributing build improvements:

1. **Test on all platforms** if possible
2. **Update this guide** with any new requirements
3. **Verify backwards compatibility** with existing builds
4. **Document any new dependencies** or configuration options