# AI Girlfriend Assistant

A sophisticated standalone Windows desktop application that provides an AI girlfriend with advanced personality simulation, visual avatar customization, NSFW content generation, and virtual assistant capabilities.

## Features

- **Advanced Personality System**: Complex, evolving personalities with detailed traits and characteristics
- **Visual Avatar Customization**: Comprehensive appearance editor with photorealistic image generation
- **Multi-Modal Communication**: Text, voice, and image interaction with uncensored responses
- **Virtual Assistant**: Web research, automation, and computer interaction capabilities
- **Long-Term Memory**: Months-long conversation history with relationship development
- **Offline Operation**: Complete offline functionality with local AI models
- **Multi-Agent Support**: Create and manage multiple AI girlfriends
- **Drag & Drop Models**: Easy model management and switching

## System Requirements

- **OS**: Windows 10/11 (64-bit)
- **RAM**: 8GB minimum, 16GB recommended
- **GPU**: NVIDIA GPU with 6GB+ VRAM recommended (CPU fallback available)
- **Storage**: 20GB free space for application and models
- **Internet**: Required for initial setup and model downloads

## Installation

1. Download the latest installer from the releases page
2. Run `AI-Girlfriend-Assistant-Setup.exe`
3. Follow the installation wizard
4. The application will automatically download required AI models on first run

## Development Setup

### Prerequisites

- Node.js 18+
- Python 3.9+
- Git

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd ai-girlfriend-assistant
```

2. Install all dependencies:
```bash
npm run install:all
```

3. Download initial AI models:
```bash
npm run setup:models
```

4. Start development servers:
```bash
npm run dev
```

This will start:
- Python backend on http://127.0.0.1:8000
- React frontend on http://localhost:3000
- Electron app

### Project Structure

```
ai-girlfriend-assistant/
├── electron-app/           # Electron frontend
│   ├── src/
│   │   ├── main/          # Main process
│   │   ├── renderer/      # React UI
│   │   └── preload/       # Preload scripts
├── python-backend/        # Python AI backend
│   ├── api/              # FastAPI endpoints
│   ├── models/           # AI model handlers
│   ├── memory/           # Memory system
│   └── services/         # Core services
├── models/               # AI models storage
├── data/                 # User data and conversations
└── installer/            # Windows installer
```

## Building

### Development Build
```bash
npm run build
```

### Production Package
```bash
npm run package
```

### Distribution Installer
```bash
npm run dist
```

## Usage

### First Run
1. Launch the application
2. Create your first AI girlfriend agent
3. Customize personality and appearance
4. Start chatting!

### Agent Creation
- Use the drag-and-drop interface to customize personality traits
- Adjust appearance with detailed controls
- Set preferences and interests
- Preview your agent before creation

### Model Management
- Drag and drop new models into the application
- Switch between different AI models
- Download models from Hugging Face and CivitAI
- Manage storage and performance settings

## Documentation

### User Guides
- **[Local Model Setup Guide](docs/LOCAL_MODEL_SETUP.md)** - Complete guide for setting up and configuring local AI models
- **[Troubleshooting Guide](docs/TROUBLESHOOTING_GUIDE.md)** - Solutions for common image generation and application issues
- **[Testing Guide](TESTING_GUIDE.md)** - Information about running tests and validating functionality

### Developer Documentation
- **[API Documentation](docs/API_DOCUMENTATION.md)** - Complete API reference for image generation endpoints
- **[Build Guide](BUILD_GUIDE.md)** - Instructions for building and packaging the application
- **[System Status](SYSTEM_STATUS.md)** - Current system status and known issues

## Privacy & Security

- All data stored locally on your machine
- No cloud services or external data sharing
- Encrypted conversation storage
- Complete offline operation after setup

## License

MIT License - see LICENSE file for details

## Support

For support and questions, please check the documentation or create an issue on GitHub.

## Disclaimer

This application is intended for adult users only. Please use responsibly and in accordance with local laws and regulations.