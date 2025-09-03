# Image Generation API Documentation

This document provides comprehensive API documentation for the image generation endpoints in the AI Girlfriend Assistant application.

## Overview

The Image Generation API provides endpoints for managing local models, generating images, handling asynchronous generation queues, and managing character consistency. All endpoints support both synchronous and asynchronous operations.

## Base URL

```
http://127.0.0.1:8000/api/v1
```

## Authentication

Currently, the API operates in local mode without authentication. Future versions may include API key authentication for security.

## Endpoints Overview

### Model Management
- `GET /models` - List available models
- `POST /models/load` - Load a specific model
- `DELETE /models/{model_id}` - Unload a model
- `GET /models/{model_id}/status` - Get model status

### Image Generation
- `POST /images/generate` - Generate image synchronously
- `POST /images/generate-async` - Generate image asynchronously
- `GET /images/{image_id}` - Retrieve generated image
- `DELETE /images/{image_id}` - Delete generated image

### Queue Management
- `GET /queue/status` - Get queue status
- `POST /queue/{request_id}/cancel` - Cancel queued request
- `GET /queue/history` - Get generation history

### Character Consistency
- `POST /characters/{agent_id}/profile` - Update character profile
- `GET /characters/{agent_id}/profile` - Get character profile
- `POST /characters/{agent_id}/generate` - Generate with character consistency

## Detailed Endpoint Documentation

### Model Management Endpoints

#### List Available Models
```http
GET /api/v1/models
```

**Response:**
```json
{
  "status": "success",
  "models": [
    {
      "id": "artful-nsfw-v2-flux",
      "name": "ArtfulNSFWV2Flux",
      "path": "models/imgModel/ArtfulNSFWV2Flux.safetensors",
      "type": "flux",
      "nsfw_capable": true,
      "memory_requirements": 8192,
      "status": "loaded",
      "optimal_settings": {
        "steps": 25,
        "guidance_scale": 7.5,
        "scheduler": "DPMSolver"
      }
    }
  ]
}
```

#### Load Model
```http
POST /api/v1/models/load
```

**Request Body:**
```json
{
  "model_id": "artful-nsfw-v2-flux",
  "force_reload": false,
  "optimization_level": "balanced"
}
```

**Response:**
```json
{
  "status": "success",
  "message": "Model loaded successfully",
  "model_id": "artful-nsfw-v2-flux",
  "memory_used": 7680,
  "load_time": 12.5
}
```

#### Unload Model
```http
DELETE /api/v1/models/{model_id}
```

**Response:**
```json
{
  "status": "success",
  "message": "Model unloaded successfully",
  "memory_freed": 7680
}
```

### Image Generation Endpoints

#### Synchronous Image Generation
```http
POST /api/v1/images/generate
```

**Request Body:**
```json
{
  "prompt": "a beautiful woman with long brown hair, photorealistic",
  "negative_prompt": "blurry, low quality, distorted",
  "model_id": "artful-nsfw-v2-flux",
  "settings": {
    "width": 1024,
    "height": 1024,
    "steps": 25,
    "guidance_scale": 7.5,
    "quality": "high",
    "nsfw": true,
    "seed": 42
  },
  "agent_id": "agent_123",
  "use_character_consistency": true
}
```

**Response:**
```json
{
  "status": "success",
  "image_id": "img_456789",
  "image_url": "/api/v1/images/img_456789",
  "image_data": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAA...",
  "metadata": {
    "generation_time": 15.2,
    "model_used": "artful-nsfw-v2-flux",
    "settings_used": {
      "width": 1024,
      "height": 1024,
      "steps": 25,
      "guidance_scale": 7.5,
      "seed": 42
    },
    "character_consistency": {
      "agent_id": "agent_123",
      "consistency_score": 0.92
    }
  }
}
```

#### Asynchronous Image Generation
```http
POST /api/v1/images/generate-async
```

**Request Body:** (Same as synchronous generation)

**Response:**
```json
{
  "status": "queued",
  "request_id": "req_789012",
  "estimated_wait_time": 45,
  "queue_position": 2,
  "websocket_channel": "image_generation_req_789012"
}
```

#### Retrieve Generated Image
```http
GET /api/v1/images/{image_id}
```

**Query Parameters:**
- `format` (optional): `json` | `binary` (default: `binary`)
- `include_metadata` (optional): `true` | `false` (default: `false`)

