#!/usr/bin/env python3
"""
Simple test for Image Storage and Metadata Management System

This test verifies the core functionality of the ImageStorageManager
without dependencies on the full image generation service.
"""

import asyncio
import json
import tempfile
import shutil
from pathlib import Path
from datetime import datetime, timedelta
from PIL import Image
import sys
import os

# Add the backend directory to the path
sys.path.append('python-backend')

from services.image_storage_manager import ImageStorageManager

class SimpleImageStorageTest:
    def __init__(self):
        self.test_results = []
        self.temp_dir = None
        self.storage_manager = None
        self.test_agent_id = "test_agent_001"
        
    def log_test(self, test_name: str, success: bool, message: str = ""):
        """Log test result"""
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"{status}: {test_name}")
        if message:
            print(f"   {message}")
        
        self.test_results.append({
            'test': test_name,
            'success': success,
            'message': message
        })
    
    def create_test_image(self, width: int = 512, height: int = 512) -> Image.Image:
        """Create a test image"""
        image = Image.new('RGB', (width, height), color='red')
        return image
    
    async def setup_test_environment(self):
        """Setup test environment"""
        try:
            # Create temporary directory for testing
            self.temp_dir = tempfile.mkdtemp(prefix="image_storage_test_")
            
            # Initialize storage manager with test directory
            self.storage_manager = ImageStorageManager(base_storage_path=self.temp_dir)
            
            # Create test agent in database
            from models.database import get_db_manager
            db = get_db_manager()
            conn = db.get_connection()
            
            # Insert test agent
            conn.execute("""
                INSERT OR IGNORE INTO agents (id, name, personality, appearance, voice, relationship, created_at, last_active)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                self.test_agent_id,
                "Test Agent",
                db.encrypt_data('{"primary_archetype": "friendly"}'),
                db.encrypt_data('{"physical": {"height": 170}}'),
                '{"voice_id": "test"}',
                db.encrypt_data('{"level": 0}'),
                datetime.now().isoformat(),
                datetime.now().isoformat()
            ))
            
            conn.commit()
            conn.close()
            
            self.log_test("Setup Test Environment", True, f"Using temp dir: {self.temp_dir}")
            return True
            
        except Exception as e:
            self.log_test("Setup Test Environment", False, str(e))
            return False
    
    async def test_basic_image_storage(self):
        """Test basic image storage functionality"""
        try:
            # Create test image
            test_image = self.create_test_image()
            image_id = "test_image_001"
            
            # Prepare metadata
            metadata = {
                'prompt': 'A beautiful red landscape',
                'enhanced_prompt': 'A beautiful red landscape, high quality, detailed',
                'negative_prompt': 'blurry, low quality',
                'settings': {
                    'width': 512,
                    'height': 512,
                    'steps': 50,
                    'guidance_scale': 7.5,
                    'nsfw': False
                },
                'pipeline_used': 'test_pipeline',
                'lora_adapters': [],
                'generation_time': 5.2,
                'created_at': datetime.now().isoformat(),
                'character_seed': 12345
            }
            
            # Save image with metadata
            result = await self.storage_manager.save_image_with_metadata(
                self.test_agent_id, image_id, test_image, metadata
            )
            
            if result['success']:
                # Verify file exists
                file_path = Path(result['file_path'])
                if file_path.exists():
                    self.log_test("Basic Image Storage", True, f"Image saved to {file_path}")
                    return True
                else:
                    self.log_test("Basic Image Storage", False, "File not found after saving")
                    return False
            else:
                self.log_test("Basic Image Storage", False, result.get('error', 'Unknown error'))
                return False
                
        except Exception as e:
            self.log_test("Basic Image Storage", False, str(e))
            return False
    
    async def test_organized_file_structure(self):
        """Test organized file structure by agent ID and date"""
        try:
            # Create multiple test images with different dates
            test_dates = [
                datetime(2024, 1, 15),
                datetime(2024, 2, 20),
                datetime(2024, 3, 10)
            ]
            
            saved_paths = []
            
            for i, test_date in enumerate(test_dates):
                test_image = self.create_test_image()
                image_id = f"test_organized_{i:03d}"
                
                metadata = {
                    'prompt': f'Test image {i}',
                    'settings': {'nsfw': False},
                    'created_at': test_date.isoformat()
                }
                
                result = await self.storage_manager.save_image_with_metadata(
                    self.test_agent_id, image_id, test_image, metadata
                )
                
                if result['success']:
                    saved_paths.append(Path(result['file_path']))
            
            # Verify organized structure
            expected_structure = True
            for i, (path, date) in enumerate(zip(saved_paths, test_dates)):
                expected_path_parts = [
                    self.test_agent_id,
                    str(date.year),
                    f"{date.month:02d}",
                    f"test_organized_{i:03d}.png"
                ]
                
                # Check if path contains expected structure
                path_str = str(path)
                for part in expected_path_parts:
                    if part not in path_str:
                        expected_structure = False
                        break
            
            self.log_test("Organized File Structure", expected_structure, 
                         f"Verified {len(saved_paths)} images in organized structure")
            return expected_structure
            
        except Exception as e:
            self.log_test("Organized File Structure", False, str(e))
            return False
    
    async def test_metadata_retrieval(self):
        """Test metadata retrieval functionality"""
        try:
            # Save a test image first
            test_image = self.create_test_image()
            image_id = "test_metadata_001"
            
            original_metadata = {
                'prompt': 'Test metadata retrieval',
                'enhanced_prompt': 'Test metadata retrieval, detailed',
                'settings': {
                    'width': 512,
                    'height': 512,
                    'nsfw': False,
                    'quality': 95
                },
                'pipeline_used': 'test_pipeline',
                'generation_time': 3.5,
                'created_at': datetime.now().isoformat(),
                'tags': ['test', 'metadata']
            }
            
            # Save image
            save_result = await self.storage_manager.save_image_with_metadata(
                self.test_agent_id, image_id, test_image, original_metadata
            )
            
            if not save_result['success']:
                self.log_test("Metadata Retrieval", False, "Failed to save test image")
                return False
            
            # Retrieve metadata
            retrieved_metadata = await self.storage_manager.get_image_metadata(image_id)
            
            # Debug: Check what's in the database directly
            from models.database import get_db_manager
            db = get_db_manager()
            conn = db.get_connection()
            cursor = conn.execute("SELECT id, agent_id, prompt FROM generated_content WHERE id = ?", (image_id,))
            db_row = cursor.fetchone()
            conn.close()
            print(f"   Debug - Database row: id={db_row['id'] if db_row else None}, agent_id={db_row['agent_id'] if db_row else None}, prompt={db_row['prompt'] if db_row else None}")
            
            if retrieved_metadata:
                # Verify key metadata fields
                checks = [
                    retrieved_metadata.get('prompt') == original_metadata['prompt'],
                    retrieved_metadata.get('agent_id') == self.test_agent_id,
                    retrieved_metadata.get('image_id') == image_id,
                    'file_path' in retrieved_metadata,
                    'file_size' in retrieved_metadata,
                    'image_properties' in retrieved_metadata
                ]
                
                # Debug: print what we got vs what we expected
                print(f"   Debug - Retrieved metadata keys: {list(retrieved_metadata.keys())}")
                print(f"   Debug - Checks: {checks}")
                
                if all(checks):
                    self.log_test("Metadata Retrieval", True, "All metadata fields verified")
                    return True
                else:
                    failed_checks = []
                    if retrieved_metadata.get('prompt') != original_metadata['prompt']:
                        failed_checks.append(f"prompt mismatch: got '{retrieved_metadata.get('prompt')}', expected '{original_metadata['prompt']}'")
                    if retrieved_metadata.get('agent_id') != self.test_agent_id:
                        failed_checks.append(f"agent_id mismatch: got '{retrieved_metadata.get('agent_id')}', expected '{self.test_agent_id}'")
                    if retrieved_metadata.get('image_id') != image_id:
                        failed_checks.append(f"image_id mismatch: got '{retrieved_metadata.get('image_id')}', expected '{image_id}'")
                    if 'file_path' not in retrieved_metadata:
                        failed_checks.append("file_path missing")
                    if 'file_size' not in retrieved_metadata:
                        failed_checks.append("file_size missing")
                    if 'image_properties' not in retrieved_metadata:
                        failed_checks.append("image_properties missing")
                    
                    self.log_test("Metadata Retrieval", False, f"Failed checks: {'; '.join(failed_checks)}")
                    return False
            else:
                self.log_test("Metadata Retrieval", False, "No metadata retrieved")
                return False
                
        except Exception as e:
            self.log_test("Metadata Retrieval", False, str(e))
            return False
    
    async def test_storage_statistics(self):
        """Test storage statistics functionality"""
        try:
            # Get statistics for our test agent
            agent_stats = await self.storage_manager.get_storage_statistics(self.test_agent_id)
            
            # Get global statistics
            global_stats = await self.storage_manager.get_storage_statistics()
            
            # Verify statistics contain expected fields
            required_fields = [
                'total_images', 'total_size', 'total_size_mb',
                'directory_size', 'directory_size_mb'
            ]
            
            agent_checks = all(field in agent_stats for field in required_fields)
            global_checks = all(field in global_stats for field in required_fields)
            
            # Verify agent has some images
            has_images = agent_stats.get('total_images', 0) > 0
            
            if agent_checks and global_checks and has_images:
                self.log_test("Storage Statistics", True, 
                             f"Agent: {agent_stats['total_images']} images, "
                             f"{agent_stats['total_size_mb']:.1f}MB")
                return True
            else:
                self.log_test("Storage Statistics", False, "Statistics incomplete or no images found")
                return False
                
        except Exception as e:
            self.log_test("Storage Statistics", False, str(e))
            return False
    
    async def test_storage_integrity(self):
        """Test storage integrity verification"""
        try:
            # Run integrity check
            integrity_report = await self.storage_manager.verify_storage_integrity(self.test_agent_id)
            
            # Verify report structure
            required_fields = [
                'total_records', 'valid_records', 'missing_files',
                'orphaned_records', 'orphaned_files', 'integrity_score'
            ]
            
            has_all_fields = all(field in integrity_report for field in required_fields)
            
            if has_all_fields:
                integrity_score = integrity_report.get('integrity_score', 0)
                issues_found = integrity_report.get('issues_found', 0)
                
                self.log_test("Storage Integrity", True, 
                             f"Integrity score: {integrity_score:.2f}, "
                             f"Issues found: {issues_found}")
                return True
            else:
                self.log_test("Storage Integrity", False, "Integrity report incomplete")
                return False
                
        except Exception as e:
            self.log_test("Storage Integrity", False, str(e))
            return False
    
    async def cleanup_test_environment(self):
        """Clean up test environment"""
        try:
            if self.temp_dir and Path(self.temp_dir).exists():
                shutil.rmtree(self.temp_dir)
            
            self.log_test("Cleanup Test Environment", True, "Test environment cleaned up")
            return True
            
        except Exception as e:
            self.log_test("Cleanup Test Environment", False, str(e))
            return False
    
    async def run_all_tests(self):
        """Run all tests"""
        print("🧪 Starting Image Storage and Metadata Management Tests")
        print("=" * 60)
        
        # Setup
        if not await self.setup_test_environment():
            return False
        
        # Run tests
        tests = [
            self.test_basic_image_storage,
            self.test_organized_file_structure,
            self.test_metadata_retrieval,
            self.test_storage_statistics,
            self.test_storage_integrity
        ]
        
        for test in tests:
            await test()
        
        # Cleanup
        await self.cleanup_test_environment()
        
        # Summary
        print("\n" + "=" * 60)
        print("📊 Test Summary")
        print("=" * 60)
        
        passed = sum(1 for result in self.test_results if result['success'])
        total = len(self.test_results)
        
        print(f"Tests passed: {passed}/{total}")
        print(f"Success rate: {(passed/total)*100:.1f}%")
        
        if passed == total:
            print("🎉 All tests passed! Image Storage and Metadata Management is working correctly.")
            return True
        else:
            print("❌ Some tests failed. Please check the implementation.")
            
            # Show failed tests
            failed_tests = [r for r in self.test_results if not r['success']]
            if failed_tests:
                print("\nFailed tests:")
                for test in failed_tests:
                    print(f"  - {test['test']}: {test['message']}")
            
            return False

async def main():
    """Main test function"""
    test_suite = SimpleImageStorageTest()
    success = await test_suite.run_all_tests()
    
    if success:
        print("\n✅ Task 10: Add Image Storage and Metadata Management - COMPLETED")
        sys.exit(0)
    else:
        print("\n❌ Task 10: Add Image Storage and Metadata Management - FAILED")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())