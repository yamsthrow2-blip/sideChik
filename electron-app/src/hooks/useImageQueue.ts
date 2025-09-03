/**
 * React hook for using the image queue service
 * Provides easy integration with React components for async image generation
 */

import { useState, useEffect, useCallback, useRef } from 'react';
import { imageQueueService, ImageGenerationRequest, QueueStatus, QueueInfo } from '../services/imageQueueService';

export interface UseImageQueueOptions {
  agentId: string;
  autoConnect?: boolean;
}

export interface ImageQueueState {
  isConnected: boolean;
  queueInfo: QueueInfo | null;
  activeRequests: Map<string, QueueStatus>;
  isLoading: boolean;
  error: string | null;
}

export interface UseImageQueueReturn extends ImageQueueState {
  // Actions
  queueImage: (request: Omit<ImageGenerationRequest, 'agent_id'>) => Promise<string>;
  cancelRequest: (requestId: string) => Promise<boolean>;
  getRequestStatus: (requestId: string) => Promise<QueueStatus | null>;
  refreshQueueInfo: () => Promise<void>;
  
  // WebSocket actions
  connect: () => void;
  disconnect: () => void;
  requestImageThroughChat: (request: Omit<ImageGenerationRequest, 'agent_id'>) => void;
  
  // Event handlers
  onImageQueued: (callback: (data: any) => void) => void;
  onImageProgress: (callback: (data: any) => void) => void;
  onImageCompleted: (callback: (data: any) => void) => void;
  onImageFailed: (callback: (data: any) => void) => void;
}

