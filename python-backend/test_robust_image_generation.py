#!/usr/bin/env python3
"""
Comprehensive Test for Robust Image Generation System

Tests the robust model loading and safe image generation systems
to ensure server stability and proper error handling.
"""

import asyncio
import logging
import time
import sys
import os
from pathlib import Path
from typing import Dict, List, Any

# Add the current directory to the path
sys.path.append(str(Path(__file__).parent))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class RobustImageGenerationTester:
    """Comprehensive tester for robust image generation system"""
    
    def __init__(self):
        self.test_results = []
        self.models_tested = []
        self.generation_tests = []
        
    async def run_all_tests(self) -> Dict[str, Any]:
        """Run all tests and return comprehensive results"""
        logger.info("Starting comprehensive robust image generation tests")
        
        start_time = time.time()
        
        # Test 1: System Dependencies
        await self.test_system_dependencies()
        
        # Test 2: Model Detection
        await self.test_model_detection()
        
        # Test 3: Robust Model Loading
        await self.test_robust_model_loading()
        
        # Test 4: Safe Image Generation
        await self.test_safe_image_generation()
        
        # Test 5: Error Handling and Recovery
        await self.test_error_handling()
        
        # Test 6: Memory Management
        await self.test_memory_management()
        
        # Test 7: Server Stability Under Load
        await self.test_server_stability()
        
        total_time = time.time() - start_time
        
        # Compile results
        results = self._compile_test_results(total_time)
        
        # Print summary
        self._print_test_summary(results)
        
        return results
    
    async def test_system_dependencies(self):
        """Test system dependencies and availability"""
        logger.info("Testing system dependencies...")
        
        test_name = "System Dependencies"
        
        try:
            # Test PyTorch
            try:
                import torch
                torch_available = True
                cuda_available = torch.cuda.is_available()
                gpu_count = torch.cuda.device_count() if cuda_available else 0
            except ImportError:
                torch_available = False
                cuda_available = False
                gpu_count = 0
            
            # Test Diffusers
            try:
                import diffusers
                diffusers_available = True
            except ImportError:
                diffusers_available = False
            
            # Test SafeTensors
            try:
                import safetensors
                safetensors_available = True
            except ImportError:
                safetensors_available = False
            
            # Test system resources
            try:
                import psutil
                memory_gb = psutil.virtual_memory().total / (1024**3)
                cpu_count = psutil.cpu_count()
                psutil_available = True
            except ImportError:
                memory_gb = 0
                cpu_count = 0
                psutil_available = False
            
            self.test_results.append({
                'test_name': test_name,
                'status': 'PASS',
                'details': {
                    'torch_available': torch_available,
                    'cuda_available': cuda_available,
                    'gpu_count': gpu_count,
                    'diffusers_available': diffusers_available,
                    'safetensors_available': safetensors_available,
                    'psutil_available': psutil_available,
                    'system_memory_gb': memory_gb,
                    'cpu_count': cpu_count
                },
                'message': 'System dependencies checked successfully'
            })
            
            logger.info(f"✅ {test_name}: PyTorch={torch_available}, CUDA={cuda_available}, Diffusers={diffusers_available}")
            
        except Exception as e:
            self.test_results.append({
                'test_name': test_name,
                'status': 'FAIL',
                'error': str(e),
                'message': f'System dependency check failed: {e}'
            })
            logger.error(f"❌ {test_name}: {e}")
    
    async def test_model_detection(self):
        """Test model detection functionality"""
        logger.info("Testing model detection...")
        
        test_name = "Model Detection"
        
        try:
            from services.local_model_manager import get_local_model_manager
            
            model_manager = get_local_model_manager()
            detected_models = await model_manager.detect_models()
            
            self.models_tested = detected_models
            
            model_count = len(detected_models)
            valid_models = [m for m in detected_models if m.validated]
            nsfw_models = [m for m in detected_models if m.nsfw_capable]
            
            self.test_results.append({
                'test_name': test_name,
                'status': 'PASS' if model_count > 0 else 'WARN',
                'details': {
                    'total_models': model_count,
                    'valid_models': len(valid_models),
                    'nsfw_models': len(nsfw_models),
                    'model_list': [{
                        'name': m.name,
                        'type': m.model_type,
                        'size_mb': m.size // (1024*1024),
                        'validated': m.validated,
                        'nsfw_capable': m.nsfw_capable
                    } for m in detected_models]
                },
                'message': f'Detected {model_count} models, {len(valid_models)} valid'
            })
            
            logger.info(f"✅ {test_name}: Found {model_count} models ({len(valid_models)} valid)")
            
        except Exception as e:
            self.test_results.append({
                'test_name': test_name,
                'status': 'FAIL',
                'error': str(e),
                'message': f'Model detection failed: {e}'
            })
            logger.error(f"❌ {test_name}: {e}")
    
    async def test_robust_model_loading(self):
        """Test robust model loading with error handling"""
        logger.info("Testing robust model loading...")
        
        test_name = "Robust Model Loading"
        
        try:
            from services.robust_model_loader import get_robust_model_loader
            
            robust_loader = get_robust_model_loader()
            
            # Test with first available model
            if not self.models_tested:
                self.test_results.append({
                    'test_name': test_name,
                    'status': 'SKIP',
                    'message': 'No models available for testing'
                })
                logger.warning(f"⚠️ {test_name}: No models available")
                return
            
            test_model = self.models_tested[0]
            
            # Test memory check
            memory_ok, memory_msg = robust_loader.check_memory_requirements(test_model.path)
            
            # Test model loading
            result = await robust_loader.load_model_with_timeout(
                model_path=test_model.path,
                model_id=test_model.id,
                model_type=test_model.model_type,
                device="auto"
            )
            
            # Test unloading
            if result.success:
                unload_success = robust_loader.unload_model(test_model.id)
            else:
                unload_success = True  # Nothing to unload
            
            self.test_results.append({
                'test_name': test_name,
                'status': 'PASS' if result.success else 'FAIL',
                'details': {
                    'model_tested': test_model.name,
                    'memory_check': memory_ok,
                    'memory_message': memory_msg,
                    'load_success': result.success,
                    'load_time': result.load_time,
                    'memory_used': result.memory_used,
                    'warnings': result.warnings,
                    'unload_success': unload_success,
                    'error_message': result.error_message if not result.success else None
                },
                'message': f'Model loading test: {"SUCCESS" if result.success else "FAILED"}'
            })
            
            if result.success:
                logger.info(f"✅ {test_name}: Successfully loaded and unloaded {test_model.name}")
            else:
                logger.error(f"❌ {test_name}: Failed to load {test_model.name}: {result.error_message}")
            
        except Exception as e:
            self.test_results.append({
                'test_name': test_name,
                'status': 'FAIL',
                'error': str(e),
                'message': f'Robust model loading test failed: {e}'
            })
            logger.error(f"❌ {test_name}: {e}")
    
    async def test_safe_image_generation(self):
        """Test safe image generation functionality"""
        logger.info("Testing safe image generation...")
        
        test_name = "Safe Image Generation"
        
        try:
            from services.safe_image_generator import get_safe_image_generator
            from services.local_model_manager import get_local_model_manager
            
            safe_generator = get_safe_image_generator()
            model_manager = get_local_model_manager()
            
            # Skip if no models available
            if not self.models_tested:
                self.test_results.append({
                    'test_name': test_name,
                    'status': 'SKIP',
                    'message': 'No models available for generation testing'
                })
                logger.warning(f"⚠️ {test_name}: No models available")
                return
            
            # Try to load a model for testing
            test_model = self.models_tested[0]
            load_success = await model_manager.load_model(test_model.id)
            
            if not load_success:
                self.test_results.append({
                    'test_name': test_name,
                    'status': 'FAIL',
                    'message': 'Could not load model for generation testing'
                })
                logger.error(f"❌ {test_name}: Could not load model")
                return
            
            # Get pipeline
            pipeline = model_manager.get_pipeline(test_model.id)
            
            if pipeline is None:
                self.test_results.append({
                    'test_name': test_name,
                    'status': 'FAIL',
                    'message': 'Could not get pipeline for generation testing'
                })
                logger.error(f"❌ {test_name}: Could not get pipeline")
                return
            
            # Test generation with safe parameters
            generation_id = f"test_gen_{int(time.time())}"
            test_prompt = "a beautiful landscape, photorealistic, high quality"
            
            result = await safe_generator.safe_generate_with_pipeline(
                pipeline=pipeline,
                prompt=test_prompt,
                generation_id=generation_id,
                width=512,  # Small size for testing
                height=512,
                steps=20,   # Few steps for speed
                guidance_scale=7.5
            )
            
            # Clean up
            model_manager.unload_model(test_model.id)
            
            self.test_results.append({
                'test_name': test_name,
                'status': 'PASS' if result['success'] else 'FAIL',
                'details': {
                    'model_used': test_model.name,
                    'generation_success': result['success'],
                    'generation_time': result.get('generation_time', 0),
                    'error_message': result.get('error_message'),
                    'error_type': result.get('error_type')
                },
                'message': f'Image generation test: {"SUCCESS" if result["success"] else "FAILED"}'
            })
            
            if result['success']:
                logger.info(f"✅ {test_name}: Successfully generated image in {result.get('generation_time', 0):.2f}s")
            else:
                logger.error(f"❌ {test_name}: Generation failed: {result.get('error_message')}")
            
        except Exception as e:
            self.test_results.append({
                'test_name': test_name,
                'status': 'FAIL',
                'error': str(e),
                'message': f'Safe image generation test failed: {e}'
            })
            logger.error(f"❌ {test_name}: {e}")
    
    async def test_error_handling(self):
        """Test error handling and recovery mechanisms"""
        logger.info("Testing error handling...")
        
        test_name = "Error Handling"
        
        try:
            from services.robust_model_loader import get_robust_model_loader
            
            robust_loader = get_robust_model_loader()
            
            # Test 1: Invalid model path
            result1 = await robust_loader.load_model_with_timeout(
                model_path="/nonexistent/model.safetensors",
                model_id="invalid_model",
                model_type="sdxl"
            )
            
            # Test 2: Invalid model ID unload
            result2 = robust_loader.unload_model("nonexistent_model")
            
            # Test 3: Memory check with invalid path
            memory_ok, memory_msg = robust_loader.check_memory_requirements("/nonexistent/path")
            
            error_tests_passed = (
                not result1.success and  # Should fail gracefully
                not result2 and          # Should return False
                not memory_ok            # Should fail memory check
            )
            
            self.test_results.append({
                'test_name': test_name,
                'status': 'PASS' if error_tests_passed else 'FAIL',
                'details': {
                    'invalid_model_load': not result1.success,
                    'invalid_unload': not result2,
                    'invalid_memory_check': not memory_ok,
                    'error_messages': {
                        'load_error': result1.error_message,
                        'memory_error': memory_msg
                    }
                },
                'message': 'Error handling tests completed'
            })
            
            if error_tests_passed:
                logger.info(f"✅ {test_name}: All error conditions handled gracefully")
            else:
                logger.error(f"❌ {test_name}: Some error conditions not handled properly")
            
        except Exception as e:
            self.test_results.append({
                'test_name': test_name,
                'status': 'FAIL',
                'error': str(e),
                'message': f'Error handling test failed: {e}'
            })
            logger.error(f"❌ {test_name}: {e}")
    
    async def test_memory_management(self):
        """Test memory management and cleanup"""
        logger.info("Testing memory management...")
        
        test_name = "Memory Management"
        
        try:
            from services.robust_model_loader import get_robust_model_loader
            import gc
            
            robust_loader = get_robust_model_loader()
            
            # Get initial memory state
            initial_resources = robust_loader.get_system_resources()
            
            # Test cleanup
            robust_loader.cleanup_all_models()
            gc.collect()
            
            # Get final memory state
            final_resources = robust_loader.get_system_resources()
            
            memory_change = final_resources.memory_percent - initial_resources.memory_percent
            
            self.test_results.append({
                'test_name': test_name,
                'status': 'PASS',
                'details': {
                    'initial_memory_percent': initial_resources.memory_percent,
                    'final_memory_percent': final_resources.memory_percent,
                    'memory_change': memory_change,
                    'gpu_available': initial_resources.gpu_available,
                    'cleanup_completed': True
                },
                'message': 'Memory management test completed'
            })
            
            logger.info(f"✅ {test_name}: Memory cleanup completed (change: {memory_change:.2f}%)")
            
        except Exception as e:
            self.test_results.append({
                'test_name': test_name,
                'status': 'FAIL',
                'error': str(e),
                'message': f'Memory management test failed: {e}'
            })
            logger.error(f"❌ {test_name}: {e}")
    
    async def test_server_stability(self):
        """Test server stability under various conditions"""
        logger.info("Testing server stability...")
        
        test_name = "Server Stability"
        
        try:
            from services.image_generation_service import ImageGenerationService
            
            # Create service instance
            service = ImageGenerationService()
            
            # Test initialization
            await service.ensure_initialized()
            
            # Test multiple rapid requests (should not crash)
            test_requests = []
            for i in range(3):  # Small number for testing
                test_requests.append(
                    service._generate_fallback_image(
                        agent_id=f"test_agent_{i}",
                        prompt="test prompt",
                        context={'settings': {}},
                        start_time=time.time()
                    )
                )
            
            # Execute requests
            results = await asyncio.gather(*test_requests, return_exceptions=True)
            
            # Check results
            successful_requests = sum(1 for r in results if isinstance(r, dict) and r.get('success', False))
            failed_requests = len(results) - successful_requests
            
            stability_ok = failed_requests == 0
            
            self.test_results.append({
                'test_name': test_name,
                'status': 'PASS' if stability_ok else 'WARN',
                'details': {
                    'total_requests': len(results),
                    'successful_requests': successful_requests,
                    'failed_requests': failed_requests,
                    'service_initialized': True
                },
                'message': f'Server stability test: {successful_requests}/{len(results)} requests successful'
            })
            
            if stability_ok:
                logger.info(f"✅ {test_name}: All {len(results)} requests handled successfully")
            else:
                logger.warning(f"⚠️ {test_name}: {failed_requests} requests failed")
            
        except Exception as e:
            self.test_results.append({
                'test_name': test_name,
                'status': 'FAIL',
                'error': str(e),
                'message': f'Server stability test failed: {e}'
            })
            logger.error(f"❌ {test_name}: {e}")
    
    def _compile_test_results(self, total_time: float) -> Dict[str, Any]:
        """Compile all test results into a summary"""
        total_tests = len(self.test_results)
        passed_tests = sum(1 for r in self.test_results if r['status'] == 'PASS')
        failed_tests = sum(1 for r in self.test_results if r['status'] == 'FAIL')
        warned_tests = sum(1 for r in self.test_results if r['status'] == 'WARN')
        skipped_tests = sum(1 for r in self.test_results if r['status'] == 'SKIP')
        
        return {
            'summary': {
                'total_tests': total_tests,
                'passed': passed_tests,
                'failed': failed_tests,
                'warnings': warned_tests,
                'skipped': skipped_tests,
                'success_rate': (passed_tests / total_tests * 100) if total_tests > 0 else 0,
                'total_time': total_time
            },
            'test_results': self.test_results,
            'models_found': len(self.models_tested),
            'system_ready': failed_tests == 0
        }
    
    def _print_test_summary(self, results: Dict[str, Any]):
        """Print a formatted test summary"""
        summary = results['summary']
        
        print("\n" + "="*80)
        print("🧪 ROBUST IMAGE GENERATION TEST RESULTS")
        print("="*80)
        print(f"📊 Total Tests: {summary['total_tests']}")
        print(f"✅ Passed: {summary['passed']}")
        print(f"❌ Failed: {summary['failed']}")
        print(f"⚠️  Warnings: {summary['warnings']}")
        print(f"⏭️  Skipped: {summary['skipped']}")
        print(f"📈 Success Rate: {summary['success_rate']:.1f}%")
        print(f"⏱️  Total Time: {summary['total_time']:.2f}s")
        print(f"🤖 Models Found: {results['models_found']}")
        print(f"🚀 System Ready: {'YES' if results['system_ready'] else 'NO'}")
        print("="*80)
        
        # Print individual test results
        for test in self.test_results:
            status_icon = {
                'PASS': '✅',
                'FAIL': '❌',
                'WARN': '⚠️',
                'SKIP': '⏭️'
            }.get(test['status'], '❓')
            
            print(f"{status_icon} {test['test_name']}: {test['message']}")
            
            if test['status'] == 'FAIL' and 'error' in test:
                print(f"   Error: {test['error']}")
        
        print("="*80)

async def main():
    """Main test function"""
    tester = RobustImageGenerationTester()
    results = await tester.run_all_tests()
    
    # Return exit code based on results
    return 0 if results['system_ready'] else 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)