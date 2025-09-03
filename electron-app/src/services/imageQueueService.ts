/**
 * Image Queue Service for asynchronous image generation
 * Integrates with the backend queue system and WebSocket notifications
 */

export interface ImageGenerationRequest {
  agent_id: string;
  prompt: string;
  negative_prompt?: string;
  width?: number;
  height?: number;
  steps?: number;
  guidance_scale?: number;
  seed?: number;
  nsfw?: boolean;
  style?: string;
  quality?: 'draft' | 'standard' | 'high' | 'ultra';
  use_character_consistency?: boolean;
  lora_configs?: any[];
  priority?: number;
  timeout_seconds?: number;
}

export interface QueueStatus {
  request_id: string;
  status: 'queued' | 'processing' | 'completed' | 'failed' | 'cancelled';
  progress: number;
  created_at: string;
  started_at?: string;
  completed_at?: string;
  error?: string;
  result?: any;
  retry_count: number;
  queue_position?: number;
}

export interface QueueInfo {
  queue_length: number;
  processing_count: number;
  completed_count: number;
  failed_count: number;
  max_queue_size: number;
  max_concurrent_jobs: number;
  workers_running: boolean;
  statistics: {
    total_requests: number;
    completed_requests: number;
    failed_requests: number;
    cancelled_requests: number;
    average_processing_time: number;
    queue_high_water_mark: number;
  };
}

export class ImageQueueService {
  private baseUrl: string;
  private websocket: WebSocket | null = null;
  private eventListeners: Map<string, ((data: any) => void)[]> = new Map();

  constructor(baseUrl: string = 'http://localhost:8000') {
    this.baseUrl = baseUrl;
  }

  /**
   * Queue an image generation request
   */
  async queueImageGeneration(request: ImageGenerationRequest): Promise<string> {
    const response = await fetch(`${this.baseUrl}/api/image-queue/queue`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(request),
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || 'Failed to queue image generation');
    }

    const result = await response.json();
    return result.request_id;
  }

  /**
   * Get status of a queued request
   */
  async getRequestStatus(requestId: string): Promise<QueueStatus | null> {
    try {
      const response = await fetch(`${this.baseUrl}/api/image-queue/status/${requestId}`);
      
      if (response.status === 404) {
        return null;
      }

      if (!response.ok) {
        throw new Error('Failed to get request status');
      }

      return await response.json();
    } catch (error) {
      console.error('Error getting request status:', error);
      return null;
    }
  }

  /**
   * Cancel a queued request
   */
  async cancelRequest(requestId: string): Promise<boolean> {
    try {
      const response = await fetch(`${this.baseUrl}/api/image-queue/cancel/${requestId}`, {
        method: 'DELETE',
      });

      return response.ok;
    } catch (error) {
      console.error('Error cancelling request:', error);
      return false;
    }
  }

  /**
   * Get queue information and statistics
   */
  async getQueueInfo(): Promise<QueueInfo> {
    const response = await fetch(`${this.baseUrl}/api/image-queue/info`);
    
    if (!response.ok) {
      throw new Error('Failed to get queue info');
    }

    return await response.json();
  }

  /**
   * Get requests for a specific agent
   */
  async getAgentRequests(agentId: string, status?: string, limit: number = 20): Promise<any[]> {
    const params = new URLSearchParams();
    if (status) params.append('status', status);
    params.append('limit', limit.toString());

    const response = await fetch(`${this.baseUrl}/api/image-queue/agent/${agentId}/requests?${params}`);
    
    if (!response.ok) {
      throw new Error('Failed to get agent requests');
    }

    const result = await response.json();
    return result.requests;
  }

  /**
   * Connect to WebSocket for real-time notifications
   */
  connectWebSocket(agentId: string): void {
    if (this.websocket) {
      this.websocket.close();
    }

    const wsUrl = `ws://localhost:8000/ws/${agentId}`;
    this.websocket = new WebSocket(wsUrl);

    this.websocket.onopen = () => {
      console.log('WebSocket connected for image queue notifications');
    };

    this.websocket.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        this.handleWebSocketMessage(data);
      } catch (error) {
        console.error('Error parsing WebSocket message:', error);
      }
    };

    this.websocket.onclose = () => {
      console.log('WebSocket disconnected');
      // Attempt to reconnect after a delay
      setTimeout(() => {
        if (!this.websocket || this.websocket.readyState === WebSocket.CLOSED) {
          this.connectWebSocket(agentId);
        }
      }, 5000);
    };

    this.websocket.onerror = (error) => {
      console.error('WebSocket error:', error);
    };
  }

  /**
   * Disconnect WebSocket
   */
  disconnectWebSocket(): void {
    if (this.websocket) {
      this.websocket.close();
      this.websocket = null;
    }
  }

  /**
   * Add event listener for queue events
   */
  addEventListener(event: string, callback: (data: any) => void): void {
    if (!this.eventListeners.has(event)) {
      this.eventListeners.set(event, []);
    }
    this.eventListeners.get(event)!.push(callback);
  }

  /**
   * Remove event listener
   */
  removeEventListener(event: string, callback: (data: any) => void): void {
    const listeners = this.eventListeners.get(event);
    if (listeners) {
      const index = listeners.indexOf(callback);
      if (index > -1) {
        listeners.splice(index, 1);
      }
    }
  }

  /**
   * Handle WebSocket messages
   */
  private handleWebSocketMessage(data: any): void {
    const { type } = data;

    switch (type) {
      case 'image_queued':
        this.emit('image_queued', data);
        break;
      
      case 'image_progress':
        this.emit('image_progress', data);
        break;
      
      case 'image_completed':
        this.emit('image_completed', data);
        break;
      
      case 'image_failed':
        this.emit('image_failed', data);
        break;
      
      default:
        // Handle other message types if needed
        break;
    }
  }

  /**
   * Emit event to listeners
   */
  private emit(event: string, data: any): void {
    const listeners = this.eventListeners.get(event);
    if (listeners) {
      listeners.forEach(callback => {
        try {
          callback(data);
        } catch (error) {
          console.error(`Error in event listener for ${event}:`, error);
        }
      });
    }
  }

  /**
   * Request image generation through WebSocket (for chat integration)
   */
  requestImageThroughWebSocket(request: Omit<ImageGenerationRequest, 'agent_id'>): void {
    if (!this.websocket || this.websocket.readyState !== WebSocket.OPEN) {
      throw new Error('WebSocket not connected');
    }

    this.websocket.send(JSON.stringify({
      type: 'image_request',
      prompt: request.prompt,
      settings: {
        negative_prompt: request.negative_prompt,
        width: request.width || 768,
        height: request.height || 1024,
        steps: request.steps || 50,
        guidance_scale: request.guidance_scale || 7.5,
        seed: request.seed,
        nsfw: request.nsfw || false,
        style: request.style,
        quality: request.quality || 'standard',
        use_character_consistency: request.use_character_consistency !== false,
        lora_configs: request.lora_configs,
      },
    }));
  }
}

// Global instance
export const imageQueueService = new ImageQueueService();