export function useImageQueue({ agentId, autoConnect = true }: UseImageQueueOptions): UseImageQueueReturn {
  const [state, setState] = useState<ImageQueueState>({
    isConnected: false,
    queueInfo: null,
    activeRequests: new Map(),
    isLoading: false,
    error: null,
  });

  const callbacksRef = useRef<{
    onImageQueued?: (data: any) => void;
    onImageProgress?: (data: any) => void;
    onImageCompleted?: (data: any) => void;
    onImageFailed?: (data: any) => void;
  }>({});

  // Queue an image generation request
  const queueImage = useCallback(async (request: Omit<ImageGenerationRequest, 'agent_id'>): Promise<string> => {
    setState(prev => ({ ...prev, isLoading: true, error: null }));

    try {
      const requestId = await imageQueueService.queueImageGeneration({
        ...request,
        agent_id: agentId,
      });

      // Add to active requests
      setState(prev => ({
        ...prev,
        activeRequests: new Map(prev.activeRequests).set(requestId, {
          request_id: requestId,
          status: 'queued',
          progress: 0,
          created_at: new Date().toISOString(),
          retry_count: 0,
        }),
        isLoading: false,
      }));

      return requestId;
    } catch (error) {
      setState(prev => ({
        ...prev,
        error: error instanceof Error ? error.message : 'Failed to queue image',
        isLoading: false,
      }));
      throw error;
    }
  }, [agentId]);

  // Cancel a request
  const cancelRequest = useCallback(async (requestId: string): Promise<boolean> => {
    try {
      const success = await imageQueueService.cancelRequest(requestId);
      
      if (success) {
        setState(prev => {
          const newRequests = new Map(prev.activeRequests);
          const request = newRequests.get(requestId);
          if (request) {
            newRequests.set(requestId, { ...request, status: 'cancelled' });
          }
          return { ...prev, activeRequests: newRequests };
        });
      }

      return success;
    } catch (error) {
      console.error('Error cancelling request:', error);
      return false;
    }
  }, []);

  // Get request status
  const getRequestStatus = useCallback(async (requestId: string): Promise<QueueStatus | null> => {
    try {
      const status = await imageQueueService.getRequestStatus(requestId);
      
      if (status) {
        setState(prev => ({
          ...prev,
          activeRequests: new Map(prev.activeRequests).set(requestId, status),
        }));
      }

      return status;
    } catch (error) {
      console.error('Error getting request status:', error);
      return null;
    }
  }, []);

  // Refresh queue info
  const refreshQueueInfo = useCallback(async (): Promise<void> => {
    try {
      const queueInfo = await imageQueueService.getQueueInfo();
      setState(prev => ({ ...prev, queueInfo }));
    } catch (error) {
      console.error('Error refreshing queue info:', error);
    }
  }, []);

  // Connect to WebSocket
  const connect = useCallback(() => {
    imageQueueService.connectWebSocket(agentId);
    setState(prev => ({ ...prev, isConnected: true }));
  }, [agentId]);

  // Disconnect from WebSocket
  const disconnect = useCallback(() => {
    imageQueueService.disconnectWebSocket();
    setState(prev => ({ ...prev, isConnected: false }));
  }, []);

  // Request image through chat (WebSocket)
  const requestImageThroughChat = useCallback((request: Omit<ImageGenerationRequest, 'agent_id'>) => {
    try {
      imageQueueService.requestImageThroughWebSocket(request);
    } catch (error) {
      setState(prev => ({
        ...prev,
        error: error instanceof Error ? error.message : 'Failed to request image through chat',
      }));
    }
  }, []);

  // Event handler setters
  const onImageQueued = useCallback((callback: (data: any) => void) => {
    callbacksRef.current.onImageQueued = callback;
  }, []);

  const onImageProgress = useCallback((callback: (data: any) => void) => {
    callbacksRef.current.onImageProgress = callback;
  }, []);

  const onImageCompleted = useCallback((callback: (data: any) => void) => {
    callbacksRef.current.onImageCompleted = callback;
  }, []);

  const onImageFailed = useCallback((callback: (data: any) => void) => {
    callbacksRef.current.onImageFailed = callback;
  }, []);

  // Setup WebSocket event listeners
  useEffect(() => {
    const handleImageQueued = (data: any) => {
      setState(prev => {
        const newRequests = new Map(prev.activeRequests);
        newRequests.set(data.request_id, {
          request_id: data.request_id,
          status: 'queued',
          progress: 0,
          created_at: data.timestamp,
          retry_count: 0,
          queue_position: data.queue_position,
        });
        return { ...prev, activeRequests: newRequests };
      });

      if (callbacksRef.current.onImageQueued) {
        callbacksRef.current.onImageQueued(data);
      }
    };

    const handleImageProgress = (data: any) => {
      setState(prev => {
        const newRequests = new Map(prev.activeRequests);
        const request = newRequests.get(data.request_id);
        if (request) {
          newRequests.set(data.request_id, {
            ...request,
            status: 'processing',
            progress: data.progress,
          });
        }
        return { ...prev, activeRequests: newRequests };
      });

      if (callbacksRef.current.onImageProgress) {
        callbacksRef.current.onImageProgress(data);
      }
    };

    const handleImageCompleted = (data: any) => {
      setState(prev => {
        const newRequests = new Map(prev.activeRequests);
        const request = newRequests.get(data.request_id);
        if (request) {
          newRequests.set(data.request_id, {
            ...request,
            status: 'completed',
            progress: 1.0,
            completed_at: data.timestamp,
            result: {
              image_id: data.image_id,
              image_data: data.image_data,
              file_path: data.file_path,
              processing_time: data.processing_time,
            },
          });
        }
        return { ...prev, activeRequests: newRequests };
      });

      if (callbacksRef.current.onImageCompleted) {
        callbacksRef.current.onImageCompleted(data);
      }
    };

    const handleImageFailed = (data: any) => {
      setState(prev => {
        const newRequests = new Map(prev.activeRequests);
        const request = newRequests.get(data.request_id);
        if (request) {
          newRequests.set(data.request_id, {
            ...request,
            status: 'failed',
            completed_at: data.timestamp,
            error: data.error,
          });
        }
        return { ...prev, activeRequests: newRequests };
      });

      if (callbacksRef.current.onImageFailed) {
        callbacksRef.current.onImageFailed(data);
      }
    };

    // Add event listeners
    imageQueueService.addEventListener('image_queued', handleImageQueued);
    imageQueueService.addEventListener('image_progress', handleImageProgress);
    imageQueueService.addEventListener('image_completed', handleImageCompleted);
    imageQueueService.addEventListener('image_failed', handleImageFailed);

    // Cleanup
    return () => {
      imageQueueService.removeEventListener('image_queued', handleImageQueued);
      imageQueueService.removeEventListener('image_progress', handleImageProgress);
      imageQueueService.removeEventListener('image_completed', handleImageCompleted);
      imageQueueService.removeEventListener('image_failed', handleImageFailed);
    };
  }, []);

  // Auto-connect on mount
  useEffect(() => {
    if (autoConnect) {
      connect();
    }

    // Initial queue info fetch
    refreshQueueInfo();

    // Cleanup on unmount
    return () => {
      if (autoConnect) {
        disconnect();
      }
    };
  }, [autoConnect, connect, disconnect, refreshQueueInfo]);

  // Periodic queue info refresh
  useEffect(() => {
    const interval = setInterval(() => {
      refreshQueueInfo();
    }, 30000); // Refresh every 30 seconds

    return () => clearInterval(interval);
  }, [refreshQueueInfo]);

  return {
    ...state,
    queueImage,
    cancelRequest,
    getRequestStatus,
    refreshQueueInfo,
    connect,
    disconnect,
    requestImageThroughChat,
    onImageQueued,
    onImageProgress,
    onImageCompleted,
    onImageFailed,
  };
}