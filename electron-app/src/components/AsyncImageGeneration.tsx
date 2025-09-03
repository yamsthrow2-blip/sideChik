/**
 * Async Image Generation Component
 * Demonstrates integration of the image queue system with chat interface
 */

import React, { useState, useEffect } from 'react';
import { useImageQueue } from '../hooks/useImageQueue';

interface AsyncImageGenerationProps {
  agentId: string;
  onImageGenerated?: (imageData: string, imageId: string) => void;
}

interface GeneratingImage {
  requestId: string;
  prompt: string;
  progress: number;
  status: string;
  error?: string;
}

export const AsyncImageGeneration: React.FC<AsyncImageGenerationProps> = ({
  agentId,
  onImageGenerated,
}) => {
  const [prompt, setPrompt] = useState('');
  const [generatingImages, setGeneratingImages] = useState<Map<string, GeneratingImage>>(new Map());
  const [showQueue, setShowQueue] = useState(false);

  const imageQueue = useImageQueue({ agentId });

  // Handle image generation events
  useEffect(() => {
    imageQueue.onImageQueued((data) => {
      console.log('Image queued:', data);
      // The hook already updates activeRequests, so we don't need to do anything here
    });

    imageQueue.onImageProgress((data) => {
      console.log('Image progress:', data);
      setGeneratingImages(prev => {
        const updated = new Map(prev);
        const existing = updated.get(data.request_id);
        if (existing) {
          updated.set(data.request_id, {
            ...existing,
            progress: data.progress,
            status: 'processing',
          });
        }
        return updated;
      });
    });

    imageQueue.onImageCompleted((data) => {
      console.log('Image completed:', data);
      
      // Remove from generating images
      setGeneratingImages(prev => {
        const updated = new Map(prev);
        updated.delete(data.request_id);
        return updated;
      });

      // Notify parent component
      if (onImageGenerated && data.image_data) {
        onImageGenerated(data.image_data, data.image_id);
      }

      // Show success notification
      showNotification('Image generated successfully!', 'success');
    });

    imageQueue.onImageFailed((data) => {
      console.log('Image failed:', data);
      
      setGeneratingImages(prev => {
        const updated = new Map(prev);
        const existing = updated.get(data.request_id);
        if (existing) {
          updated.set(data.request_id, {
            ...existing,
            status: 'failed',
            error: data.error,
          });
        }
        return updated;
      });

      // Show error notification
      showNotification(`Image generation failed: ${data.error}`, 'error');
    });
  }, [imageQueue, onImageGenerated]);

  const handleGenerateImage = async () => {
    if (!prompt.trim()) {
      showNotification('Please enter a prompt', 'warning');
      return;
    }

    try {
      const requestId = await imageQueue.queueImage({
        prompt: prompt.trim(),
        quality: 'standard',
        width: 768,
        height: 1024,
        steps: 50,
        use_character_consistency: true,
      });

      // Add to local tracking
      setGeneratingImages(prev => new Map(prev).set(requestId, {
        requestId,
        prompt: prompt.trim(),
        progress: 0,
        status: 'queued',
      }));

      // Clear prompt
      setPrompt('');

      showNotification('Image generation queued!', 'info');
    } catch (error) {
      console.error('Failed to queue image:', error);
      showNotification('Failed to queue image generation', 'error');
    }
  };

  const handleGenerateImageThroughChat = () => {
    if (!prompt.trim()) {
      showNotification('Please enter a prompt', 'warning');
      return;
    }

    try {
      imageQueue.requestImageThroughChat({
        prompt: prompt.trim(),
        quality: 'standard',
        width: 768,
        height: 1024,
        steps: 50,
        use_character_consistency: true,
      });

      setPrompt('');
      showNotification('Image request sent through chat!', 'info');
    } catch (error) {
      console.error('Failed to request image through chat:', error);
      showNotification('Failed to request image through chat', 'error');
    }
  };

  const handleCancelImage = async (requestId: string) => {
    try {
      const success = await imageQueue.cancelRequest(requestId);
      if (success) {
        setGeneratingImages(prev => {
          const updated = new Map(prev);
          updated.delete(requestId);
          return updated;
        });
        showNotification('Image generation cancelled', 'info');
      } else {
        showNotification('Failed to cancel image generation', 'error');
      }
    } catch (error) {
      console.error('Failed to cancel image:', error);
      showNotification('Failed to cancel image generation', 'error');
    }
  };

  const showNotification = (message: string, type: 'success' | 'error' | 'warning' | 'info') => {
    // In a real app, you'd use a proper notification system
    console.log(`[${type.toUpperCase()}] ${message}`);
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'queued': return '#fbbf24'; // yellow
      case 'processing': return '#3b82f6'; // blue
      case 'completed': return '#10b981'; // green
      case 'failed': return '#ef4444'; // red
      case 'cancelled': return '#6b7280'; // gray
      default: return '#6b7280';
    }
  };

  return (
    <div className="async-image-generation">
      <div className="generation-controls">
        <div className="prompt-input">
          <textarea
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="Enter image prompt..."
            rows={3}
            style={{
              width: '100%',
              padding: '8px',
              border: '1px solid #d1d5db',
              borderRadius: '4px',
              resize: 'vertical',
            }}
          />
        </div>
        
        <div className="action-buttons" style={{ marginTop: '8px', display: 'flex', gap: '8px' }}>
          <button
            onClick={handleGenerateImage}
            disabled={!prompt.trim() || imageQueue.isLoading}
            style={{
              padding: '8px 16px',
              backgroundColor: '#3b82f6',
              color: 'white',
              border: 'none',
              borderRadius: '4px',
              cursor: 'pointer',
              opacity: (!prompt.trim() || imageQueue.isLoading) ? 0.5 : 1,
            }}
          >
            Queue Image
          </button>
          
          <button
            onClick={handleGenerateImageThroughChat}
            disabled={!prompt.trim() || !imageQueue.isConnected}
            style={{
              padding: '8px 16px',
              backgroundColor: '#10b981',
              color: 'white',
              border: 'none',
              borderRadius: '4px',
              cursor: 'pointer',
              opacity: (!prompt.trim() || !imageQueue.isConnected) ? 0.5 : 1,
            }}
          >
            Request via Chat
          </button>
          
          <button
            onClick={() => setShowQueue(!showQueue)}
            style={{
              padding: '8px 16px',
              backgroundColor: '#6b7280',
              color: 'white',
              border: 'none',
              borderRadius: '4px',
              cursor: 'pointer',
            }}
          >
            {showQueue ? 'Hide Queue' : 'Show Queue'}
          </button>
        </div>
      </div>

      {/* Connection Status */}
      <div className="connection-status" style={{ marginTop: '16px', fontSize: '14px' }}>
        <span style={{ color: imageQueue.isConnected ? '#10b981' : '#ef4444' }}>
          ● {imageQueue.isConnected ? 'Connected' : 'Disconnected'}
        </span>
        {imageQueue.error && (
          <span style={{ color: '#ef4444', marginLeft: '16px' }}>
            Error: {imageQueue.error}
          </span>
        )}
      </div>

      {/* Queue Information */}
      {showQueue && imageQueue.queueInfo && (
        <div className="queue-info" style={{ marginTop: '16px', padding: '12px', backgroundColor: '#f3f4f6', borderRadius: '4px' }}>
          <h4 style={{ margin: '0 0 8px 0' }}>Queue Status</h4>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(120px, 1fr))', gap: '8px', fontSize: '14px' }}>
            <div>Queue: {imageQueue.queueInfo.queue_length}</div>
            <div>Processing: {imageQueue.queueInfo.processing_count}</div>
            <div>Completed: {imageQueue.queueInfo.completed_count}</div>
            <div>Failed: {imageQueue.queueInfo.failed_count}</div>
            <div>Workers: {imageQueue.queueInfo.workers_running ? 'Running' : 'Stopped'}</div>
            <div>Avg Time: {imageQueue.queueInfo.statistics.average_processing_time.toFixed(1)}s</div>
          </div>
        </div>
      )}

      {/* Generating Images */}
      {generatingImages.size > 0 && (
        <div className="generating-images" style={{ marginTop: '16px' }}>
          <h4 style={{ margin: '0 0 12px 0' }}>Generating Images</h4>
          {Array.from(generatingImages.values()).map((image) => (
            <div
              key={image.requestId}
              style={{
                padding: '12px',
                border: '1px solid #d1d5db',
                borderRadius: '4px',
                marginBottom: '8px',
                backgroundColor: 'white',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                <div style={{ flex: 1 }}>
                  <div style={{ fontWeight: 'bold', marginBottom: '4px' }}>
                    {image.prompt}
                  </div>
                  <div style={{ fontSize: '12px', color: '#6b7280' }}>
                    ID: {image.requestId.substring(0, 8)}...
                  </div>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <span
                    style={{
                      padding: '2px 8px',
                      borderRadius: '12px',
                      fontSize: '12px',
                      backgroundColor: getStatusColor(image.status),
                      color: 'white',
                    }}
                  >
                    {image.status}
                  </span>
                  {(image.status === 'queued' || image.status === 'processing') && (
                    <button
                      onClick={() => handleCancelImage(image.requestId)}
                      style={{
                        padding: '4px 8px',
                        fontSize: '12px',
                        backgroundColor: '#ef4444',
                        color: 'white',
                        border: 'none',
                        borderRadius: '4px',
                        cursor: 'pointer',
                      }}
                    >
                      Cancel
                    </button>
                  )}
                </div>
              </div>
              
              {image.status === 'processing' && (
                <div style={{ width: '100%', backgroundColor: '#e5e7eb', borderRadius: '4px', overflow: 'hidden' }}>
                  <div
                    style={{
                      width: `${image.progress * 100}%`,
                      height: '4px',
                      backgroundColor: '#3b82f6',
                      transition: 'width 0.3s ease',
                    }}
                  />
                </div>
              )}
              
              {image.error && (
                <div style={{ marginTop: '8px', padding: '8px', backgroundColor: '#fef2f2', color: '#dc2626', borderRadius: '4px', fontSize: '14px' }}>
                  Error: {image.error}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Active Requests from Hook */}
      {imageQueue.activeRequests.size > 0 && (
        <div className="active-requests" style={{ marginTop: '16px' }}>
          <h4 style={{ margin: '0 0 12px 0' }}>Active Requests ({imageQueue.activeRequests.size})</h4>
          <div style={{ fontSize: '14px', color: '#6b7280' }}>
            {Array.from(imageQueue.activeRequests.entries()).map(([requestId, status]) => (
              <div key={requestId} style={{ marginBottom: '4px' }}>
                {requestId.substring(0, 8)}... - {status.status} ({Math.round(status.progress * 100)}%)
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default AsyncImageGeneration;