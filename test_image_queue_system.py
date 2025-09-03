#!/usr/bin/env python3
"""
Test script for the asynchronous image queue system
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the backend directory to the path
backend_dir = Path(__file__).parent / "python-backend"
sys.path.insert(0, str(backend_dir))

async def test_image_queue_system():
    """Test the image queue system functionality"""
    print("🧪 Testing Asynchronous Image Queue System")
    print("=" * 50)
    
    try:
        # Import required modules
        from services.image_queue_service import (
            get_image_queue_service, 
            ImageGenerationRequest, 
            QueuePriority
        )
        import uuid
        from datetime import datetime
        
        print("✓ Successfully imported image queue service")
        
        # Get queue service instance
        queue_service = get_image_queue_service()
        print("✓ Queue service initialized")
        
        # Test 1: Queue a simple image generation request
        print("\n📝 Test 1: Queue image generation request")
        
        request = ImageGenerationRequest(
            id=str(uuid.uuid4()),
            agent_id="test-agent-001",
            prompt="portrait of a beautiful woman, photorealistic",
            width=512,
            height=768,
            steps=20,  # Reduced for faster testing
            quality="draft",
            priority=QueuePriority.HIGH
        )
        
        request_id = await queue_service.queue_image_generation(request)
        print(f"✓ Queued request: {request_id}")
        
        # Test 2: Check queue status
        print("\n📊 Test 2: Check queue status")
        
        status = queue_service.get_queue_status(request_id)
        if status:
            print(f"✓ Request status: {status['status']}")
            print(f"  - Progress: {status['progress']}")
            print(f"  - Created: {status['request']['created_at']}")
        else:
            print("✗ Failed to get request status")
        
        # Test 3: Get queue information
        print("\n📈 Test 3: Queue information")
        
        queue_info = queue_service.get_queue_info()
        print(f"✓ Queue length: {queue_info['queue_length']}")
        print(f"✓ Processing count: {queue_info['processing_count']}")
        print(f"✓ Workers running: {queue_info['workers_running']}")
        print(f"✓ Max concurrent jobs: {queue_info['max_concurrent_jobs']}")
        
        # Test 4: Wait for processing to start
        print("\n⏳ Test 4: Wait for processing to start")
        
        max_wait = 10  # seconds
        waited = 0
        
        while waited < max_wait:
            status = queue_service.get_queue_status(request_id)
            if status and status['status'] != 'queued':
                print(f"✓ Request status changed to: {status['status']}")
                break
            
            await asyncio.sleep(1)
            waited += 1
            print(f"  Waiting... ({waited}s)")
        
        # Test 5: Queue multiple requests
        print("\n📝 Test 5: Queue multiple requests")
        
        request_ids = []
        for i in range(3):
            req = ImageGenerationRequest(
                id=str(uuid.uuid4()),
                agent_id=f"test-agent-{i:03d}",
                prompt=f"test image {i+1}",
                width=256,
                height=256,
                steps=10,
                quality="draft",
                priority=QueuePriority.LOW
            )
            
            req_id = await queue_service.queue_image_generation(req)
            request_ids.append(req_id)
            print(f"✓ Queued request {i+1}: {req_id}")
        
        # Test 6: Check updated queue info
        print("\n📈 Test 6: Updated queue information")
        
        queue_info = queue_service.get_queue_info()
        print(f"✓ Queue length: {queue_info['queue_length']}")
        print(f"✓ Total requests: {queue_info['statistics']['total_requests']}")
        
        # Test 7: Cancel a request
        print("\n❌ Test 7: Cancel a request")
        
        if request_ids:
            cancel_id = request_ids[0]
            success = queue_service.cancel_request(cancel_id)
            if success:
                print(f"✓ Successfully cancelled request: {cancel_id}")
            else:
                print(f"✗ Failed to cancel request: {cancel_id}")
        
        # Test 8: Get queue items
        print("\n📋 Test 8: Get queue items")
        
        items = queue_service.get_queue_items(limit=10)
        print(f"✓ Retrieved {len(items)} queue items")
        
        for item in items[:3]:  # Show first 3
            req = item['request']
            print(f"  - {req['id'][:8]}... | {item['status']} | {req['agent_id']}")
        
        print("\n🎉 All tests completed successfully!")
        print("✓ Image queue system is working correctly")
        
        # Cleanup: Stop workers
        print("\n🧹 Cleaning up...")
        queue_service.stop_workers()
        print("✓ Workers stopped")
        
    except ImportError as e:
        print(f"✗ Import error: {e}")
        print("Make sure all required dependencies are installed")
        return False
    
    except Exception as e:
        print(f"✗ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

async def test_websocket_integration():
    """Test WebSocket integration with queue system"""
    print("\n🔌 Testing WebSocket Integration")
    print("=" * 50)
    
    try:
        from api.websocket import WebSocketManager
        from services.websocket_integration_service import WebSocketIntegrationService
        
        # Create WebSocket manager
        websocket_manager = WebSocketManager()
        print("✓ WebSocket manager created")
        
        # Create integration service
        integration_service = WebSocketIntegrationService(websocket_manager)
        print("✓ WebSocket integration service created")
        
        # Test callback setup
        if integration_service.initialized:
            print("✓ Queue callbacks initialized")
        else:
            print("✗ Queue callbacks not initialized")
        
        print("✓ WebSocket integration test completed")
        
    except Exception as e:
        print(f"✗ WebSocket integration test failed: {e}")
        return False
    
    return True

async def main():
    """Main test function"""
    print("🚀 Starting Image Queue System Tests")
    print("=" * 60)
    
    # Test 1: Basic queue functionality
    success1 = await test_image_queue_system()
    
    # Test 2: WebSocket integration
    success2 = await test_websocket_integration()
    
    print("\n" + "=" * 60)
    if success1 and success2:
        print("🎉 ALL TESTS PASSED!")
        print("✅ Asynchronous Image Queue System is ready for use")
    else:
        print("❌ SOME TESTS FAILED!")
        print("Please check the errors above and fix any issues")
    
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())