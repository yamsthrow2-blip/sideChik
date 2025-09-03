#!/usr/bin/env python3
"""
Comprehensive GPU and Model Testing Script
Tests GPU detection, model loading, and image generation with all available models.
"""

import sys
import os
import torch
import logging
import time
import psutil
from pathlib import Path
import json
from datetime import datetime

# Add the services directory to the Python path
sys.path.append(os.path.join(os.path.dirname(__file__), 'services'))
sys.path.append(os.path.join(os.path.dirname(__file__)))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ComprehensiveGPUModelTester:
    """Comprehensive tester for GPU detection and model performance."""
    
    def __init__(self):
        self.test_results = {
            'timestamp': datetime.now().isoformat(),
            'gpu_detection': {},
            'model_tests': {},
            'system_info': {},
            'errors': []
        }
        
        # Available models in the models/imgModel directory
        self.available_models = [
            'ArtfulNSFWV2Flux.safetensors',
            'getphatFLUXReality_v11Softcore.safetensors', 
            'realisticVisionV60B1_v51HyperVAE.safetensors'
        ]
        
        self.models_path = Path(os.path.dirname(__file__)).parent / 'models' / 'imgModel'
        
    def get_system_info(self):
        """Collect system information."""
        print("\n" + "="*60)
        print("SYSTEM INFORMATION")
        print("="*60)
        
        try:
            # CPU info
            cpu_info = {
                'cpu_count': psutil.cpu_count(),
                'cpu_percent': psutil.cpu_percent(interval=1),
                'memory_total_gb': psutil.virtual_memory().total / (1024**3),
                'memory_available_gb': psutil.virtual_memory().available / (1024**3),
                'memory_percent': psutil.virtual_memory().percent
            }
            
            # PyTorch info
            pytorch_info = {
                'version': torch.__version__,
                'cuda_available': torch.cuda.is_available(),
                'cuda_version': torch.version.cuda if torch.cuda.is_available() else None,
                'device_count': torch.cuda.device_count() if torch.cuda.is_available() else 0
            }
            
            self.test_results['system_info'] = {
                'cpu': cpu_info,
                'pytorch': pytorch_info
            }
            
            print(f"CPU Cores: {cpu_info['cpu_count']}")
            print(f"CPU Usage: {cpu_info['cpu_percent']:.1f}%")
            print(f"RAM Total: {cpu_info['memory_total_gb']:.1f} GB")
            print(f"RAM Available: {cpu_info['memory_available_gb']:.1f} GB")
            print(f"RAM Usage: {cpu_info['memory_percent']:.1f}%")
            print(f"PyTorch Version: {pytorch_info['version']}")
            print(f"CUDA Available: {pytorch_info['cuda_available']}")
            
            if pytorch_info['cuda_available']:
                print(f"CUDA Version: {pytorch_info['cuda_version']}")
                print(f"GPU Count: {pytorch_info['device_count']}")
            
            return True
            
        except Exception as e:
            error_msg = f"Error collecting system info: {e}"
            print(f"❌ {error_msg}")
            self.test_results['errors'].append(error_msg)
            return False
    
    def test_gpu_detection(self):
        """Test GPU detection and classification."""
        print("\n" + "="*60)
        print("GPU DETECTION AND CLASSIFICATION")
        print("="*60)
        
        try:
            gpu_results = {
                'cuda_available': torch.cuda.is_available(),
                'device_count': 0,
                'devices': [],
                'selected_device': None,
                'device_type': 'unknown'
            }
            
            if torch.cuda.is_available():
                gpu_results['device_count'] = torch.cuda.device_count()
                
                # Enumerate all GPUs
                for i in range(torch.cuda.device_count()):
                    props = torch.cuda.get_device_properties(i)
                    memory_gb = props.total_memory / (1024**3)
                    
                    # Classify GPU type
                    gpu_name = props.name.lower()
                    if any(keyword in gpu_name for keyword in ['rtx', 'gtx', 'quadro', 'tesla', 'titan']):
                        gpu_type = "DEDICATED_NVIDIA"
                    elif 'intel' in gpu_name and ('uhd' in gpu_name or 'iris' in gpu_name):
                        gpu_type = "INTEGRATED_INTEL"
                    elif 'amd' in gpu_name:
                        if 'vega' in gpu_name or 'ryzen' in gpu_name:
                            gpu_type = "INTEGRATED_AMD"
                        else:
                            gpu_type = "DEDICATED_AMD"
                    else:
                        gpu_type = "UNKNOWN"
                    
                    device_info = {
                        'index': i,
                        'name': props.name,
                        'memory_gb': memory_gb,
                        'compute_capability': f"{props.major}.{props.minor}",
                        'multiprocessors': props.multi_processor_count,
                        'type': gpu_type
                    }
                    
                    gpu_results['devices'].append(device_info)
                    
                    print(f"\n--- GPU {i} ---")
                    print(f"Name: {props.name}")
                    print(f"Memory: {memory_gb:.1f} GB")
                    print(f"Type: {gpu_type}")
                    print(f"Compute Capability: {props.major}.{props.minor}")
                
                # Select optimal device (prefer dedicated GPUs)
                dedicated_gpus = [d for d in gpu_results['devices'] if 'DEDICATED' in d['type']]
                if dedicated_gpus:
                    # Select dedicated GPU with most memory
                    selected = max(dedicated_gpus, key=lambda x: x['memory_gb'])
                    gpu_results['selected_device'] = selected['index']
                    gpu_results['device_type'] = 'dedicated'
                    print(f"\n✅ Selected dedicated GPU {selected['index']}: {selected['name']}")
                else:
                    # Fallback to first available GPU
                    gpu_results['selected_device'] = 0
                    gpu_results['device_type'] = 'integrated'
                    print(f"\n⚠️  Using integrated GPU {gpu_results['devices'][0]['name']}")
                    
            else:
                print("❌ No CUDA GPUs detected")
                gpu_results['selected_device'] = 'cpu'
                gpu_results['device_type'] = 'cpu'
            
            self.test_results['gpu_detection'] = gpu_results
            return gpu_results['selected_device']
            
        except Exception as e:
            error_msg = f"Error in GPU detection: {e}"
            print(f"❌ {error_msg}")
            self.test_results['errors'].append(error_msg)
            return None
    
    def test_model_availability(self):
        """Test which models are available."""
        print("\n" + "="*60)
        print("MODEL AVAILABILITY CHECK")
        print("="*60)
        
        available_models = []
        
        print(f"Checking models in: {self.models_path}")
        
        for model_name in self.available_models:
            model_path = self.models_path / model_name
            if model_path.exists():
                size_mb = model_path.stat().st_size / (1024**2)
                print(f"✅ {model_name} ({size_mb:.1f} MB)")
                available_models.append({
                    'name': model_name,
                    'path': str(model_path),
                    'size_mb': size_mb
                })
            else:
                print(f"❌ {model_name} - Not found")
        
        print(f"\nFound {len(available_models)} out of {len(self.available_models)} models")
        return available_models
    
    def test_image_generation_service(self, selected_device):
        """Test the image generation service."""
        print("\n" + "="*60)
        print("IMAGE GENERATION SERVICE TEST")
        print("="*60)
        
        try:
            # Import services
            from image_generation_service import ImageGenerationService
            from image_generation_performance_optimizer import ImageGenerationPerformanceOptimizer
            
            # Initialize services
            optimizer = ImageGenerationPerformanceOptimizer()
            service = ImageGenerationService()
            
            # Get device info
            device = optimizer.get_optimal_device()
            device_info = optimizer.get_device_info()
            
            print(f"Service initialized successfully")
            print(f"Optimal device: {device}")
            print(f"Device info: {device_info}")
            
            return service, device, device_info
            
        except Exception as e:
            error_msg = f"Error initializing image generation service: {e}"
            print(f"❌ {error_msg}")
            self.test_results['errors'].append(error_msg)
            return None, None, None
    
    async def test_model_generation(self, service, model_info, device):
        """Test image generation with a specific model."""
        model_name = model_info['name']
        print(f"\n--- Testing {model_name} ---")
        
        test_result = {
            'model_name': model_name,
            'success': False,
            'generation_time': None,
            'memory_usage': {},
            'error': None
        }
        
        try:
            # Record initial memory
            if torch.cuda.is_available() and str(device).startswith('cuda'):
                initial_memory = torch.cuda.memory_allocated(device) / (1024**2)
                test_result['memory_usage']['initial_mb'] = initial_memory
            
            # Test parameters - using correct parameter names for the service
            prompt = f"A beautiful landscape painting, test image for {model_name.split('.')[0]}"
            agent_id = "test_agent_gpu_validation"  # Required parameter
            
            print(f"Prompt: {prompt}")
            print(f"Agent ID: {agent_id}")
            print(f"Model: {model_name}")
            
            # Generate image with correct parameters
            start_time = time.time()
            result = await service.generate_image(
                agent_id=agent_id,
                prompt=prompt,
                width=512,
                height=512,
                steps=10,  # Correct parameter name
                guidance_scale=7.5,
                quality="draft",  # Use draft quality for faster testing
                nsfw=False
            )
            generation_time = time.time() - start_time
            
            test_result['generation_time'] = generation_time
            
            # Record final memory
            if torch.cuda.is_available() and str(device).startswith('cuda'):
                final_memory = torch.cuda.memory_allocated(device) / (1024**2)
                test_result['memory_usage']['final_mb'] = final_memory
                test_result['memory_usage']['used_mb'] = final_memory - initial_memory
            
            if result and result.get('success', False):
                print(f"✅ Generation successful in {generation_time:.2f}s")
                if 'image_id' in result:
                    print(f"Image ID: {result['image_id']}")
                if 'image_data' in result:
                    print(f"Image data available: {len(result['image_data']) if result['image_data'] else 0} bytes")
                test_result['success'] = True
                test_result['image_id'] = result.get('image_id')
            else:
                error_msg = result.get('error', 'Unknown error') if result else 'No result returned'
                print(f"❌ Generation failed: {error_msg}")
                test_result['error'] = error_msg
                
        except Exception as e:
            error_msg = f"Exception during generation: {e}"
            print(f"❌ {error_msg}")
            test_result['error'] = error_msg
        
        return test_result
    
    def run_comprehensive_test(self):
        """Run the complete test suite."""
        print("🚀 Starting Comprehensive GPU and Model Testing")
        print("="*80)
        
        # Step 1: System Info
        self.get_system_info()
        
        # Step 2: GPU Detection
        selected_device = self.test_gpu_detection()
        
        # Step 3: Model Availability
        available_models = self.test_model_availability()
        
        if not available_models:
            print("\n❌ No models available for testing")
            return self.test_results
        
        # Step 4: Initialize Services
        service, device, device_info = self.test_image_generation_service(selected_device)
        
        if not service:
            print("\n❌ Could not initialize image generation service")
            return self.test_results
        
        # Step 5: Test Each Model
        print("\n" + "="*60)
        print("MODEL GENERATION TESTING")
        print("="*60)
        
        # Run async model tests
        import asyncio
        
        async def run_model_tests():
            for model_info in available_models:
                test_result = await self.test_model_generation(service, model_info, device)
                self.test_results['model_tests'][model_info['name']] = test_result
                
                # Clean up GPU memory between tests
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
                    time.sleep(1)  # Brief pause
        
        # Run the async tests
        try:
            asyncio.run(run_model_tests())
        except Exception as e:
            print(f"❌ Error running model tests: {e}")
            self.test_results['errors'].append(f"Model testing error: {e}")
        
        # Step 6: Final Summary
        self.print_final_summary()
        
        return self.test_results
    
    def print_final_summary(self):
        """Print comprehensive test summary."""
        print("\n" + "="*80)
        print("COMPREHENSIVE TEST SUMMARY")
        print("="*80)
        
        # GPU Summary
        gpu_info = self.test_results['gpu_detection']
        print(f"\n🖥️  GPU DETECTION:")
        print(f"CUDA Available: {'✅' if gpu_info.get('cuda_available') else '❌'}")
        print(f"Device Count: {gpu_info.get('device_count', 0)}")
        print(f"Selected Device: {gpu_info.get('selected_device', 'None')}")
        print(f"Device Type: {gpu_info.get('device_type', 'unknown').upper()}")
        
        if gpu_info.get('device_type') == 'dedicated':
            print("🎉 SUCCESS: Dedicated GPU is being used!")
        elif gpu_info.get('device_type') == 'integrated':
            print("⚠️  WARNING: Using integrated GPU (shared RAM)")
        else:
            print("❌ ISSUE: No GPU acceleration available")
        
        # Model Test Summary
        model_tests = self.test_results['model_tests']
        successful_tests = sum(1 for test in model_tests.values() if test['success'])
        total_tests = len(model_tests)
        
        print(f"\n🎨 MODEL TESTING:")
        print(f"Models Tested: {total_tests}")
        print(f"Successful: {successful_tests}")
        print(f"Failed: {total_tests - successful_tests}")
        
        for model_name, result in model_tests.items():
            status = "✅" if result['success'] else "❌"
            time_str = f" ({result['generation_time']:.2f}s)" if result['generation_time'] else ""
            print(f"  {status} {model_name}{time_str}")
            
            if result.get('error'):
                print(f"    Error: {result['error']}")
        
        # System Performance
        system_info = self.test_results['system_info']
        if system_info:
            cpu_info = system_info.get('cpu', {})
            print(f"\n💻 SYSTEM PERFORMANCE:")
            print(f"RAM Usage: {cpu_info.get('memory_percent', 0):.1f}%")
            print(f"CPU Usage: {cpu_info.get('cpu_percent', 0):.1f}%")
        
        # Errors
        if self.test_results['errors']:
            print(f"\n⚠️  ERRORS ENCOUNTERED:")
            for error in self.test_results['errors']:
                print(f"  - {error}")
        
        # Final Verdict
        if gpu_info.get('device_type') == 'dedicated' and successful_tests > 0:
            print("\n🎉 OVERALL RESULT: SUCCESS")
            print("✅ Dedicated GPU detected and working")
            print("✅ Image generation functional")
        elif successful_tests > 0:
            print("\n⚠️  OVERALL RESULT: PARTIAL SUCCESS")
            print("✅ Image generation working")
            print("⚠️  Not using dedicated GPU")
        else:
            print("\n❌ OVERALL RESULT: FAILURE")
            print("❌ Image generation not working")
    
    def save_results(self, filename='gpu_model_test_results.json'):
        """Save test results to JSON file."""
        try:
            results_path = Path(os.path.dirname(__file__)) / filename
            with open(results_path, 'w') as f:
                json.dump(self.test_results, f, indent=2)
            print(f"\n📄 Results saved to: {results_path}")
        except Exception as e:
            print(f"\n❌ Could not save results: {e}")

def main():
    """Main test execution."""
    tester = ComprehensiveGPUModelTester()
    
    try:
        results = tester.run_comprehensive_test()
        tester.save_results()
        
        # Return success code based on results
        gpu_info = results['gpu_detection']
        model_tests = results['model_tests']
        successful_tests = sum(1 for test in model_tests.values() if test['success'])
        
        if gpu_info.get('device_type') == 'dedicated' and successful_tests > 0:
            return 0  # Success
        elif successful_tests > 0:
            return 1  # Partial success
        else:
            return 2  # Failure
            
    except Exception as e:
        print(f"\n💥 CRITICAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        return 3  # Critical failure

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)