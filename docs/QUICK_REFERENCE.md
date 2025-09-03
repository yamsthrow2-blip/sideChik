# Quick Reference Guide

## Essential Information

### System Requirements
- **OS**: Windows 10/11 (64-bit)
- **RAM**: 8GB minimum, 16GB recommended
- **GPU**: NVIDIA GPU with 6GB+ VRAM (CPU fallback available)
- **Storage**: 20GB free space

### Model Directory
```
models/imgModel/
├── ArtfulNSFWV2Flux.safetensors
└── realisticVisionV60B1_v51HyperVAE.safetensors
```

## Quick Setup

### 1. Install Models
1. Download `.safetensors` models
2. Place in `models/imgModel/` directory
3. Restart application
4. Verify in Model Manager

### 2. First Generation
1. Create an agent
2. Set appearance preferences
3. Generate test image
4. Adjust settings if needed

## Common Commands

### API Endpoints
```bash
# Generate image
curl -X POST http://127.0.0.1:8000/api/v1/images/generate \
  -H "Content-Type: application/json" \
  -d '{"prompt": "beautiful portrait", "settings": {"quality": "high"}}'

# Check queue
curl http://127.0.0.1:8000/api/v1/queue/status

# List models
curl http://127.0.0.1:8000/api/v1/models
```

### Development
```bash
# Start development
npm run dev

# Run tests
npm test

# Build application
npm run build
```

## Troubleshooting Checklist

### ✅ Before Reporting Issues
- [ ] Models are in correct directory
- [ ] Sufficient disk space available
- [ ] GPU drivers are updated
- [ ] Application restarted after changes
- [ ] Checked application logs
- [ ] Tested with minimal settings

### 🔧 Quick Fixes
| Problem | Solution |
|---------|----------|
| No models found | Check `models/imgModel/` directory |
| Out of memory | Reduce image size or close other apps |
| Generation fails | Try different model or lower quality |
| App crashes | Run as administrator |
| Slow generation | Check if using CPU instead of GPU |

## Quality Settings

### Performance vs Quality
| Setting | Speed | Quality | VRAM Usage |
|---------|-------|---------|------------|
| Draft | Fast | Low | 4GB |
| Standard | Medium | Good | 6GB |
| High | Slow | Great | 8GB |
| Ultra | Very Slow | Excellent | 12GB+ |

### Recommended Settings
- **Low-end GPU (4-6GB)**: Draft/Standard, 512x512
- **Mid-range GPU (6-8GB)**: Standard/High, 768x768
- **High-end GPU (8GB+)**: High/Ultra, 1024x1024

## File Locations

### Important Directories
```
ai-girlfriend-assistant/
├── models/imgModel/          # AI models
├── data/                     # User data
├── docs/                     # Documentation
├── electron-app/src/         # Frontend code
└── python-backend/           # Backend code
```

### Configuration Files
- **App Settings**: `data/settings.json`
- **Agent Data**: `data/agents/`
- **Generated Images**: `data/images/`
- **Logs**: `data/logs/`

## Emergency Procedures

### 🚨 Application Won't Start
1. Check system requirements
2. Run as administrator
3. Check antivirus software
4. Reinstall application

### 🚨 Complete Reset
1. Backup important data
2. Delete `data/settings.json`
3. Restart application
4. Reconfigure settings

### 🚨 Model Issues
1. Verify model file integrity
2. Re-download from original source
3. Check file permissions
4. Clear model cache

## Support Contacts

### Documentation
- **Setup Guide**: [LOCAL_MODEL_SETUP.md](LOCAL_MODEL_SETUP.md)
- **Troubleshooting**: [TROUBLESHOOTING_GUIDE.md](TROUBLESHOOTING_GUIDE.md)
- **API Reference**: [API_DOCUMENTATION.md](API_DOCUMENTATION.md)

### Community
- **GitHub Issues**: Report bugs and feature requests
- **Discussions**: Community support and tips
- **Wiki**: User-contributed guides and examples

## Version Information

### Current Version: 1.0.0
- ✅ Local model support
- ✅ Asynchronous generation
- ✅ Character consistency
- ✅ Error handling
- ✅ API documentation

### Check for Updates
- Application auto-updates on startup
- Manual check in Settings > About
- GitHub releases page for latest version