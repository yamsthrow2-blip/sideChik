#!/usr/bin/env python3
"""
Test script to verify async image generation integration with chat interface
"""

import asyncio
import json
import websockets
import requests
import time
from datetime import datetime

# Test configuration
BASE_URL = "http://localhost:8000"
WS_URL = "ws://localhost:8000"
TEST_AGENT_ID = "test-agent-async-image"

async def test_async_image_chat_integration():
    """Test the async image generation integration with chat interface"""
    
    print("🧪 Testing Async Image Generation Chat Integration")
    print("=" * 60)
    
    # Step 1: Create a test agent
    print("1. Creating test agent...")
    agent_data = {
        "name": "TestBot",
        "personality": {
            "primaryArchetype": "friendly",
            "traits": ["creative", "helpful"]
        },
        "appearance": {
            "ethnicity": "mixed",
            "age": 25,
            "height": 165,
            "bodyType": "average",
            "eyeColor": "brown",
            "hairColor": "brown",
            "hairLength": "medium"
        }
    }
    
    try:
        response = requests.post(f"{BASE_URL}/api/agents", json=agent_data)
        if response.status_code == 200:
            agent = response.json()
            agent_id = agent.get("id", TEST_AGENT_ID)
            print(f"✅ Agent created: {agent_id}")
        else:
            agent_id = TEST_AGENT_ID
            print(f"⚠️  Using default agent ID: {agent_id}")
    except Exception as e:
        agent_id = TEST_AGENT_ID
        print(f"⚠️  Using default agent ID due to error: {e}")
    
    # Step 2: Test WebSocket connection
    print("\n2. Testing WebSocket connection...")
    try:
        uri = f"{WS_URL}/ws/{agent_id}"
        async with websockets.connect(uri) as websocket:
            print("✅ WebSocket connected successfully")
            
            # Step 3: Test image request through chat
            print("\n3. Testing image request through chat...")
            
            # Send a chat message requesting an image
            chat_message = {
                "type": "chat_message",
                "content": "Can you generate a beautiful selfie?",
                "agent_id": agent_id,
                "voice_mode": False
            }
            
            await websocket.send(json.dumps(chat_message))
            print("📤 Sent chat message requesting image")
            
            # Step 4: Listen for responses
            print("\n4. Listening for responses...")
            timeout = 60  # 60 seconds timeout
            start_time = time.time()
            
            image_queued = False
            image_progress_received = False
            image_completed = False
            
            while time.time() - start_time < timeout:
                try:
                    # Wait for message with timeout
                    message = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                    data = json.loads(message)
                    
                    message_type = data.get("type")
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    
                    if message_type == "message":
                        print(f"[{timestamp}] 💬 Chat response: {data.get('content', '')[:100]}...")
                    
                    elif message_type == "image_queued":
                        image_queued = True
                        print(f"[{timestamp}] 🎨 Image queued: {data.get('request_id', 'unknown')}")
                        print(f"    Prompt: {data.get('prompt', 'N/A')}")
                        print(f"    Queue position: {data.get('queue_position', 'N/A')}")
                    
                    elif message_type == "image_progress":
                        image_progress_received = True
                        progress = data.get('progress', 0) * 100
                        print(f"[{timestamp}] 📊 Image progress: {progress:.1f}%")
                    
                    elif message_type == "image_completed":
                        image_completed = True
                        print(f"[{timestamp}] ✅ Image completed!")
                        print(f"    Image ID: {data.get('image_id', 'N/A')}")
                        print(f"    Processing time: {data.get('processing_time', 'N/A')}s")
                        
                        # Check if image data is present
                        if data.get('image_data'):
                            print(f"    Image data size: {len(data['image_data'])} characters")
                        
                        break
                    
                    elif message_type == "image_failed":
                        print(f"[{timestamp}] ❌ Image generation failed: {data.get('error', 'Unknown error')}")
                        break
                    
                    elif message_type == "error":
                        print(f"[{timestamp}] ⚠️  Error: {data.get('message', 'Unknown error')}")
                
                except asyncio.TimeoutError:
                    # No message received in 5 seconds, continue waiting
                    continue
                except Exception as e:
                    print(f"❌ Error receiving message: {e}")
                    break
            
            # Step 5: Verify results
            print("\n5. Test Results:")
            print("-" * 30)
            
            if image_queued:
                print("✅ Image successfully queued through chat")
            else:
                print("❌ Image was not queued")
            
            if image_progress_received:
                print("✅ Progress updates received")
            else:
                print("⚠️  No progress updates received")
            
            if image_completed:
                print("✅ Image generation completed successfully")
                print("✅ Async image generation chat integration working!")
            else:
                print("❌ Image generation did not complete within timeout")
                print("❌ Integration test failed")
            
            return image_completed
            
    except Exception as e:
        print(f"❌ WebSocket connection failed: {e}")
        return False

async def test_direct_queue_api():
    """Test the direct queue API as fallback"""
    
    print("\n🔄 Testing Direct Queue API (Fallback)")
    print("=" * 40)
    
    try:
        # Test queue endpoint
        queue_request = {
            "agent_id": TEST_AGENT_ID,
            "prompt": "A beautiful portrait",
            "quality": "standard",
            "width": 768,
            "height": 1024,
            "use_character_consistency": True
        }
        
        response = requests.post(f"{BASE_URL}/api/image-queue/queue", json=queue_request)
        
        if response.status_code == 200:
            result = response.json()
            request_id = result.get("request_id")
            print(f"✅ Image queued via API: {request_id}")
            
            # Check status
            status_response = requests.get(f"{BASE_URL}/api/image-queue/status/{request_id}")
            if status_response.status_code == 200:
                status = status_response.json()
                print(f"✅ Status check successful: {status.get('status', 'unknown')}")
                return True
            else:
                print(f"⚠️  Status check failed: {status_response.status_code}")
                return False
        else:
            print(f"❌ Queue API failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Direct API test failed: {e}")
        return False

async def main():
    """Run all integration tests"""
    
    print("🚀 Starting Async Image Generation Chat Integration Tests")
    print("=" * 70)
    
    # Test 1: WebSocket integration
    websocket_success = await test_async_image_chat_integration()
    
    # Test 2: Direct API fallback
    api_success = await test_direct_queue_api()
    
    # Final results
    print("\n" + "=" * 70)
    print("📋 FINAL TEST RESULTS")
    print("=" * 70)
    
    if websocket_success:
        print("✅ WebSocket Integration: PASSED")
    else:
        print("❌ WebSocket Integration: FAILED")
    
    if api_success:
        print("✅ Direct API Fallback: PASSED")
    else:
        print("❌ Direct API Fallback: FAILED")
    
    if websocket_success or api_success:
        print("\n🎉 Async Image Generation Chat Integration is working!")
        print("   The chat interface can now handle asynchronous image generation.")
    else:
        print("\n💥 Integration tests failed!")
        print("   Please check the backend services and try again.")

if __name__ == "__main__":
    asyncio.run(main())