#!/usr/bin/env python3
"""
Comprehensive System Test for AI Girlfriend Assistant

This script tests:
1. Backend server health
2. Model detection and loading
3. Image generation functionality
4. Frontend accessibility
5. Agent creation workflow
"""

import requests
import json
import time
import os
import sys
from pathlib import Path
import subprocess
import threading
from typing import Dict, List, Any, Optional

class SystemTester:
    def __init__(self):
        self.backend_url = "http://127.0.0.1:8000"
        self.frontend_url = "http://localhost:3000"
        self.test_results = []
        self.backend_process = None
        self.frontend_process = None
        
    def log_result(self, test_name: str, success: bool, message: str, details: Optional[Dict] = None):
        """Log test result"""
        result = {
            "test": test_name,
            "success": success,
            "message": message,
            "details": details or {},
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        self.test_results.append(result)
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {test_name}: {message}")
        if details:
            for key, value in details.items():
                print(f"    {key}: {value}")
    
    def start_backend_server(self) -> bool:
        """Start the Python backend server"""
        print("\n🚀 Starting backend server...")
        try:
            # Check if server is already running
            response = requests.get(f"{self.backend_url}/api/health", timeout=2)
            if response.status_code == 200:
                self.log_result("Backend Server", True, "Already running")
                return True
        except requests.exceptions.RequestException:
            pass
        
        try:
            # Start the backend server
            backend_dir = Path("python-backend")
            if not backend_dir.exists():
                self.log_result("Backend Server", False, "python-backend directory not found")
                return False
            
            # Try starting with simple_server.py first
            simple_server_path = backend_dir / "simple_server.py"
            if simple_server_path.exists():
                print("Starting simple server...")
                self.backend_process = subprocess.Popen(
                    [sys.executable, str(simple_server_path)],
                    cwd=str(backend_dir),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE
                )
            else:
                # Fallback to main server
                print("Starting main server...")
                self.backend_process = subprocess.Popen(
                    [sys.executable, "-m", "uvicorn", "api.main:app", "--host", "127.0.0.1", "--port", "8000"],
                    cwd=str(backend_dir),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE
                )
            
            # Wait for server to start
            for i in range(30):  # Wait up to 30 seconds
                try:
                    time.sleep(1)
                    response = requests.get(f"{self.backend_url}/api/health", timeout=2)
                    if response.status_code == 200:
                        self.log_result("Backend Server", True, "Started successfully", {
                            "url": self.backend_url,
                            "startup_time": f"{i+1} seconds"
                        })
                        return True
                except requests.exceptions.RequestException:
                    continue
            
            # Server failed to start
            if self.backend_process:
                stdout, stderr = self.backend_process.communicate(timeout=5)
                error_details = {
                    "stdout": stdout.decode() if stdout else "No output",
                    "stderr": stderr.decode() if stderr else "No errors"
                }
            else:
                error_details = {"error": "Failed to start process"}
            
            self.log_result("Backend Server", False, "Failed to start within 30 seconds", error_details)
            return False
            
        except Exception as e:
            self.log_result("Backend Server", False, f"Exception during startup: {str(e)}")
            return False
    
    def test_backend_health(self) -> bool:
        """Test backend health endpoint"""
        try:
            response = requests.get(f"{self.backend_url}/api/health", timeout=10)
            if response.status_code == 200:
                data = response.json()
                self.log_result("Backend Health", True, "Health check passed", {
                    "status": data.get("status", "unknown"),
                    "version": data.get("version", "unknown"),
                    "response_time": f"{response.elapsed.total_seconds():.2f}s"
                })
                return True
            else:
                self.log_result("Backend Health", False, f"HTTP {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log_result("Backend Health", False, f"Request failed: {str(e)}")
            return False
    
    def test_model_detection(self) -> bool:
        """Test model detection functionality"""
        try:
            response = requests.get(f"{self.backend_url}/api/models/detect", timeout=30)
            if response.status_code == 200:
                models = response.json()
                model_count = len(models.get("models", []))
                
                # Check if models directory exists and has files
                models_dir = Path("models/imgModel")
                local_models = []
                if models_dir.exists():
                    local_models = list(models_dir.glob("*.safetensors")) + list(models_dir.glob("*.gguf"))
                
                self.log_result("Model Detection", True, f"Detected {model_count} models", {
                    "detected_models": model_count,
                    "local_model_files": len(local_models),
                    "models_directory_exists": models_dir.exists(),
                    "model_files": [m.name for m in local_models[:5]]  # Show first 5
                })
                return True
            else:
                self.log_result("Model Detection", False, f"HTTP {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log_result("Model Detection", False, f"Request failed: {str(e)}")
            return False
    
    def test_image_generation(self) -> bool:
        """Test image generation functionality"""
        try:
            # Test basic image generation
            test_payload = {
                "agent_id": "test_agent_001",
                "prompt": "beautiful woman, portrait, photorealistic",
                "width": 512,
                "height": 512,
                "steps": 20,
                "guidance_scale": 7.5,
                "nsfw": False
            }
            
            print("Testing image generation (this may take a while)...")
            response = requests.post(
                f"{self.backend_url}/api/images/generate",
                json=test_payload,
                timeout=120  # 2 minutes timeout
            )
            
            if response.status_code == 200:
                result = response.json()
                self.log_result("Image Generation", True, "Image generated successfully", {
                    "image_id": result.get("image_id", "unknown"),
                    "generation_time": result.get("generation_time", "unknown"),
                    "model_used": result.get("model_used", "unknown"),
                    "image_format": result.get("format", "unknown")
                })
                return True
            else:
                self.log_result("Image Generation", False, f"HTTP {response.status_code}: {response.text}")
                return False
                
        except requests.exceptions.Timeout:
            self.log_result("Image Generation", False, "Request timed out after 2 minutes")
            return False
        except Exception as e:
            self.log_result("Image Generation", False, f"Request failed: {str(e)}")
            return False
    
    def test_agent_creation(self) -> bool:
        """Test agent creation functionality"""
        try:
            test_agent = {
                "name": "Test Agent",
                "description": "A test AI girlfriend for system verification",
                "personality": {
                    "traits": ["friendly", "intelligent", "caring"],
                    "intelligence_level": 8,
                    "creativity_level": 7,
                    "humor_style": "witty"
                },
                "appearance": {
                    "age": 25,
                    "height": "5'6\"",
                    "hair_color": "brown",
                    "eye_color": "blue",
                    "body_type": "athletic"
                },
                "voice": {
                    "accent": "american",
                    "tone": "warm",
                    "speed": "normal"
                }
            }
            
            response = requests.post(
                f"{self.backend_url}/api/agents/create",
                json=test_agent,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                agent_id = result.get("agent_id")
                self.log_result("Agent Creation", True, "Agent created successfully", {
                    "agent_id": agent_id,
                    "name": result.get("name", "unknown")
                })
                return True
            else:
                self.log_result("Agent Creation", False, f"HTTP {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            self.log_result("Agent Creation", False, f"Request failed: {str(e)}")
            return False
    
    def test_frontend_accessibility(self) -> bool:
        """Test if frontend is accessible"""
        try:
            # Check if frontend server is running
            response = requests.get(self.frontend_url, timeout=10)
            if response.status_code == 200:
                self.log_result("Frontend Accessibility", True, "Frontend is accessible", {
                    "url": self.frontend_url,
                    "response_time": f"{response.elapsed.total_seconds():.2f}s"
                })
                return True
            else:
                self.log_result("Frontend Accessibility", False, f"HTTP {response.status_code}")
                return False
        except requests.exceptions.ConnectionError:
            self.log_result("Frontend Accessibility", False, "Frontend server not running")
            return False
        except Exception as e:
            self.log_result("Frontend Accessibility", False, f"Request failed: {str(e)}")
            return False
    
    def cleanup(self):
        """Clean up processes"""
        if self.backend_process:
            try:
                self.backend_process.terminate()
                self.backend_process.wait(timeout=5)
            except:
                try:
                    self.backend_process.kill()
                except:
                    pass
    
    def run_comprehensive_test(self):
        """Run all tests"""
        print("🧪 AI Girlfriend Assistant - Comprehensive System Test")
        print("=" * 60)
        
        try:
            # 1. Start backend server
            backend_started = self.start_backend_server()
            
            if backend_started:
                # 2. Test backend health
                self.test_backend_health()
                
                # 3. Test model detection
                self.test_model_detection()
                
                # 4. Test image generation
                self.test_image_generation()
                
                # 5. Test agent creation
                self.test_agent_creation()
            
            # 6. Test frontend accessibility
            self.test_frontend_accessibility()
            
        finally:
            self.cleanup()
        
        # Print summary
        self.print_summary()
    
    def print_summary(self):
        """Print test summary"""
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results if result["success"])
        failed_tests = total_tests - passed_tests
        
        print(f"Total Tests: {total_tests}")
        print(f"Passed: {passed_tests}")
        print(f"Failed: {failed_tests}")
        print(f"Success Rate: {(passed_tests/total_tests*100):.1f}%" if total_tests > 0 else "No tests run")
        
        print("\n📋 DETAILED RESULTS:")
        for i, result in enumerate(self.test_results, 1):
            status = "✅ PASS" if result["success"] else "❌ FAIL"
            print(f"   {i}. {result['test']}: {status}")
            if not result["success"] or result["details"]:
                print(f"      {result['message']}")
        
        if failed_tests > 0:
            print("\n🔧 ISSUES FOUND:")
            for result in self.test_results:
                if not result["success"]:
                    print(f"   - {result['test']}: {result['message']}")
        
        print("\n" + "=" * 60)
        if failed_tests == 0:
            print("🎉 ALL TESTS PASSED! The system is working correctly.")
        else:
            print(f"⚠️  {failed_tests} test(s) failed. Please check the issues above.")
        print("=" * 60)

if __name__ == "__main__":
    tester = SystemTester()
    tester.run_comprehensive_test()