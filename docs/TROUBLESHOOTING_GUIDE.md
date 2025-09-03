# Image Generation Troubleshooting Guide

This guide helps you diagnose and resolve common issues with image generation in the AI Girlfriend Assistant application.

## Quick Diagnosis

### Is Image Generation Working?
1. **Check Model Status**: Open Model Manager to see if models are loaded
2. **Test Generation**: Try generating a simple image with basic prompt
3. **Check Logs**: Look for error messages in the application console
4. **Verify Resources**: Ensure sufficient GPU/CPU memory available

## Common Issues and Solutions

### 1. No Models Detected

#### Symptoms
- "No models found" error message
- Empty model list in Model Manager
- Image generation unavailable

#### Causes and Solutions

**Missing Model Files**
- **Cause**: No `.safetensors` files in `models/imgModel/` directory
- **Solution**: Download and place compatible models in the directory
- **Verification**: Check that files exist and have `.safetensors` extension

**Incorrect File Format**
- **Cause**: Models in unsupported format (`.ckpt`, `.bin`, etc.)
- **Solution**: Convert to `.safetensors` format or download compatible versions
- **Tools**: Use conversion tools or download SafeTensors versions

**Permission Issues**
- **Cause**: Application cannot read model files
- **Solution**: Check file permissions and run application as administrator if needed
- **Verification**: Ensure read permissions on model directory and files

### 2. Model Loading Failures

#### Symptoms
- Models detected but fail to load
- "Model loading error" messages
- Application crashes during model initialization

#### Causes and Solutions

**Insufficient Memory**
- **Cause**: Not enough GPU VRAM or system RAM
- **Solution**: 
  - Close other GPU-intensive applications
  - Reduce model quality settings
  - Enable CPU fallback mode
- **Prevention**: Check system requirements before downloading large models

**Corrupted Model Files**
- **Cause**: Incomplete download or file corruption
- **Solution**: Re-download model files from original source
- **Verification**: Check file size matches expected size from source

**Incompatible Model Architecture**
- **Cause**: Model not compatible with current Stable Diffusion version
- **Solution**: Download models specifically compatible with SDXL/SD1.5
- **Check**: Verify model specifications before download

### 3. Image Generation Failures

#### Symptoms
- Generation starts but fails to complete
- Black or corrupted output images
- Timeout errors during generation

#### Causes and Solutions

**Memory Overflow**
- **Cause**: Model runs out of memory during generation
- **Solution**:
  - Reduce image resolution (512x512 instead of 1024x1024)
  - Lower batch size to 1
  - Reduce number of steps
  - Enable memory optimization settings

**Invalid Prompts**
- **Cause**: Prompts contain unsupported tokens or formatting
- **Solution**:
  - Simplify prompts
  - Remove special characters
  - Use standard English descriptions
  - Avoid extremely long prompts (>200 words)

**Hardware Issues**
- **Cause**: GPU driver problems or hardware instability
- **Solution**:
  - Update GPU drivers
  - Check GPU temperature and stability
  - Test with CPU generation mode
  - Restart application and system

### 4. Performance Issues

#### Symptoms
- Very slow image generation (>5 minutes)
- Application becomes unresponsive
- High memory usage

#### Causes and Solutions

**CPU Generation Mode**
- **Cause**: Automatic fallback to CPU due to insufficient GPU memory
- **Solution**:
  - Free up GPU memory
  - Use smaller models
  - Reduce generation settings
- **Expected**: CPU generation is 10-20x slower than GPU

**Suboptimal Settings**
- **Cause**: High quality settings on limited hardware
- **Solution**:
  - Use "Draft" or "Standard" quality presets
  - Reduce image resolution
  - Lower step count (15-25 steps)
  - Disable high-quality samplers

**Background Processes**
- **Cause**: Other applications using GPU/CPU resources
- **Solution**:
  - Close unnecessary applications
  - Disable GPU-intensive background processes
  - Monitor resource usage during generation

### 5. Character Consistency Issues

#### Symptoms
- Generated images don't match agent appearance
- Inconsistent character features across images
- Appearance settings not reflected in images

#### Causes and Solutions

**Appearance Profile Not Applied**
- **Cause**: Character consistency engine not properly integrating appearance data
- **Solution**:
  - Verify appearance settings are saved
  - Regenerate character profile
  - Check for appearance data in agent configuration
