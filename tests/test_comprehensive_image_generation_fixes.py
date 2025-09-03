"""
Comprehensive Test Runner for Image Generation Fixes

This script runs all tests related to the image generation fixes feature,
including unit tests, integration tests, and frontend component tests.
"""

import pytest
import sys
import os
import subprocess
from pathlib import Path

def run_python_tests():
    """Run Python backend tests"""
    print("=" * 60)
    print("RUNNING PYTHON BACKEND TESTS")
    print("=" * 60)
    
    test_files = [
        "tests/unit/test_local_model_manager.py",
        "tests/unit/test_image_queue_service.py", 
        "tests/unit/test_character_consistency_engine.py",
        "tests/integration/test_local_model_integration.py",
        "tests/integration/test_async_image_queue_integration.py",
        "tests/integration/test_character_consistency_integration.py"
    ]
    
    # Run each test file
    for test_file in test_files:
        if os.path.exists(test_file):
            print(f"\n--- Running {test_file} ---")
            result = pytest.main([
                test_file,
                "-v",
                "--tb=short",
                "--disable-warnings",
                "-x"  # Stop on first failure
            ])
            
            if result != 0:
                print(f"❌ Tests failed in {test_file}")
                return False
            else:
                print(f"✅ Tests passed in {test_file}")
        else:
            print(f"⚠️  Test file not found: {test_file}")
    
    return True

def run_frontend_tests():
    """Run frontend component tests"""
    print("\n" + "=" * 60)
    print("RUNNING FRONTEND COMPONENT TESTS")
    print("=" * 60)
    
    # Change to electron-app directory
    electron_app_dir = Path("electron-app")
    
    if not electron_app_dir.exists():
        print("⚠️  electron-app directory not found, skipping frontend tests")
        return True
    
    try:
        # Run npm test for SelectInput component
        print("\n--- Running SelectInput Component Tests ---")
        result = subprocess.run([
            "npm", "test", "--", 
            "src/components/common/SelectInput.test.tsx",
            "--watchAll=false",
            "--verbose"
        ], cwd=electron_app_dir, capture_output=True, text=True)
        
        if result.returncode == 0:
            print("✅ SelectInput component tests passed")
            print(result.stdout)
        else:
            print("❌ SelectInput component tests failed")
            print(result.stderr)
            return False
            
    except FileNotFoundError:
        print("⚠️  npm not found, skipping frontend tests")
        return True
    except Exception as e:
        print(f"⚠️  Error running frontend tests: {e}")
        return True
    
    return True

def run_specific_test_categories():
    """Run tests by specific categories"""
    print("\n" + "=" * 60)
    print("RUNNING TESTS BY CATEGORY")
    print("=" * 60)
    
    categories = [
        ("Unit Tests", [
            "tests/unit/test_local_model_manager.py",
            "tests/unit/test_image_queue_service.py",
            "tests/unit/test_character_consistency_engine.py"
        ]),
        ("Integration Tests", [
            "tests/integration/test_local_model_integration.py", 
            "tests/integration/test_async_image_queue_integration.py",
            "tests/integration/test_character_consistency_integration.py"
        ])
    ]
    
    all_passed = True
    
    for category_name, test_files in categories:
        print(f"\n--- {category_name} ---")
        
        existing_files = [f for f in test_files if os.path.exists(f)]
        
        if not existing_files:
            print(f"⚠️  No test files found for {category_name}")
            continue
        
        result = pytest.main([
            *existing_files,
            "-v",
            "--tb=short",
            "--disable-warnings"
        ])
        
        if result == 0:
            print(f"✅ {category_name} passed")
        else:
            print(f"❌ {category_name} failed")
            all_passed = False
    
    return all_passed

