# Local Model Setup Guide

This guide will help you set up and configure local AI models for image generation in the AI Girlfriend Assistant application.

## Overview

The AI Girlfriend Assistant supports local Stable Diffusion models for image generation, providing complete offline functionality and privacy. The application automatically detects and loads compatible models from the `models/imgModel` directory.

## Supported Model Formats

### Stable Diffusion Models (.safetensors)
- **Format**: SafeTensors format (recommended for security)
- **Types**: SDXL, SD 1.5, Flux models
- **NSFW Support**: Yes (with appropriate models)
- **Memory Requirements**: 4-12GB VRAM depending on model

### Supported Model Types
- **SDXL Models**: High-resolution (1024x1024) generation
- **SD 1.5 Models**: Standard resolution (512x512) generation
- **Flux Models**: Advanced quality and style control

## Installation Steps

### Step 1: Create Model Directory
Ensure the model directory exists:
```
ai-girlfriend-assistant/
└── models/
    └── imgModel/
```

### Step 2: Download Compatible Models

#### Recommended NSFW Models
1. **ArtfulNSFWV2Flux.safetensors**
   - Type: Flux-based NSFW model
   - Resolution: Up to 1024x1024
   - Memory: 8GB VRAM recommended
   - Download: [Model source link]

2. **realisticVisionV60B1_v51HyperVAE.safetensors**
   - Type: SDXL realistic model
   - Resolution: Up to 1024x1024
   - Memory: 6GB VRAM recommended
   - Download: [Model source link]

#### Where to Download Models
- **Hugging Face**: https://huggingface.co/models
- **CivitAI**: https://civitai.com/
- **Official Stable Diffusion**: https://stability.ai/

### Step 3: Place Models in Directory
Copy downloaded `.safetensors` files to:
```
models/imgModel/ArtfulNSFWV2Flux.safetensors
models/imgModel/realisticVisionV60B1_v51HyperVAE.safetensors
```

### Step 4: Verify Installation
1. Start the AI Girlfriend Assistant
2. Check the console/logs for model detection messages
3. Verify models appear in the Model Manager interface

## Model Configuration

### Automatic Configuration
The application automatically configures models with optimal settings:

- **NSFW Models**: Enabled for adult content generation
- **Quality Settings**: Optimized for performance and quality balance
- **Memory Management**: Automatic GPU/CPU fallback
- **Scheduler**: Appropriate scheduler selection per model type

### Manual Configuration (Advanced)
For advanced users, model configurations can be customized in:
```
python-backend/services/local_model_manager.py
```

Key configuration parameters:
```python
ModelConfig = {
    "steps": 20-50,           # Generation steps
    "guidance_scale": 7.5,    # Prompt adherence
    "scheduler": "DPMSolver", # Sampling method
    "nsfw_capable": True,     # NSFW content support
    "memory_requirements": 6  # GB VRAM needed
}
```

## Performance Optimization

### GPU Requirements
- **Minimum**: 4GB VRAM
- **Recommended**: 8GB+ VRAM
- **Optimal**: 12GB+ VRAM

### CPU Fallback
If insufficient GPU memory:
- Automatic fallback to CPU generation
- Slower generation (2-5 minutes vs 10-30 seconds)
- Lower memory requirements (8GB+ system RAM)

### Memory Management
The application includes automatic memory management:
- Model unloading when not in use
- GPU memory monitoring
- Automatic quality adjustment based on available resources

## Quality Settings

### Available Quality Presets
1. **Draft**: Fast generation, lower quality (10-15 steps)
2. **Standard**: Balanced quality and speed (20-25 steps)
3. **High**: High quality, slower generation (30-40 steps)
4. **Ultra**: Maximum quality, slowest generation (50+ steps)

### Custom Settings
Advanced users can modify generation parameters:
- **Steps**: Number of denoising steps (more = higher quality)
- **Guidance Scale**: How closely to follow the prompt (7.5 recommended)
- **Resolution**: Output image dimensions
- **Batch Size**: Number of images generated simultaneously

## Security Considerations

### Model Validation
The application validates models for:
- File integrity (checksum verification)
- Compatible format (SafeTensors preferred)
- Malware scanning (basic file analysis)

### Safe Model Sources
Only download models from trusted sources:
- ✅ Hugging Face (verified models)
- ✅ CivitAI (community reviewed)
- ✅ Official Stability AI releases
- ❌ Unknown or suspicious sources

### Privacy Benefits
Local models provide:
- Complete offline operation
- No data sent to external servers
- Full control over generated content
- No usage tracking or analytics

## Troubleshooting

### Common Issues
See [TROUBLESHOOTING_GUIDE.md](TROUBLESHOOTING_GUIDE.md) for detailed solutions to:
- Model detection failures
- Memory errors
- Generation failures
- Performance issues

### Getting Help
If you encounter issues:
1. Check the troubleshooting guide
2. Review application logs
3. Verify model compatibility
4. Check system requirements
5. Create a GitHub issue with details

## Advanced Topics

### Multiple Model Management
- Switch between models for different styles
- Automatic model selection based on content type
- Model-specific prompt optimization

### Custom Model Training
For advanced users interested in training custom models:
- Use Dreambooth or LoRA techniques
- Train on personal datasets
- Integrate custom models following the same format

### Performance Monitoring
Monitor model performance:
- Generation time tracking
- Memory usage monitoring
- Quality metrics analysis
- User satisfaction feedback

## Updates and Maintenance

### Model Updates
- Check for model updates regularly
- Replace outdated models with newer versions
- Backup working configurations before updates

### Application Updates
- Model compatibility may change with app updates
- Check release notes for model-related changes
- Test models after application updates

## Legal and Ethical Considerations

### Content Guidelines
- Ensure compliance with local laws
- Respect intellectual property rights
- Use models responsibly
- Consider ethical implications of generated content

### Model Licensing
- Check model licenses before use
- Some models have usage restrictions
- Commercial use may require different licenses
- Respect creator attribution requirements