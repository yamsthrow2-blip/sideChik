#!/usr/bin/env python3
"""
Model download script for AI Girlfriend Assistant
Downloads essential AI models for offline operation
"""

import os
import sys
import requests
from pathlib import Path
from typing import List, Dict
import json

class ModelDownloader:
    def __init__(self):
        self.models_dir = Path("../models")
        self.models_dir.mkdir(exist_ok=True)
        
        # Essential models for basic functionality
        self.essential_models = {
            "language": {
                "name": "Phi-3-mini-4k-instruct-q4.gguf",
                "url": "https://huggingface.co/microsoft/Phi-3-mini-4k-instruct-gguf/resolve/main/Phi-3-mini-4k-instruct-q4_k_m.gguf",
                "size": "2.4GB",
                "description": "Lightweight language model for basic conversations"
            },
            "embedding": {
                "name": "all-MiniLM-L6-v2",
                "url": "sentence-transformers/all-MiniLM-L6-v2",
                "size": "90MB",
                "description": "Sentence embeddings for memory system"
            },
            "image": {
                "name": "stable-diffusion-xl-base-1.0",
                "url": "stabilityai/stable-diffusion-xl-base-1.0",
                "size": "6.9GB",
                "description": "Base image generation model"
            }
        }
    
    def download_file(self, url: str, filepath: Path, description: str = ""):
        """Download a file with progress bar"""
        print(f"Downloading {description}...")
        print(f"URL: {url}")
        print(f"Destination: {filepath}")
        
        try:
            response = requests.get(url, stream=True)
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0
            
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        
                        if total_size > 0:
                            progress = (downloaded / total_size) * 100
                            print(f"\rProgress: {progress:.1f}%", end="", flush=True)
            
            print(f"\n✓ Downloaded {description}")
            return True
            
        except Exception as e:
            print(f"\n✗ Failed to download {description}: {e}")
            return False
    
    def download_huggingface_model(self, model_id: str, local_dir: Path):
        """Download a model from Hugging Face"""
        try:
            from huggingface_hub import snapshot_download
            
            print(f"Downloading Hugging Face model: {model_id}")
            snapshot_download(
                repo_id=model_id,
                local_dir=local_dir,
                local_dir_use_symlinks=False
            )
            print(f"✓ Downloaded {model_id}")
            return True
            
        except ImportError:
            print("huggingface_hub not installed. Installing...")
            os.system("pip install huggingface_hub")
            return self.download_huggingface_model(model_id, local_dir)
        except Exception as e:
            print(f"✗ Failed to download {model_id}: {e}")
            return False
    
    def check_existing_models(self):
        """Check which models are already downloaded"""
        existing = {}
        
        for category, model_info in self.essential_models.items():
            model_path = self.models_dir / category / model_info["name"]
            existing[category] = model_path.exists()
            
            if existing[category]:
                print(f"✓ {model_info['name']} already exists")
            else:
                print(f"✗ {model_info['name']} needs to be downloaded")
        
        return existing
    
    def download_essential_models(self):
        """Download all essential models"""
        print("AI Girlfriend Assistant - Model Downloader")
        print("=" * 50)
        
        existing = self.check_existing_models()
        
        for category, model_info in self.essential_models.items():
            if existing[category]:
                continue
            
            category_dir = self.models_dir / category
            category_dir.mkdir(exist_ok=True)
            
            if category == "language":
                # Download GGUF model directly
                model_path = category_dir / model_info["name"]
                self.download_file(
                    model_info["url"],
                    model_path,
                    f"{model_info['name']} ({model_info['size']})"
                )
            
            elif category in ["embedding", "image"]:
                # Download from Hugging Face
                model_dir = category_dir / model_info["name"]
                self.download_huggingface_model(
                    model_info["url"],
                    model_dir
                )
        
        print("\n" + "=" * 50)
        print("Model download complete!")
        print("You can now start the AI Girlfriend Assistant.")
    
    def create_model_config(self):
        """Create model configuration file"""
        config = {
            "models": {
                "language": {
                    "default": "Phi-3-mini-4k-instruct-q4.gguf",
                    "path": "models/language/Phi-3-mini-4k-instruct-q4.gguf"
                },
                "embedding": {
                    "default": "all-MiniLM-L6-v2",
                    "path": "models/embedding/all-MiniLM-L6-v2"
                },
                "image": {
                    "default": "stable-diffusion-xl-base-1.0",
                    "path": "models/image/stable-diffusion-xl-base-1.0"
                }
            }
        }
        
        config_path = self.models_dir / "config.json"
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)
        
        print(f"✓ Created model configuration: {config_path}")

if __name__ == "__main__":
    downloader = ModelDownloader()
    
    if len(sys.argv) > 1 and sys.argv[1] == "--check":
        downloader.check_existing_models()
    else:
        downloader.download_essential_models()
        downloader.create_model_config()