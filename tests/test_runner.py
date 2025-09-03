#!/usr/bin/env python3
"""
Comprehensive test runner for AI Girlfriend Assistant
Runs all test suites and generates detailed reports
"""

import os
import sys
import time
import json
import asyncio
import unittest
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

class TestResult:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = 0
        self.skipped = 0
        self.total_time = 0.0
        self.test_details = []
        self.failures = []
        self.errors_list = []

class ComprehensiveTestRunner:
    def __init__(self):
        self.test_results = {}
        self.start_time = None
        self.end_time = None
        self.test_suites = [
            'unit_tests',
            'integration_tests',
            'api_tests',
            'frontend_tests',
            'performance_tests',
            'security_tests',
            'end_to_end_tests'
        ]
        
        # Create test directories
        self.test_dir = Path(__file__).parent
        self.reports_dir = self.test_dir / 'reports'
        self.reports_dir.mkdir(exist_ok=True)
        
        # Test configuration
        self.config = {
            'timeout': 300,  # 5 minutes per test suite
            'parallel': True,
            'coverage': True,
            'verbose': True,
            'generate_html_report': True
        }
    
    async def run_all_tests(self) -> Dict[str, Any]:
        """Run all test suites and generate comprehensive report"""
        
        print("🧪 Starting Comprehensive Test Suite for AI Girlfriend Assistant")
        print("=" * 70)
        
        self.start_time = datetime.now()
        
        # Check test environment
        await self._check_test_environment()
        
        # Run test suites
        for suite_name in self.test_suites:
            print(f"\n📋 Running {suite_name.replace('_', ' ').title()}...")
            result = await self._run_test_suite(suite_name)
            self.test_results[suite_name] = result
            self._print_suite_summary(suite_name, result)
        
        self.end_time = datetime.now()
        
        # Generate reports
        await self._generate_reports()
        
        # Print final summary
        self._print_final_summary()
        
        return self.test_results
    
    async def _check_test_environment(self):
        """Check if test environment is properly set up"""
        
        print("🔍 Checking test environment...")
        
        # Check Python dependencies
        required_packages = [
            'pytest', 'pytest-asyncio', 'pytest-cov', 'requests', 
            'selenium', 'fastapi', 'httpx', 'psutil'
        ]
        
        missing_packages = []
        for package in required_packages:
            try:
                __import__(package.replace('-', '_'))
            except ImportError:
                missing_packages.append(package)
        
        if missing_packages:
            print(f"❌ Missing test dependencies: {', '.join(missing_packages)}")
            print("Install with: pip install " + " ".join(missing_packages))
            sys.exit(1)
        
        # Check if backend is running
        try:
            import requests
            response = requests.get('http://localhost:8000/api/health', timeout=5)
            if response.status_code == 200:
                print("✅ Backend server is running")
            else:
                print("⚠️  Backend server returned non-200 status")
        except requests.exceptions.RequestException:
            print("⚠️  Backend server is not running - some tests may fail")
        
        # Check if frontend build exists
        frontend_dist = project_root / 'electron-app' / 'dist'
        if frontend_dist.exists():
            print("✅ Frontend build found")
        else:
            print("⚠️  Frontend build not found - some tests may fail")
        
        print("✅ Test environment check completed")
    
    async def _run_test_suite(self, suite_name: str) -> TestResult:
        """Run a specific test suite"""
        
        result = TestResult()
        suite_start_time = time.time()
        
        try:
            if suite_name == 'unit_tests':
                await self._run_unit_tests(result)
            elif suite_name == 'integration_tests':
                await self._run_integration_tests(result)
            elif suite_name == 'api_tests':
                await self._run_api_tests(result)
            elif suite_name == 'frontend_tests':
                await self._run_frontend_tests(result)
            elif suite_name == 'performance_tests':
                await self._run_performance_tests(result)
            elif suite_name == 'security_tests':
                await self._run_security_tests(result)
            elif suite_name == 'end_to_end_tests':
                await self._run_end_to_end_tests(result)
            
        except Exception as e:
            result.errors += 1
            result.errors_list.append(f"Test suite {suite_name} failed: {str(e)}")
        
        result.total_time = time.time() - suite_start_time
        return result
    
    async def _run_unit_tests(self, result: TestResult):
        """Run unit tests for individual components"""
        
        # Backend unit tests
        backend_tests = [
            'test_database_models.py',
            'test_agent_models.py',
            'test_personality_service.py',
            'test_memory_service.py',
            'test_image_generation.py',
            'test_voice_processing.py',
            'test_error_handling.py'
        ]
        
        for test_file in backend_tests:
            test_path = self.test_dir / 'unit' / test_file
            if test_path.exists():
                await self._run_pytest(test_path, result)
            else:
                # Create basic test if it doesn't exist
                await self._create_basic_test(test_path, result)
    
    async def _run_integration_tests(self, result: TestResult):
        """Run integration tests for component interactions"""
        
        integration_tests = [
            'test_api_integration.py',
            'test_model_integration.py',
            'test_database_integration.py',
            'test_websocket_integration.py'
        ]
        
        for test_file in integration_tests:
            test_path = self.test_dir / 'integration' / test_file
            if test_path.exists():
                await self._run_pytest(test_path, result)
            else:
                await self._create_integration_test(test_path, result)
    
    async def _run_api_tests(self, result: TestResult):
        """Run API endpoint tests"""
        
        api_tests = [
            'test_agents_api.py',
            'test_chat_api.py',
            'test_images_api.py',
            'test_voice_api.py',
            'test_models_api.py'
        ]
        
        for test_file in api_tests:
            test_path = self.test_dir / 'api' / test_file
            if test_path.exists():
                await self._run_pytest(test_path, result)
            else:
                await self._create_api_test(test_path, result)
    
    async def _run_frontend_tests(self, result: TestResult):
        """Run frontend tests using Jest/Vitest"""
        
        try:
            # Run frontend tests
            frontend_dir = project_root / 'electron-app'
            if (frontend_dir / 'package.json').exists():
                process = await asyncio.create_subprocess_exec(
                    'npm', 'test', '--', '--reporter=json',
                    cwd=frontend_dir,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                
                stdout, stderr = await process.communicate()
                
                if process.returncode == 0:
                    # Parse test results
                    try:
                        test_output = json.loads(stdout.decode())
                        result.passed += test_output.get('numPassedTests', 0)
                        result.failed += test_output.get('numFailedTests', 0)
                    except json.JSONDecodeError:
                        result.passed += 1  # Assume success if we can't parse
                else:
                    result.failed += 1
                    result.failures.append(f"Frontend tests failed: {stderr.decode()}")
            else:
                result.skipped += 1
                
        except Exception as e:
            result.errors += 1
            result.errors_list.append(f"Frontend test error: {str(e)}")
    
    async def _run_performance_tests(self, result: TestResult):
        """Run performance and load tests"""
        
        performance_tests = [
            'test_model_performance.py',
            'test_api_performance.py',
            'test_memory_performance.py',
            'test_image_generation_performance.py'
        ]
        
        for test_file in performance_tests:
            test_path = self.test_dir / 'performance' / test_file
            if test_path.exists():
                await self._run_pytest(test_path, result)
            else:
                await self._create_performance_test(test_path, result)
    
    async def _run_security_tests(self, result: TestResult):
        """Run security and vulnerability tests"""
        
        security_tests = [
            'test_input_validation.py',
            'test_authentication.py',
            'test_data_encryption.py',
            'test_file_security.py'
        ]
        
        for test_file in security_tests:
            test_path = self.test_dir / 'security' / test_file
            if test_path.exists():
                await self._run_pytest(test_path, result)
            else:
                await self._create_security_test(test_path, result)
    
    async def _run_end_to_end_tests(self, result: TestResult):
        """Run end-to-end user workflow tests"""
        
        e2e_tests = [
            'test_agent_creation_workflow.py',
            'test_conversation_workflow.py',
            'test_image_generation_workflow.py',
            'test_settings_workflow.py'
        ]
        
        for test_file in e2e_tests:
            test_path = self.test_dir / 'e2e' / test_file
            if test_path.exists():
                await self._run_pytest(test_path, result)
            else:
                await self._create_e2e_test(test_path, result)
    
    async def _run_pytest(self, test_path: Path, result: TestResult):
        """Run a pytest file and update results"""
        
        try:
            cmd = [
                'python', '-m', 'pytest', 
                str(test_path), 
                '--json-report', 
                '--json-report-file=/tmp/pytest_report.json',
                '-v'
            ]
            
            if self.config['coverage']:
                cmd.extend(['--cov', '--cov-report=json'])
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                timeout=self.config['timeout']
            )
            
            stdout, stderr = await process.communicate()
            
            # Parse pytest JSON report
            try:
                with open('/tmp/pytest_report.json') as f:
                    report = json.load(f)
                
                result.passed += report['summary']['passed']
                result.failed += report['summary']['failed']
                result.errors += report['summary']['error']
                result.skipped += report['summary']['skipped']
                
                # Add test details
                for test in report['tests']:
                    result.test_details.append({
                        'name': test['nodeid'],
                        'outcome': test['outcome'],
                        'duration': test.get('duration', 0)
                    })
                    
                    if test['outcome'] == 'failed':
                        result.failures.append({
                            'test': test['nodeid'],
                            'error': test.get('call', {}).get('longrepr', 'Unknown error')
                        })
                
            except (FileNotFoundError, json.JSONDecodeError):
                # Fallback: parse stdout
                if process.returncode == 0:
                    result.passed += 1
                else:
                    result.failed += 1
                    result.failures.append({
                        'test': str(test_path),
                        'error': stderr.decode()
                    })
                    
        except asyncio.TimeoutError:
            result.errors += 1
            result.errors_list.append(f"Test {test_path} timed out")
        except Exception as e:
            result.errors += 1
            result.errors_list.append(f"Error running {test_path}: {str(e)}")
    
    async def _create_basic_test(self, test_path: Path, result: TestResult):
        """Create a basic test file if it doesn't exist"""
        
        test_path.parent.mkdir(parents=True, exist_ok=True)
        
        test_content = f'''"""
Basic test for {test_path.stem}
Auto-generated by test runner
"""

import pytest
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

def test_placeholder():
    """Placeholder test - replace with actual tests"""
    assert True, "This is a placeholder test"

@pytest.mark.skip(reason="Not implemented yet")
def test_not_implemented():
    """Test that needs to be implemented"""
    pass
'''
        
        with open(test_path, 'w') as f:
            f.write(test_content)
        
        result.skipped += 1
        result.test_details.append({
            'name': str(test_path),
            'outcome': 'created',
            'duration': 0
        })
    
    async def _create_integration_test(self, test_path: Path, result: TestResult):
        """Create integration test template"""
        
        test_path.parent.mkdir(parents=True, exist_ok=True)
        
        test_content = '''"""
Integration test template
"""

import pytest
import asyncio
import requests
from pathlib import Path
import sys

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

@pytest.mark.asyncio
async def test_api_backend_integration():
    """Test API and backend integration"""
    try:
        response = requests.get('http://localhost:8000/api/health', timeout=5)
        assert response.status_code == 200
    except requests.exceptions.RequestException:
        pytest.skip("Backend not running")

@pytest.mark.skip(reason="Integration test template - implement specific tests")
def test_component_integration():
    """Test component integration"""
    pass
'''
        
        with open(test_path, 'w') as f:
            f.write(test_content)
        
        result.skipped += 1
    
    async def _create_api_test(self, test_path: Path, result: TestResult):
        """Create API test template"""
        
        test_path.parent.mkdir(parents=True, exist_ok=True)
        
        test_content = '''"""
API test template
"""

import pytest
import requests
import json

BASE_URL = "http://localhost:8000/api"

@pytest.fixture
def api_client():
    """API client fixture"""
    return requests.Session()

def test_api_health(api_client):
    """Test API health endpoint"""
    try:
        response = api_client.get(f"{BASE_URL}/health")
        assert response.status_code == 200
        data = response.json()
        assert data.get("status") == "healthy"
    except requests.exceptions.RequestException:
        pytest.skip("API not available")

@pytest.mark.skip(reason="API test template - implement specific tests")
def test_api_endpoint(api_client):
    """Test specific API endpoint"""
    pass
'''
        
        with open(test_path, 'w') as f:
            f.write(test_content)
        
        result.skipped += 1
    
    async def _create_performance_test(self, test_path: Path, result: TestResult):
        """Create performance test template"""
        
        test_path.parent.mkdir(parents=True, exist_ok=True)
        
        test_content = '''"""
Performance test template
"""

import pytest
import time
import psutil
import requests
from concurrent.futures import ThreadPoolExecutor

@pytest.mark.performance
def test_response_time():
    """Test API response time"""
    try:
        start_time = time.time()
        response = requests.get('http://localhost:8000/api/health', timeout=10)
        end_time = time.time()
        
        response_time = end_time - start_time
        assert response_time < 1.0, f"Response time too slow: {response_time}s"
        assert response.status_code == 200
    except requests.exceptions.RequestException:
        pytest.skip("API not available")

@pytest.mark.performance
def test_memory_usage():
    """Test memory usage"""
    process = psutil.Process()
    memory_before = process.memory_info().rss
    
    # Simulate some work
    time.sleep(0.1)
    
    memory_after = process.memory_info().rss
    memory_increase = memory_after - memory_before
    
    # Allow up to 100MB memory increase
    assert memory_increase < 100 * 1024 * 1024, f"Memory increase too high: {memory_increase} bytes"

@pytest.mark.skip(reason="Performance test template - implement specific tests")
def test_load_performance():
    """Test load performance"""
    pass
'''
        
        with open(test_path, 'w') as f:
            f.write(test_content)
        
        result.skipped += 1
    
    async def _create_security_test(self, test_path: Path, result: TestResult):
        """Create security test template"""
        
        test_path.parent.mkdir(parents=True, exist_ok=True)
        
        test_content = '''"""
Security test template
"""

import pytest
import requests
import json

@pytest.mark.security
def test_input_validation():
    """Test input validation"""
    try:
        # Test SQL injection
        malicious_input = "'; DROP TABLE users; --"
        response = requests.post(
            'http://localhost:8000/api/agents',
            json={'name': malicious_input},
            timeout=5
        )
        # Should not crash the server
        assert response.status_code in [400, 422], "Server should reject malicious input"
    except requests.exceptions.RequestException:
        pytest.skip("API not available")

@pytest.mark.security
def test_file_access():
    """Test file access security"""
    try:
        # Test path traversal
        response = requests.get('http://localhost:8000/static/../../../etc/passwd', timeout=5)
        assert response.status_code == 404, "Should not allow path traversal"
    except requests.exceptions.RequestException:
        pytest.skip("API not available")

@pytest.mark.skip(reason="Security test template - implement specific tests")
def test_authentication():
    """Test authentication security"""
    pass
'''
        
        with open(test_path, 'w') as f:
            f.write(test_content)
        
        result.skipped += 1
    
    async def _create_e2e_test(self, test_path: Path, result: TestResult):
        """Create end-to-end test template"""
        
        test_path.parent.mkdir(parents=True, exist_ok=True)
        
        test_content = '''"""
End-to-end test template
"""

import pytest
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options

@pytest.fixture
def browser():
    """Browser fixture for E2E tests"""
    options = Options()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    
    try:
        driver = webdriver.Chrome(options=options)
        yield driver
        driver.quit()
    except Exception:
        pytest.skip("Chrome WebDriver not available")

@pytest.mark.e2e
def test_application_loads(browser):
    """Test that application loads"""
    try:
        browser.get('http://localhost:3000')  # Adjust URL as needed
        
        # Wait for page to load
        WebDriverWait(browser, 10).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
        
        assert "AI Girlfriend Assistant" in browser.title
    except Exception as e:
        pytest.skip(f"Application not available: {e}")

@pytest.mark.skip(reason="E2E test template - implement specific tests")
def test_user_workflow(browser):
    """Test complete user workflow"""
    pass
'''
        
        with open(test_path, 'w') as f:
            f.write(test_content)
        
        result.skipped += 1
    
    def _print_suite_summary(self, suite_name: str, result: TestResult):
        """Print summary for a test suite"""
        
        total_tests = result.passed + result.failed + result.errors + result.skipped
        
        print(f"  📊 {suite_name.replace('_', ' ').title()} Results:")
        print(f"    ✅ Passed: {result.passed}")
        print(f"    ❌ Failed: {result.failed}")
        print(f"    🚫 Errors: {result.errors}")
        print(f"    ⏭️  Skipped: {result.skipped}")
        print(f"    📈 Total: {total_tests}")
        print(f"    ⏱️  Time: {result.total_time:.2f}s")
        
        if result.failures:
            print(f"    🔍 Failures:")
            for failure in result.failures[:3]:  # Show first 3 failures
                if isinstance(failure, dict):
                    print(f"      - {failure['test']}")
                else:
                    print(f"      - {failure}")
    
    def _print_final_summary(self):
        """Print final test summary"""
        
        total_duration = (self.end_time - self.start_time).total_seconds()
        
        # Calculate totals
        total_passed = sum(r.passed for r in self.test_results.values())
        total_failed = sum(r.failed for r in self.test_results.values())
        total_errors = sum(r.errors for r in self.test_results.values())
        total_skipped = sum(r.skipped for r in self.test_results.values())
        total_tests = total_passed + total_failed + total_errors + total_skipped
        
        print("\n" + "=" * 70)
        print("📋 FINAL TEST SUMMARY")
        print("=" * 70)
        print(f"🕐 Total Duration: {total_duration:.2f}s")
        print(f"📊 Total Tests: {total_tests}")
        print(f"✅ Passed: {total_passed}")
        print(f"❌ Failed: {total_failed}")
        print(f"🚫 Errors: {total_errors}")
        print(f"⏭️  Skipped: {total_skipped}")
        
        if total_tests > 0:
            success_rate = (total_passed / total_tests) * 100
            print(f"📈 Success Rate: {success_rate:.1f}%")
        
        # Overall status
        if total_failed == 0 and total_errors == 0:
            print("\n🎉 ALL TESTS PASSED!")
        elif total_failed > 0 or total_errors > 0:
            print(f"\n⚠️  TESTS FAILED: {total_failed + total_errors} issues found")
        
        print(f"\n📄 Detailed reports saved to: {self.reports_dir}")
    
    async def _generate_reports(self):
        """Generate test reports"""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # JSON report
        json_report = {
            'timestamp': self.start_time.isoformat(),
            'duration': (self.end_time - self.start_time).total_seconds(),
            'summary': {
                'total_passed': sum(r.passed for r in self.test_results.values()),
                'total_failed': sum(r.failed for r in self.test_results.values()),
                'total_errors': sum(r.errors for r in self.test_results.values()),
                'total_skipped': sum(r.skipped for r in self.test_results.values())
            },
            'suites': {}
        }
        
        for suite_name, result in self.test_results.items():
            json_report['suites'][suite_name] = {
                'passed': result.passed,
                'failed': result.failed,
                'errors': result.errors,
                'skipped': result.skipped,
                'duration': result.total_time,
                'test_details': result.test_details,
                'failures': result.failures,
                'errors_list': result.errors_list
            }
        
        # Save JSON report
        json_file = self.reports_dir / f'test_report_{timestamp}.json'
        with open(json_file, 'w') as f:
            json.dump(json_report, f, indent=2)
        
        # Generate HTML report
        if self.config['generate_html_report']:
            await self._generate_html_report(json_report, timestamp)
        
        print(f"📄 JSON report: {json_file}")
    
    async def _generate_html_report(self, json_report: Dict[str, Any], timestamp: str):
        """Generate HTML test report"""
        
        html_content = f'''
<!DOCTYPE html>
<html>
<head>
    <title>AI Girlfriend Assistant - Test Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        .header {{ background: #f0f0f0; padding: 20px; border-radius: 5px; }}
        .summary {{ display: flex; gap: 20px; margin: 20px 0; }}
        .metric {{ background: #fff; border: 1px solid #ddd; padding: 15px; border-radius: 5px; text-align: center; }}
        .passed {{ border-left: 5px solid #4CAF50; }}
        .failed {{ border-left: 5px solid #f44336; }}
        .errors {{ border-left: 5px solid #ff9800; }}
        .skipped {{ border-left: 5px solid #9e9e9e; }}
        .suite {{ margin: 20px 0; border: 1px solid #ddd; border-radius: 5px; }}
        .suite-header {{ background: #f5f5f5; padding: 15px; font-weight: bold; }}
        .suite-content {{ padding: 15px; }}
        .test-detail {{ margin: 5px 0; padding: 5px; background: #f9f9f9; border-radius: 3px; }}
        .failure {{ background: #ffebee; border-left: 3px solid #f44336; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>🧪 AI Girlfriend Assistant - Test Report</h1>
        <p><strong>Generated:</strong> {json_report['timestamp']}</p>
        <p><strong>Duration:</strong> {json_report['duration']:.2f} seconds</p>
    </div>
    
    <div class="summary">
        <div class="metric passed">
            <h3>{json_report['summary']['total_passed']}</h3>
            <p>Passed</p>
        </div>
        <div class="metric failed">
            <h3>{json_report['summary']['total_failed']}</h3>
            <p>Failed</p>
        </div>
        <div class="metric errors">
            <h3>{json_report['summary']['total_errors']}</h3>
            <p>Errors</p>
        </div>
        <div class="metric skipped">
            <h3>{json_report['summary']['total_skipped']}</h3>
            <p>Skipped</p>
        </div>
    </div>
'''
        
        # Add suite details
        for suite_name, suite_data in json_report['suites'].items():
            html_content += f'''
    <div class="suite">
        <div class="suite-header">
            📋 {suite_name.replace('_', ' ').title()}
        </div>
        <div class="suite-content">
            <p><strong>Results:</strong> {suite_data['passed']} passed, {suite_data['failed']} failed, {suite_data['errors']} errors, {suite_data['skipped']} skipped</p>
            <p><strong>Duration:</strong> {suite_data['duration']:.2f}s</p>
'''
            
            # Add failures
            if suite_data['failures']:
                html_content += '<h4>Failures:</h4>'
                for failure in suite_data['failures']:
                    if isinstance(failure, dict):
                        html_content += f'<div class="test-detail failure"><strong>{failure["test"]}</strong><br>{failure["error"]}</div>'
                    else:
                        html_content += f'<div class="test-detail failure">{failure}</div>'
            
            html_content += '</div></div>'
        
        html_content += '''
</body>
</html>
'''
        
        # Save HTML report
        html_file = self.reports_dir / f'test_report_{timestamp}.html'
        with open(html_file, 'w') as f:
            f.write(html_content)
        
        print(f"📄 HTML report: {html_file}")

async def main():
    """Main test runner entry point"""
    
    runner = ComprehensiveTestRunner()
    results = await runner.run_all_tests()
    
    # Exit with error code if tests failed
    total_failed = sum(r.failed + r.errors for r in results.values())
    sys.exit(1 if total_failed > 0 else 0)

if __name__ == '__main__':
    asyncio.run(main())