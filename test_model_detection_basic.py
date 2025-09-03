#!/usr/bin/env python3
"""
Basic test script for local model detection (without requiring ML libraries)
"""

import asyncio
import sys
import struct
import json
from pathlib import Path

# Add the python-backend directory to the path
sys.path.insert(0, 'python-backend')

async def test_basic_safetensors_validation():
    """Test basic safetensors file validation without requiring the library"""
    print("🔍 Testing Basic Safetensors Validation")
    print("=" * 40)
    
    models_dir = Path("models/imgModel")
    safetensors_files = list(models_dir.glob("*.safetensors"))
    
    if not safetensors_files:
        print("❌ No .safetensors files found")
        return False
    
    for file_path in safetensors_files:
        print(f"\n📁 Testing file: {file_path.name}")
        
        try:
            # Basic file size check
            file_size = file_path.stat().st_size
            size_mb = round(file_size / (1024 * 1024), 2)
            print(f"   Size: {size_mb} MB")
            
            if file_size < 1024:  # Less than 1KB
                print("   ❌ File too small to be a valid model")
                continue
            
            # Try to read the safetensors header
            with open(file_path, 'rb') as f:
                # Read header length (first 8 bytes)
                header_size_bytes = f.read(8)
                if len(header_size_bytes) < 8:
                    print("   ❌ Invalid safetensors header: file too short")
                    continue
                
                # Unpack header size
                header_size = struct.unpack('<Q', header_size_bytes)[0]
                print(f"   Header size: {header_size} bytes")
                
                # Validate header size is reasonable
                if header_size > 100 * 1024 * 1024:  # 100MB header seems excessive
                    print("   ❌ Safetensors header size too large")
                    continue
                
                # Try to read and parse header
                header_bytes = f.read(header_size)
                if len(header_bytes) < header_size:
                    print("   ❌ Could not read complete safetensors header")
                    continue
                
                try:
                    header = json.loads(header_bytes.decode('utf-8'))
                    
                    # Validate header structure
                    if not isinstance(header, dict):
                        print("   ❌ Invalid safetensors header format")
                        continue
                    
                    # Count tensors
                    tensor_count = len([k for k in header.keys() if k != '__metadata__'])
                    print(f"   Tensors found: {tensor_count}")
                    
                    if tensor_count == 0:
                        print("   ❌ No tensors found in safetensors file")
                        continue
                    
                    # Check for metadata
                    if '__metadata__' in header:
                        metadata = header['__metadata__']
                        print(f"   Metadata keys: {list(metadata.keys())}")
                    
                    print("   ✅ Basic safetensors validation passed")
                    
                except json.JSONDecodeError:
                    print("   ❌ Could not parse safetensors header JSON")
                    continue
        
        except Exception as e:
            print(f"   ❌ Validation error: {e}")
            continue
    
    return True

async def test_model_type_detection():
    """Test model type detection from filenames"""
    print("\n🏷️  Testing Model Type Detection")
    print("=" * 35)
    
    models_dir = Path("models/imgModel")
    model_files = list(models_dir.glob("*"))
    
    # Model type detection patterns (copied from LocalModelManager)
    model_patterns = {
        'sdxl': ['xl', 'sdxl', 'stable-diffusion-xl'],
        'sd15': ['v1-5', 'sd15', 'stable-diffusion-v1'],
        'flux': ['flux', 'artful', 'getphat'],
        'realistic': ['realistic', 'vision', 'photo'],
        'anime': ['anime', 'waifu', 'nai'],
        'nsfw': ['nsfw', 'adult', 'xxx', 'erotic', 'nude']
    }
    
    def detect_model_type(filename: str) -> str:
        """Detect model type from filename"""
        filename_lower = filename.lower()
        
        for model_type, patterns in model_patterns.items():
            for pattern in patterns:
                if pattern in filename_lower:
                    return model_type
        
        # Default detection based on common patterns
        if 'xl' in filename_lower or 'sdxl' in filename_lower:
            return 'sdxl'
        elif 'flux' in filename_lower:
            return 'flux'
        else:
            return 'sd15'  # Default to SD 1.5
    
    def detect_nsfw_capability(filename: str) -> bool:
        """Detect if model is NSFW capable from filename"""
        filename_lower = filename.lower()
        nsfw_indicators = ['nsfw', 'adult', 'xxx', 'erotic', 'nude', 'artful', 'realistic']
        return any(indicator in filename_lower for indicator in nsfw_indicators)
    
    def detect_style(filename: str) -> str:
        """Detect model style from filename"""
        filename_lower = filename.lower()
        
        if any(pattern in filename_lower for pattern in ['realistic', 'photo', 'vision']):
            return 'photorealistic'
        elif any(pattern in filename_lower for pattern in ['anime', 'waifu', 'nai']):
            return 'anime'
        elif any(pattern in filename_lower for pattern in ['art', 'paint', 'creative']):
            return 'artistic'
        else:
            return 'versatile'
    
    for model_file in model_files:
        if model_file.is_file() and model_file.suffix.lower() in ['.safetensors', '.gguf']:
            filename = model_file.name
            model_type = detect_model_type(filename)
            nsfw_capable = detect_nsfw_capability(filename)
            style = detect_style(filename)
            
            print(f"\n📄 {filename}")
            print(f"   Type: {model_type}")
            print(f"   NSFW Capable: {nsfw_capable}")
            print(f"   Style: {style}")
    
    return True

async def test_directory_structure():
    """Test the models directory structure"""
    print("\n📁 Testing Directory Structure")
    print("=" * 30)
    
    models_dir = Path("models/imgModel")
    
    print(f"Models directory: {models_dir}")
    print(f"Directory exists: {models_dir.exists()}")
    
    if models_dir.exists():
        all_files = list(models_dir.iterdir())
        model_files = [f for f in all_files if f.is_file()]
        supported_files = [f for f in model_files if f.suffix.lower() in ['.safetensors', '.gguf']]
        
        print(f"Total files: {len(all_files)}")
        print(f"Model files: {len(model_files)}")
        print(f"Supported formats: {len(supported_files)}")
        
        print("\nSupported model files:")
        for file in supported_files:
            size_mb = round(file.stat().st_size / (1024 * 1024), 2)
            print(f"  - {file.name} ({size_mb} MB, {file.suffix})")
        
        return len(supported_files) > 0
    else:
        print("❌ Models directory does not exist")
        return False

async def main():
    """Main test function"""
    print("🧪 Basic Model Detection Test Suite")
    print("=" * 40)
    print("(Testing without ML library dependencies)")
    
    # Test directory structure
    has_models = await test_directory_structure()
    
    if not has_models:
        print("\n⚠️  No model files found for testing")
        return
    
    # Test model type detection
    await test_model_type_detection()
    
    # Test basic safetensors validation
    await test_basic_safetensors_validation()
    
    print("\n✅ Basic tests completed!")
    print("📝 Note: Full validation requires installing:")
    print("   - pip install diffusers torch safetensors")

if __name__ == "__main__":
    asyncio.run(main())