**Response (Binary):**
```
Content-Type: image/png
Content-Length: 2048576

[Binary image data]
```

**Response (JSON):**
```json
{
  "status": "success",
  "image_id": "img_456789",
  "image_data": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAA...",
  "metadata": {
    "created_at": "2024-01-15T10:30:00Z",
    "file_size": 2048576,
    "dimensions": {
      "width": 1024,
      "height": 1024
    },
    "generation_settings": {...}
  }
}
```

### Queue Management Endpoints

#### Get Queue Status
```http
GET /api/v1/queue/status
```

**Response:**
```json
{
  "status": "success",
  "queue_info": {
    "total_requests": 5,
    "processing": 1,
    "queued": 4,
    "average_processing_time": 18.5,
    "estimated_wait_time": 74
  },
  "current_requests": [
    {
      "request_id": "req_789012",
      "status": "processing",
      "progress": 0.65,
      "estimated_completion": "2024-01-15T10:32:15Z"
    },
    {
      "request_id": "req_789013",
      "status": "queued",
      "queue_position": 1,
      "estimated_start": "2024-01-15T10:31:45Z"
    }
  ]
}
```

#### Cancel Queued Request
```http
POST /api/v1/queue/{request_id}/cancel
```

**Response:**
```json
{
  "status": "success",
  "message": "Request cancelled successfully",
  "request_id": "req_789012",
  "was_processing": false
}
```

### Character Consistency Endpoints

#### Update Character Profile
```http
POST /api/v1/characters/{agent_id}/profile
```

**Request Body:**
```json
{
  "physical_traits": {
    "ethnicity": "caucasian",
    "age": 25,
    "height": 165,
    "body_type": "athletic"
  },
  "facial_features": {
    "eye_color": "blue",
    "eye_shape": "almond",
    "face_shape": "oval",
    "skin_tone": "fair"
  },
  "hair": {
    "color": "brown",
    "length": "long",
    "texture": "wavy",
    "style": "loose"
  },
  "clothing": {
    "style": "casual",
    "colors": ["blue", "white"],
    "current_outfit": "jeans and t-shirt"
  }
}
```

**Response:**
```json
{
  "status": "success",
  "message": "Character profile updated successfully",
  "agent_id": "agent_123",
  "consistency_seed": 42,
  "profile_hash": "abc123def456"
}
```

#### Generate with Character Consistency
```http
POST /api/v1/characters/{agent_id}/generate
```

**Request Body:**
```json
{
  "base_prompt": "portrait photo, professional lighting",
  "scene_description": "sitting in a coffee shop",
  "emotion": "happy",
  "pose": "casual sitting",
  "settings": {
    "width": 1024,
    "height": 1024,
    "quality": "high"
  }
}
```

**Response:** (Same format as standard image generation)

## WebSocket Events

### Image Generation Progress
```javascript
// Connect to WebSocket
const ws = new WebSocket('ws://127.0.0.1:8000/ws/image_generation');

// Listen for progress updates
ws.onmessage = function(event) {
  const data = JSON.parse(event.data);
  
  switch(data.type) {
    case 'generation_started':
      console.log(`Generation started: ${data.request_id}`);
      break;
      
    case 'generation_progress':
      console.log(`Progress: ${data.progress * 100}%`);
      break;
      
    case 'generation_completed':
      console.log(`Completed: ${data.image_id}`);
      break;
      
    case 'generation_failed':
      console.log(`Failed: ${data.error}`);
      break;
  }
};
```

### Event Types

#### Generation Started
```json
{
  "type": "generation_started",
  "request_id": "req_789012",
  "estimated_time": 18.5,
  "model_used": "artful-nsfw-v2-flux"
}
```

#### Generation Progress
```json
{
  "type": "generation_progress",
  "request_id": "req_789012",
  "progress": 0.65,
  "current_step": 16,
  "total_steps": 25,
  "time_remaining": 6.2
}
```

#### Generation Completed
```json
{
  "type": "generation_completed",
  "request_id": "req_789012",
  "image_id": "img_456789",
  "image_url": "/api/v1/images/img_456789",
  "generation_time": 15.2,
  "metadata": {...}
}
```

#### Generation Failed
```json
{
  "type": "generation_failed",
  "request_id": "req_789012",
  "error": "Insufficient GPU memory",
  "error_code": "MEMORY_ERROR",
  "retry_possible": true,
  "suggested_action": "Reduce image resolution or close other applications"
}
```

## Error Handling