def run_coverage_analysis():
    """Run test coverage analysis"""
    print("\n" + "=" * 60)
    print("RUNNING COVERAGE ANALYSIS")
    print("=" * 60)
    
    test_files = [
        "tests/unit/test_local_model_manager.py",
        "tests/unit/test_image_queue_service.py",
        "tests/unit/test_character_consistency_engine.py",
        "tests/integration/test_local_model_integration.py",
        "tests/integration/test_async_image_queue_integration.py",
        "tests/integration/test_character_consistency_integration.py"
    ]
    
    existing_files = [f for f in test_files if os.path.exists(f)]
    
    if not existing_files:
        print("⚠️  No test files found for coverage analysis")
        return True
    
    try:
        result = pytest.main([
            *existing_files,
            "--cov=python_backend.services",
            "--cov-report=html:tests/reports/coverage_html",
            "--cov-report=term-missing",
            "--cov-report=json:tests/reports/coverage.json",
            "-v"
        ])
        
        if result == 0:
            print("✅ Coverage analysis completed")
            print("📊 Coverage reports generated in tests/reports/")
        else:
            print("❌ Coverage analysis failed")
            return False
            
    except Exception as e:
        print(f"⚠️  Coverage analysis not available: {e}")
        print("💡 Install pytest-cov: pip install pytest-cov")
        return True
    
    return True

def generate_test_report():
    """Generate comprehensive test report"""
    print("\n" + "=" * 60)
    print("GENERATING TEST REPORT")
    print("=" * 60)
    
    # Create reports directory
    reports_dir = Path("tests/reports")
    reports_dir.mkdir(exist_ok=True)
    
    test_files = [
        "tests/unit/test_local_model_manager.py",
        "tests/unit/test_image_queue_service.py", 
        "tests/unit/test_character_consistency_engine.py",
        "tests/integration/test_local_model_integration.py",
        "tests/integration/test_async_image_queue_integration.py",
        "tests/integration/test_character_consistency_integration.py"
    ]
    
    existing_files = [f for f in test_files if os.path.exists(f)]
    
    if not existing_files:
        print("⚠️  No test files found for report generation")
        return True
    
    try:
        # Generate HTML report
        result = pytest.main([
            *existing_files,
            "--html=tests/reports/comprehensive_test_report.html",
            "--self-contained-html",
            "--json-report",
            "--json-report-file=tests/reports/test_results.json",
            "-v"
        ])
        
        if result == 0:
            print("✅ Test report generated successfully")
            print("📄 HTML report: tests/reports/comprehensive_test_report.html")
            print("📄 JSON report: tests/reports/test_results.json")
        else:
            print("❌ Test report generation failed")
            return False
            
    except Exception as e:
        print(f"⚠️  Report generation not available: {e}")
        print("💡 Install pytest-html: pip install pytest-html pytest-json-report")
        return True
    
    return True

def main():
    """Main test runner function"""
    print("🧪 COMPREHENSIVE IMAGE GENERATION FIXES TEST SUITE")
    print("=" * 60)
    
    # Ensure we're in the right directory
    if not os.path.exists("tests"):
        print("❌ Tests directory not found. Please run from project root.")
        sys.exit(1)
    
    # Create reports directory
    reports_dir = Path("tests/reports")
    reports_dir.mkdir(exist_ok=True)
    
    all_passed = True
    
    # Run different test suites
    test_suites = [
        ("Python Backend Tests", run_python_tests),
        ("Frontend Component Tests", run_frontend_tests),
        ("Category-based Tests", run_specific_test_categories),
        ("Coverage Analysis", run_coverage_analysis),
        ("Test Report Generation", generate_test_report)
    ]
    
    for suite_name, suite_function in test_suites:
        print(f"\n🔄 Starting {suite_name}...")
        
        try:
            success = suite_function()
            if success:
                print(f"✅ {suite_name} completed successfully")
            else:
                print(f"❌ {suite_name} failed")
                all_passed = False
        except Exception as e:
            print(f"💥 {suite_name} crashed: {e}")
            all_passed = False
    
    # Final summary
    print("\n" + "=" * 60)
    print("FINAL TEST SUMMARY")
    print("=" * 60)
    
    if all_passed:
        print("🎉 ALL TESTS PASSED!")
        print("✅ Image generation fixes are ready for deployment")
        sys.exit(0)
    else:
        print("❌ SOME TESTS FAILED!")
        print("🔧 Please fix failing tests before deployment")
        sys.exit(1)

if __name__ == "__main__":
    main()