- **Debug**: Check logs for character consistency engine messages

**Conflicting Prompts**
- **Cause**: Manual prompts override appearance settings
- **Solution**:
  - Use appearance-based generation instead of manual prompts
  - Ensure manual prompts align with character appearance
  - Clear conflicting prompt elements

**Model Limitations**
- **Cause**: Model not trained on specific appearance combinations
- **Solution**:
  - Try different models for better character representation
  - Adjust appearance settings to model capabilities
  - Use models specifically trained for character consistency

### 6. Asynchronous Generation Issues

#### Symptoms
- Chat interface freezes during image generation
- Images don't appear in chat after generation
- Queue system not working properly

#### Causes and Solutions

**WebSocket Connection Issues**
- **Cause**: Connection problems between frontend and backend
- **Solution**:
  - Restart application
  - Check network connectivity
  - Verify WebSocket service is running
- **Debug**: Check browser developer tools for WebSocket errors

**Queue System Overload**
- **Cause**: Too many simultaneous generation requests
- **Solution**:
  - Wait for current generations to complete
  - Reduce concurrent request limits
  - Clear generation queue if stuck
- **Prevention**: Limit rapid-fire generation requests

**Image Storage Issues**
- **Cause**: Problems saving or retrieving generated images
- **Solution**:
  - Check disk space availability
  - Verify write permissions to data directory
  - Clear old generated images if storage full
- **Maintenance**: Regular cleanup of old images

## Diagnostic Tools

### Application Logs
**Location**: Check application console or log files
**What to Look For**:
- Model loading messages
- Error stack traces
- Memory usage warnings
- Generation timing information

### System Monitoring
**GPU Usage**: Use Task Manager or GPU-Z to monitor VRAM usage
**CPU Usage**: Monitor CPU load during generation
**Memory Usage**: Check system RAM consumption
**Disk Space**: Ensure sufficient space for models and generated images

### Test Generation
**Simple Test**: Generate image with prompt "a simple red apple"
**Character Test**: Generate image using appearance settings
**Performance Test**: Time generation with different quality settings

## Advanced Troubleshooting

### Model Validation
```python
# Check model integrity
import torch
model = torch.load("models/imgModel/model.safetensors")
print(f"Model keys: {list(model.keys())[:10]}")
```

### Memory Debugging
```python
# Monitor GPU memory
import torch
if torch.cuda.is_available():
    print(f"GPU Memory: {torch.cuda.memory_allocated()/1024**3:.2f}GB")
    print(f"GPU Memory Cached: {torch.cuda.memory_reserved()/1024**3:.2f}GB")
```

### Configuration Reset
If all else fails, reset to default configuration:
1. Backup current settings
2. Delete configuration files
3. Restart application
4. Reconfigure with minimal settings
5. Test basic functionality

## Getting Additional Help

### Before Seeking Help
1. Check this troubleshooting guide thoroughly
2. Review application logs for specific error messages
3. Test with minimal configuration
4. Document exact steps to reproduce the issue

### Information to Provide
When seeking help, include:
- **System Specifications**: OS, GPU, RAM, storage
- **Model Information**: Which models, file sizes, sources
- **Error Messages**: Exact error text and stack traces
- **Steps to Reproduce**: Detailed reproduction steps
- **Screenshots**: Visual evidence of the issue

### Support Channels
- **GitHub Issues**: For bug reports and feature requests
- **Documentation**: Check latest documentation updates
- **Community Forums**: User community discussions
- **Developer Contact**: For critical issues

## Prevention Tips

### Regular Maintenance
- **Update Models**: Keep models updated to latest versions
- **Clean Storage**: Regularly clean old generated images
- **Monitor Resources**: Keep track of system resource usage
- **Backup Settings**: Save working configurations

### Best Practices
- **Start Simple**: Begin with basic settings and gradually increase complexity
- **Test Changes**: Test one change at a time when troubleshooting
- **Monitor Performance**: Keep track of generation times and quality
- **Stay Updated**: Keep application and drivers updated

### Resource Management
- **Plan Storage**: Ensure adequate disk space for models and images
- **Manage Memory**: Close unnecessary applications during generation
- **Schedule Maintenance**: Regular system maintenance and cleanup
- **Monitor Health**: Keep track of hardware temperatures and stability