### Standard Error Response Format
```json
{
  "status": "error",
  "error": {
    "code": "ERROR_CODE",
    "message": "Human readable error message",
    "details": "Additional technical details",
    "suggestions": [
      "Try reducing image resolution",
      "Ensure sufficient GPU memory is available"
    ]
  },
  "request_id": "req_789012"
}
```

### Common Error Codes

#### Model Errors
- `MODEL_NOT_FOUND`: Requested model doesn't exist
- `MODEL_LOAD_FAILED`: Model failed to load
- `MODEL_MEMORY_ERROR`: Insufficient memory for model
- `MODEL_CORRUPTED`: Model file is corrupted

#### Generation Errors
- `GENERATION_FAILED`: General generation failure
- `INVALID_PROMPT`: Prompt contains invalid content
- `MEMORY_ERROR`: Insufficient memory for generation
- `TIMEOUT_ERROR`: Generation timed out

#### Queue Errors
- `QUEUE_FULL`: Generation queue is full
- `REQUEST_NOT_FOUND`: Request ID not found
- `ALREADY_CANCELLED`: Request already cancelled

## Rate Limiting

### Current Limits
- **Synchronous Generation**: 1 request per 30 seconds per client
- **Asynchronous Generation**: 5 requests per minute per client
- **Queue Size**: Maximum 10 requests per client
- **Image Storage**: 100 images per agent maximum

### Rate Limit Headers
```http
X-RateLimit-Limit: 5
X-RateLimit-Remaining: 3
X-RateLimit-Reset: 1642248000
```

## Performance Optimization

### Request Optimization
- Use asynchronous generation for non-urgent requests
- Batch similar requests when possible
- Cache frequently used character profiles
- Optimize image settings for your hardware

### Response Optimization
- Use binary format for image retrieval when possible
- Enable compression for JSON responses
- Implement client-side caching for metadata

## SDK Examples

### Python SDK Example
```python
import requests
import json

class ImageGenerationClient:
    def __init__(self, base_url="http://127.0.0.1:8000/api/v1"):
        self.base_url = base_url
    
    def generate_image(self, prompt, agent_id=None, **settings):
        payload = {
            "prompt": prompt,
            "agent_id": agent_id,
            "settings": settings
        }
        
        response = requests.post(
            f"{self.base_url}/images/generate",
            json=payload
        )
        
        return response.json()
    
    def get_queue_status(self):
        response = requests.get(f"{self.base_url}/queue/status")
        return response.json()

# Usage
client = ImageGenerationClient()
result = client.generate_image(
    "a beautiful portrait",
    agent_id="agent_123",
    width=1024,
    height=1024,
    quality="high"
)
```

### JavaScript SDK Example
```javascript
class ImageGenerationAPI {
  constructor(baseUrl = 'http://127.0.0.1:8000/api/v1') {
    this.baseUrl = baseUrl;
  }
  
  async generateImage(prompt, options = {}) {
    const response = await fetch(`${this.baseUrl}/images/generate`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        prompt,
        ...options
      })
    });
    
    return await response.json();
  }
  
  async generateImageAsync(prompt, options = {}) {
    const response = await fetch(`${this.baseUrl}/images/generate-async`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        prompt,
        ...options
      })
    });
    
    return await response.json();
  }
}

// Usage
const api = new ImageGenerationAPI();
const result = await api.generateImage('a beautiful portrait', {
  agent_id: 'agent_123',
  settings: {
    width: 1024,
    height: 1024,
    quality: 'high'
  }
});
```

## Migration Guide

### From Previous API Version
If migrating from a previous API version:

1. **Update Endpoints**: New base path `/api/v1`
2. **Request Format**: New structured request format
3. **Response Format**: Enhanced response with metadata
4. **Error Handling**: New standardized error format
5. **WebSocket Events**: New event-based progress tracking

### Breaking Changes
- Synchronous generation now returns full metadata
- Queue management requires explicit request IDs
- Character consistency requires separate profile setup
- Image storage now organized by agent ID

## Support and Feedback

For API support, documentation updates, or feature requests:
- **GitHub Issues**: Report bugs and request features
- **API Documentation**: Check for latest updates
- **Developer Community**: Join discussions and share feedback

## Changelog

### Version 1.0.0 (Current)
- Initial API release
- Local model management
- Synchronous and asynchronous generation
- Character consistency engine
- WebSocket progress tracking
- Comprehensive error handling