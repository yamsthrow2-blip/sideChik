#!/usr/bin/env python3
"""
Comprehensive test for Image Storage and Metadata Management System

This test verifies the implementation of Task 10: Add Image Storage and Metadata Management
from the image-generation-fixes spec.
"""

import asyncio
import json
import tempfile
import shutil
from pathlib import Path
from datetime import datetime, timedelta
from PIL import Image
import requests
import sys
import os

# Add the backend directory to the path
sys.path.append('python-backend')

from services.image_storage_manager import ImageStorageManager, get_image_storage_manager
from services.image_generation_service import get_image_generation_service
from models.database import get_db_manager

class ImageStorageTestSuite:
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
                
                if all(checks):
                    self.log_test("Metadata Retrieval", True, "All metadata fields verified")
                    return True
                else:
                    self.log_test("Metadata Retrieval", False, "Some metadata fields missing or incorrect")
                    return False
            else:
                self.log_test("Metadata Retrieval", False, "No metadata retrieved")
                return False
                
        except Exception as e:
            self.log_test("Metadata Retrieval", False, str(e))
            return False
    
    async def test_image_listing_and_filtering(self):
        """Test image listing with filtering and pagination"""
        try:
            # Create multiple test images with different properties
            test_images = [
                {'id': 'list_test_001', 'nsfw': False, 'tags': ['landscape']},
                {'id': 'list_test_002', 'nsfw': True, 'tags': ['portrait']},
                {'id': 'list_test_003', 'nsfw': False, 'tags': ['abstract']},
                {'id': 'list_test_004', 'nsfw': True, 'tags': ['landscape', 'nsfw']},
            ]
            
            # Save all test images
            for img_data in test_images:
                test_image = self.create_test_image()
                metadata = {
                    'prompt': f'Test image {img_data["id"]}',
                    'settings': {'nsfw': img_data['nsfw']},
                    'tags': img_data['tags'],
                    'created_at': datetime.now().isoformat()
                }
                
                await self.storage_manager.save_image_with_metadata(
                    self.test_agent_id, img_data['id'], test_image, metadata
                )
            
            # Test listing all images
            all_images = await self.storage_manager.list_agent_images(self.test_agent_id)
            
            # Test filtering by NSFW
            nsfw_images = await self.storage_manager.list_agent_images(
                self.test_agent_id, filters={'nsfw': True}
            )
            
            sfw_images = await self.storage_manager.list_agent_images(
                self.test_agent_id, filters={'nsfw': False}
            )
            
            # Verify results
            checks = [
                len(all_images['images']) >= 4,  # At least our test images
                len(nsfw_images['images']) >= 2,  # At least 2 NSFW images
                len(sfw_images['images']) >= 2,   # At least 2 SFW images
                all_images['total_count'] >= 4
            ]
            
            if all(checks):
                self.log_test("Image Listing and Filtering", True, 
                             f"Listed {len(all_images['images'])} total, "
                             f"{len(nsfw_images['images'])} NSFW, "
                             f"{len(sfw_images['images'])} SFW")
                return True
            else:
                self.log_test("Image Listing and Filtering", False, "Filtering results incorrect")
                return False
                
        except Exception as e:
            self.log_test("Image Listing and Filtering", False, str(e))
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
    
    async def test_cleanup_mechanisms(self):
        """Test cleanup mechanisms for old images"""
        try:
            # Create old test images (simulate old dates)
            old_date = datetime.now() - timedelta(days=35)
            recent_date = datetime.now() - timedelta(days=5)
            
            old_images = []
            recent_images = []
            
            # Create old images
            for i in range(3):
                test_image = self.create_test_image()
                image_id = f"old_image_{i:03d}"
                
                metadata = {
                    'prompt': f'Old test image {i}',
                    'settings': {'nsfw': False},
                    'created_at': old_date.isoformat()
                }
                
                result = await self.storage_manager.save_image_with_metadata(
                    self.test_agent_id, image_id, test_image, metadata
                )
                
                if result['success']:
                    old_images.append(image_id)
            
            # Create recent images
            for i in range(2):
                test_image = self.create_test_image()
                image_id = f"recent_image_{i:03d}"
                
                metadata = {
                    'prompt': f'Recent test image {i}',
                    'settings': {'nsfw': False},
                    'created_at': recent_date.isoformat()
                }
                
                result = await self.storage_manager.save_image_with_metadata(
                    self.test_agent_id, image_id, test_image, metadata
                )
                
                if result['success']:
                    recent_images.append(image_id)
            
            # Get initial count
            initial_stats = await self.storage_manager.get_storage_statistics(self.test_agent_id)
            initial_count = initial_stats.get('total_images', 0)
            
            # Run cleanup (30 days threshold)
            cleanup_result = await self.storage_manager.cleanup_unused_images(days_threshold=30)
            
            # Get final count
            final_stats = await self.storage_manager.get_storage_statistics(self.test_agent_id)
            final_count = final_stats.get('total_images', 0)
            
            # Verify cleanup worked
            images_removed = cleanup_result.get('deleted_count', 0)
            
            if images_removed > 0:
                self.log_test("Cleanup Mechanisms", True, 
                             f"Cleaned up {images_removed} old images")
                return True
            else:
                self.log_test("Cleanup Mechanisms", False, "No images were cleaned up")
                return False
                
        except Exception as e:
            self.log_test("Cleanup Mechanisms", False, str(e))
            return False
    
    async def test_storage_integrity(self):
        """Test storage integrity verification and repair"""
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
    
    async def test_metadata_updates(self):
        """Test metadata update functionality"""
        try:
            # Create test image
            test_image = self.create_test_image()
            image_id = "test_update_001"
            
            metadata = {
                'prompt': 'Test metadata updates',
                'settings': {'nsfw': False},
                'created_at': datetime.now().isoformat(),
                'tags': ['original']
            }
            
            # Save image
            save_result = await self.storage_manager.save_image_with_metadata(
                self.test_agent_id, image_id, test_image, metadata
            )
            
            if not save_result['success']:
                self.log_test("Metadata Updates", False, "Failed to save test image")
                return False
            
            # Update metadata
            updates = {
                'favorite': True,
                'tags': ['updated', 'favorite'],
                'metadata': {
                    'custom_field': 'custom_value'
                }
            }
            
            update_success = await self.storage_manager.update_image_metadata(image_id, updates)
            
            if update_success:
                # Verify updates
                updated_metadata = await self.storage_manager.get_image_metadata(image_id)
                
                checks = [
                    updated_metadata.get('favorite') == True,
                    'updated' in updated_metadata.get('tags', []),
                    'favorite' in updated_metadata.get('tags', [])
                ]
                
                if all(checks):
                    self.log_test("Metadata Updates", True, "Metadata updated successfully")
                    return True
                else:
                    self.log_test("Metadata Updates", False, "Updates not applied correctly")
                    return False
            else:
                self.log_test("Metadata Updates", False, "Update operation failed")
                return False
                
        except Exception as e:
            self.log_test("Metadata Updates", False, str(e))
            return False
    
    async def test_api_endpoints(self):
        """Test API endpoints for image storage management"""
        try:
            # This would require the API server to be running
            # For now, we'll just verify the routes exist
            from api.routes.image_storage import router
            
            # Check that router has expected routes
            route_paths = [route.path for route in router.routes]
            
            expected_paths = [
                '/agents/{agent_id}/images',
                '/images/{image_id}',
                '/storage/statistics',
                '/storage/cleanup',
                '/storage/integrity',
                '/storage/repair'
            ]
            
            has_all_routes = all(
                any(expected in path for path in route_paths) 
                for expected in expected_paths
            )
            
            if has_all_routes:
                self.log_test("API Endpoints", True, f"All {len(expected_paths)} endpoints available")
                return True
            else:
                self.log_test("API Endpoints", False, "Some API endpoints missing")
                return False
                
        except Exception as e:
            self.log_test("API Endpoints", False, str(e))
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
            self.test_image_listing_and_filtering,
            self.test_storage_statistics,
            self.test_cleanup_mechanisms,
            self.test_storage_integrity,
            self.test_metadata_updates,
            self.test_api_endpoints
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
    test_suite = ImageStorageTestSuite()
    success = await test_suite.run_all_tests()
    
    if success:
        print("\n✅ Task 10: Add Image Storage and Metadata Management - COMPLETED")
        sys.exit(0)
    else:
        print("\n❌ Task 10: Add Image Storage and Metadata Management - FAILED")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())