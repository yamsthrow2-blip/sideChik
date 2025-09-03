import React, { useState, useEffect, useRef, useCallback } from 'react'
import { AgentProfile } from '../types/agent'
import { Message, Conversation, MessageType } from '../types/conversation'
import { AvatarDisplay } from './AvatarDisplay'
import VoiceControls from './VoiceControls'
import ImageGenerationPanel from './ImageGenerationPanel'
import RelationshipDynamics from './RelationshipDynamics'
import electronService from '../services/electronService'
import { useImageQueue } from '../hooks/useImageQueue'
import './ChatInterface.css'

interface ChatInterfaceProps {
  agent: AgentProfile
  onAgentChange?: (agent: AgentProfile) => void
}

export const ChatInterface: React.FC<ChatInterfaceProps> = ({
  agent,
  onAgentChange
}) => {
  const [messages, setMessages] = useState<Message[]>([])
  const [inputMessage, setInputMessage] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [isTyping, setIsTyping] = useState(false)
  const [currentConversation, setCurrentConversation] = useState<Conversation | null>(null)
  const [avatarVisible, setAvatarVisible] = useState(true)
  const [isVoiceMode, setIsVoiceMode] = useState(false)
  const [isRecording, setIsRecording] = useState(false)
  const [showVoiceControls, setShowVoiceControls] = useState(false)
  const [showImageGeneration, setShowImageGeneration] = useState(false)
  const [showRelationshipDynamics, setShowRelationshipDynamics] = useState(false)
  const [pendingImageRequests, setPendingImageRequests] = useState<Map<string, { prompt: string; timestamp: Date }>>(new Map())
  
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)
  const websocketRef = useRef<WebSocket | null>(null)

  // Initialize image queue hook
  const imageQueue = useImageQueue({ agentId: agent.id, autoConnect: true })

  // Auto-scroll to bottom when new messages arrive
  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [])

  useEffect(() => {
    scrollToBottom()
  }, [messages, scrollToBottom])

  // Load conversation history on agent change
  useEffect(() => {
    if (agent) {
      loadConversationHistory()
      initializeWebSocket()
    }

    return () => {
      if (websocketRef.current) {
        websocketRef.current.close()
      }
    }
  }, [agent])

  // Setup image queue event handlers
  useEffect(() => {
    // Handle image queued
    imageQueue.onImageQueued((data) => {
      console.log('Image queued:', data)
      
      // Add loading message to chat
      const loadingMessage: Message = {
        id: `loading-${data.request_id}`,
        conversationId: currentConversation?.id || '',
        type: 'system',
        sender: 'system',
        content: `🎨 Generating image: "${data.prompt || 'Custom image'}"...`,
        timestamp: new Date(),
        edited: false,
        importance: 30,
        emotionalWeight: 0,
        metadata: {
          imageGenerationStatus: 'queued',
          imageRequestId: data.request_id,
          imagePrompt: data.prompt,
          queuePosition: data.queue_position
        }
      }
      setMessages(prev => [...prev, loadingMessage])
    })

    // Handle image progress
    imageQueue.onImageProgress((data) => {
      console.log('Image progress:', data)
      
      // Update loading message with progress
      setMessages(prev => prev.map(msg => {
        if (msg.metadata?.imageRequestId === data.request_id) {
          return {
            ...msg,
            content: `🎨 Generating image: "${data.prompt || msg.metadata.imagePrompt || 'Custom image'}" (${Math.round(data.progress * 100)}%)...`,
            metadata: {
              ...msg.metadata,
              imageGenerationStatus: 'processing',
              imageProgress: data.progress
            }
          }
        }
        return msg
      }))
    })

    // Handle image completed
    imageQueue.onImageCompleted((data) => {
      console.log('Image completed:', data)
      
      // Remove loading message and add completed image message
      setMessages(prev => {
        const filtered = prev.filter(msg => msg.metadata?.imageRequestId !== data.request_id)
        
        const imageMessage: Message = {
          id: crypto.randomUUID(),
          conversationId: currentConversation?.id || '',
          type: 'image',
          sender: 'agent',
          content: data.caption || `Here's the image you requested!`,
          timestamp: new Date(),
          edited: false,
          importance: 70,
          emotionalWeight: 0,
          metadata: {
            imageData: data.image_data,
            imagePrompt: data.prompt,
            imageSettings: {
              prompt: data.prompt,
              width: data.width || 768,
              height: data.height || 1024,
              steps: data.steps || 50,
              guidanceScale: data.guidance_scale || 7.5,
              seed: data.seed,
              sampler: data.sampler || 'DPM++ 2M Karras',
              model: data.model || 'default',
              nsfw: data.nsfw || false,
              style: data.style,
              quality: data.quality || 'standard'
            },
            generationTime: data.processing_time,
            imageRequestId: data.request_id
          }
        }
        
        return [...filtered, imageMessage]
      })

      // Remove from pending requests
      setPendingImageRequests(prev => {
        const updated = new Map(prev)
        updated.delete(data.request_id)
        return updated
      })
    })

    // Handle image failed
    imageQueue.onImageFailed((data) => {
      console.log('Image failed:', data)
      
      // Replace loading message with error message
      setMessages(prev => prev.map(msg => {
        if (msg.metadata?.imageRequestId === data.request_id) {
          return {
            ...msg,
            type: 'system',
            content: `❌ Image generation failed: ${data.error || 'Unknown error'}`,
            metadata: {
              ...msg.metadata,
              imageGenerationStatus: 'failed',
              imageError: data.error
            }
          }
        }
        return msg
      }))

      // Remove from pending requests
      setPendingImageRequests(prev => {
        const updated = new Map(prev)
        updated.delete(data.request_id)
        return updated
      })
    })
  }, [imageQueue, currentConversation?.id])

  const loadConversationHistory = async () => {
    try {
      const response = await electronService.get(`/api/conversations/${agent.id}`)
      if (response.success && response.data) {
        const conversation = response.data.conversation
        setCurrentConversation(conversation)
        setMessages(conversation.messages || [])
      }
    } catch (error) {
      console.error('Failed to load conversation history:', error)
    }
  }

  const initializeWebSocket = () => {
    try {
      const wsUrl = `ws://localhost:8000/ws/${agent.id}`
      websocketRef.current = new WebSocket(wsUrl)

      websocketRef.current.onopen = () => {
        console.log('WebSocket connected')
      }

      websocketRef.current.onmessage = (event) => {
        const data = JSON.parse(event.data)
        handleWebSocketMessage(data)
      }

      websocketRef.current.onclose = () => {
        console.log('WebSocket disconnected')
        // Attempt to reconnect after 3 seconds
        setTimeout(() => {
          if (agent) {
            initializeWebSocket()
          }
        }, 3000)
      }

      websocketRef.current.onerror = (error) => {
        console.error('WebSocket error:', error)
      }
    } catch (error) {
      console.error('Failed to initialize WebSocket:', error)
    }
  }

  const handleWebSocketMessage = (data: any) => {
    switch (data.type) {
      case 'typing_start':
        setIsTyping(true)
        break
      case 'typing_stop':
        setIsTyping(false)
        break
      case 'message':
        const newMessage: Message = {
          id: data.message_id || crypto.randomUUID(),
          conversationId: currentConversation?.id || '',
          type: 'text',
          sender: 'agent',
          content: data.content,
          timestamp: new Date(),
          edited: false,
          importance: data.importance || 50,
          emotionalWeight: data.emotional_weight || 0,
          metadata: data.metadata
        }
        setMessages(prev => [...prev, newMessage])
        setIsTyping(false)
        break
      case 'voice_response':
        handleVoiceResponse(data)
        break
      case 'image_generated':
        handleImageGenerated(data)
        break
      case 'image_queued':
        // Handle async image queued notification
        handleAsyncImageQueued(data)
        break
      case 'image_progress':
        // Handle async image progress notification
        handleAsyncImageProgress(data)
        break
      case 'image_completed':
        // Handle async image completion notification
        handleAsyncImageCompleted(data)
        break
      case 'image_failed':
        // Handle async image failure notification
        handleAsyncImageFailed(data)
        break
      case 'error':
        console.error('WebSocket error:', data.message)
        setIsLoading(false)
        setIsTyping(false)
        break
    }
  }

  const handleVoiceResponse = (data: any) => {
    const voiceMessage: Message = {
      id: crypto.randomUUID(),
      conversationId: currentConversation?.id || '',
      type: 'voice',
      sender: 'agent',
      content: data.text,
      timestamp: new Date(),
      edited: false,
      importance: 50,
      emotionalWeight: 0,
      metadata: {
        voiceData: data.audio,
        voiceDuration: data.duration,
        voiceTranscript: data.text
      }
    }
    setMessages(prev => [...prev, voiceMessage])
    
    // Play the audio
    if (data.audio) {
      playAudioResponse(data.audio)
    }
  }

  const handleImageGenerated = (data: any) => {
    const imageMessage: Message = {
      id: crypto.randomUUID(),
      conversationId: currentConversation?.id || '',
      type: 'image',
      sender: 'agent',
      content: data.caption || 'Generated image',
      timestamp: new Date(),
      edited: false,
      importance: 70,
      emotionalWeight: 0,
      metadata: {
        imageData: data.image_data,
        imagePrompt: data.prompt,
        imageSettings: data.settings
      }
    }
    setMessages(prev => [...prev, imageMessage])
  }

  const handleAsyncImageQueued = (data: any) => {
    // Add pending request tracking
    setPendingImageRequests(prev => new Map(prev).set(data.request_id, {
      prompt: data.prompt,
      timestamp: new Date()
    }))

    // Add loading message to chat
    const loadingMessage: Message = {
      id: `loading-${data.request_id}`,
      conversationId: currentConversation?.id || '',
      type: 'system',
      sender: 'system',
      content: `🎨 Your image is being prepared: "${data.prompt}"... (Position ${data.queue_position || 'unknown'} in queue)`,
      timestamp: new Date(),
      edited: false,
      importance: 30,
      emotionalWeight: 0,
      metadata: {
        imageGenerationStatus: 'queued',
        imageRequestId: data.request_id,
        imagePrompt: data.prompt,
        queuePosition: data.queue_position
      }
    }
    setMessages(prev => [...prev, loadingMessage])
  }

  const handleAsyncImageProgress = (data: any) => {
    // Update loading message with progress
    setMessages(prev => prev.map(msg => {
      if (msg.metadata?.imageRequestId === data.request_id) {
        return {
          ...msg,
          content: `🎨 Creating your image: "${data.prompt || msg.metadata.imagePrompt}" (${Math.round(data.progress * 100)}%)...`,
          metadata: {
            ...msg.metadata,
            imageGenerationStatus: 'processing',
            imageProgress: data.progress
          }
        }
      }
      return msg
    }))
  }

  const handleAsyncImageCompleted = (data: any) => {
    // Remove loading message and add completed image message
    setMessages(prev => {
      const filtered = prev.filter(msg => msg.metadata?.imageRequestId !== data.request_id)
      
      const imageMessage: Message = {
        id: crypto.randomUUID(),
        conversationId: currentConversation?.id || '',
        type: 'image',
        sender: 'agent',
        content: data.caption || `Here's your image! I hope you like it! 💕`,
        timestamp: new Date(),
        edited: false,
        importance: 70,
        emotionalWeight: 0,
        metadata: {
          imageData: data.image_data,
          imagePrompt: data.prompt,
          imageSettings: {
            prompt: data.prompt,
            width: data.width || 768,
            height: data.height || 1024,
            steps: data.steps || 50,
            guidanceScale: data.guidance_scale || 7.5,
            seed: data.seed,
            sampler: data.sampler || 'DPM++ 2M Karras',
            model: data.model || 'default',
            nsfw: data.nsfw || false,
            style: data.style,
            quality: data.quality || 'standard'
          },
          generationTime: data.processing_time,
          imageRequestId: data.request_id
        }
      }
      
      return [...filtered, imageMessage]
    })

    // Remove from pending requests
    setPendingImageRequests(prev => {
      const updated = new Map(prev)
      updated.delete(data.request_id)
      return updated
    })
  }

  const handleAsyncImageFailed = (data: any) => {
    // Replace loading message with error message
    setMessages(prev => prev.map(msg => {
      if (msg.metadata?.imageRequestId === data.request_id) {
        return {
          ...msg,
          type: 'system',
          content: `❌ Sorry, I couldn't generate that image: ${data.error || 'Unknown error'}. Would you like me to try again?`,
          metadata: {
            ...msg.metadata,
            imageGenerationStatus: 'failed',
            imageError: data.error
          }
        }
      }
      return msg
    }))

    // Remove from pending requests
    setPendingImageRequests(prev => {
      const updated = new Map(prev)
      updated.delete(data.request_id)
      return updated
    })
  }

  const playAudioResponse = (audioData: string) => {
    try {
      const audio = new Audio(`data:audio/wav;base64,${audioData}`)
      audio.play()
    } catch (error) {
      console.error('Failed to play audio:', error)
    }
  }

  const sendMessage = async () => {
    if (!inputMessage.trim() || isLoading) return

    const userMessage: Message = {
      id: crypto.randomUUID(),
      conversationId: currentConversation?.id || '',
      type: 'text',
      sender: 'user',
      content: inputMessage.trim(),
      timestamp: new Date(),
      edited: false,
      importance: 50,
      emotionalWeight: 0
    }

    setMessages(prev => [...prev, userMessage])
    const messageContent = inputMessage.trim()
    setInputMessage('')
    setIsLoading(true)

    // Check if the message is requesting image generation
    const imageRequestPatterns = [
      /(?:generate|create|make|show|draw|paint|produce)\s+(?:an?\s+)?(?:image|picture|photo|selfie|pic)/i,
      /(?:can you|could you|please)\s+(?:generate|create|make|show|draw|paint|produce)/i,
      /(?:i want|i'd like|i would like)\s+(?:to see\s+)?(?:an?\s+)?(?:image|picture|photo|selfie|pic)/i,
      /(?:show me|let me see)\s+(?:an?\s+)?(?:image|picture|photo|selfie|pic)/i,
      /(?:draw|paint)\s+(?:something|anything|me|a)/i,
      /(?:generate|create|make|show|draw|paint|produce).*(?:for me|something)/i
    ]

    const isImageRequest = imageRequestPatterns.some(pattern => pattern.test(messageContent))

    if (isImageRequest) {
      // Extract prompt from the message or use a default
      let imagePrompt = messageContent
      
      // Clean up the prompt by removing request words
      imagePrompt = imagePrompt.replace(/(?:generate|create|make|show|draw|paint|produce|can you|could you|please|i want|i'd like|i would like|to see|show me|let me see)\s*/gi, '')
      imagePrompt = imagePrompt.replace(/(?:an?\s+)?(?:image|picture|photo|selfie|pic)\s*(?:of)?/gi, '')
      imagePrompt = imagePrompt.trim()
      
      // If no specific prompt, use a default
      if (!imagePrompt || imagePrompt.length < 3) {
        imagePrompt = `A beautiful selfie of ${agent.name}`
      } else {
        imagePrompt = `${imagePrompt} featuring ${agent.name}`
      }

      // Request image through async system
      try {
        if (imageQueue.isConnected) {
          imageQueue.requestImageThroughChat({
            prompt: imagePrompt,
            quality: 'standard',
            width: 768,
            height: 1024,
            steps: 50,
            use_character_consistency: true,
            nsfw: false
          })
        } else {
          await requestImage(imagePrompt)
        }
      } catch (error) {
        console.error('Error requesting image:', error)
      }
    }

    try {
      if (websocketRef.current && websocketRef.current.readyState === WebSocket.OPEN) {
        // Send via WebSocket for real-time response
        websocketRef.current.send(JSON.stringify({
          type: 'chat_message',
          content: messageContent,
          agent_id: agent.id,
          conversation_id: currentConversation?.id,
          voice_mode: isVoiceMode
        }))
      } else {
        // Fallback to HTTP API
        const response = await electronService.post('/api/chat', {
          agent_id: agent.id,
          message: messageContent,
          conversation_id: currentConversation?.id,
          voice_mode: isVoiceMode
        })

        if (response.success && response.data) {
          const assistantMessage: Message = {
            id: crypto.randomUUID(),
            conversationId: currentConversation?.id || '',
            type: 'text',
            sender: 'agent',
            content: response.data.response,
            timestamp: new Date(),
            edited: false,
            importance: response.data.importance || 50,
            emotionalWeight: response.data.emotional_weight || 0,
            metadata: response.data.metadata
          }
          setMessages(prev => [...prev, assistantMessage])
        } else {
          throw new Error(response.data?.message || 'Failed to send message')
        }
      }
    } catch (error) {
      console.error('Error sending message:', error)
      const errorMessage: Message = {
        id: crypto.randomUUID(),
        conversationId: currentConversation?.id || '',
        type: 'system',
        sender: 'system',
        content: 'Sorry, I encountered an error. Please try again.',
        timestamp: new Date(),
        edited: false,
        importance: 0,
        emotionalWeight: 0
      }
      setMessages(prev => [...prev, errorMessage])
    } finally {
      setIsLoading(false)
    }
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      sendMessage()
    }
  }

  const handleVoiceInput = async (audioData: string) => {
    if (!audioData) return

    try {
      setIsLoading(true)
      
      // Send voice data to backend for processing
      if (websocketRef.current && websocketRef.current.readyState === WebSocket.OPEN) {
        websocketRef.current.send(JSON.stringify({
          type: 'voice_input',
          audio_data: audioData,
          agent_id: agent.id,
          conversation_id: currentConversation?.id
        }))
      } else {
        // Fallback to HTTP API
        const response = await electronService.post('/api/voice/process', {
          agent_id: agent.id,
          audio_data: audioData,
          conversation_id: currentConversation?.id
        })

        if (response.success && response.data) {
          // Add transcribed message to chat
          const userMessage: Message = {
            id: crypto.randomUUID(),
            conversationId: currentConversation?.id || '',
            type: 'voice',
            sender: 'user',
            content: response.data.transcript,
            timestamp: new Date(),
            edited: false,
            importance: 50,
            emotionalWeight: 0,
            metadata: {
              voiceData: audioData,
              voiceTranscript: response.data.transcript
            }
          }
          setMessages(prev => [...prev, userMessage])

          // Process AI response
          if (response.data.ai_response) {
            const assistantMessage: Message = {
              id: crypto.randomUUID(),
              conversationId: currentConversation?.id || '',
              type: 'voice',
              sender: 'agent',
              content: response.data.ai_response.text,
              timestamp: new Date(),
              edited: false,
              importance: response.data.ai_response.importance || 50,
              emotionalWeight: response.data.ai_response.emotional_weight || 0,
              metadata: {
                voiceData: response.data.ai_response.audio,
                voiceTranscript: response.data.ai_response.text
              }
            }
            setMessages(prev => [...prev, assistantMessage])
          }
        }
      }
    } catch (error) {
      console.error('Error processing voice input:', error)
      const errorMessage: Message = {
        id: crypto.randomUUID(),
        conversationId: currentConversation?.id || '',
        type: 'system',
        sender: 'system',
        content: 'Sorry, I had trouble processing your voice input. Please try again.',
        timestamp: new Date(),
        edited: false,
        importance: 0,
        emotionalWeight: 0
      }
      setMessages(prev => [...prev, errorMessage])
    } finally {
      setIsLoading(false)
    }
  }

  const handleVoiceOutput = async (audioData: string) => {
    // This is called when voice output is played
    console.log('Voice output played')
  }

  const requestImage = async (prompt?: string) => {
    if (isLoading) return

    const imagePrompt = prompt || `Generate a selfie of ${agent.name}`

    try {
      // Use the async image queue system
      if (imageQueue.isConnected) {
        // Request through WebSocket for real-time updates
        imageQueue.requestImageThroughChat({
          prompt: imagePrompt,
          quality: 'standard',
          width: 768,
          height: 1024,
          steps: 50,
          use_character_consistency: true,
          nsfw: false // Can be made configurable based on agent settings
        })
      } else {
        // Fallback to direct queue API
        const requestId = await imageQueue.queueImage({
          prompt: imagePrompt,
          quality: 'standard',
          width: 768,
          height: 1024,
          steps: 50,
          use_character_consistency: true,
          nsfw: false
        })

        // Add to pending requests for tracking
        setPendingImageRequests(prev => new Map(prev).set(requestId, {
          prompt: imagePrompt,
          timestamp: new Date()
        }))

        // Add loading message manually since WebSocket events won't fire
        const loadingMessage: Message = {
          id: `loading-${requestId}`,
          conversationId: currentConversation?.id || '',
          type: 'system',
          sender: 'system',
          content: `🎨 Generating image: "${imagePrompt}"...`,
          timestamp: new Date(),
          edited: false,
          importance: 30,
          emotionalWeight: 0,
          metadata: {
            imageGenerationStatus: 'queued',
            imageRequestId: requestId,
            imagePrompt: imagePrompt
          }
        }
        setMessages(prev => [...prev, loadingMessage])
      }
    } catch (error) {
      console.error('Error requesting image:', error)
      
      // Add error message to chat
      const errorMessage: Message = {
        id: crypto.randomUUID(),
        conversationId: currentConversation?.id || '',
        type: 'system',
        sender: 'system',
        content: `❌ Sorry, I couldn't start generating that image. Please try again.`,
        timestamp: new Date(),
        edited: false,
        importance: 0,
        emotionalWeight: 0
      }
      setMessages(prev => [...prev, errorMessage])
    }
  }

  const formatMessage = (message: Message) => {
    switch (message.type) {
      case 'voice':
        return (
          <div className="voice-message">
            <div className="voice-content">{message.content}</div>
            {message.metadata?.voiceData && (
              <button 
                className="play-voice-btn"
                onClick={() => playAudioResponse(message.metadata!.voiceData!)}
              >
                🔊 Play Voice
              </button>
            )}
          </div>
        )
      case 'image':
        return (
          <div className="image-message">
            <div className="image-content">{message.content}</div>
            {message.metadata?.imageData && (
              <div className="image-container">
                <img 
                  src={`data:image/png;base64,${message.metadata.imageData}`}
                  alt="Generated image"
                  className="message-image"
                  loading="lazy"
                />
                {message.metadata.imagePrompt && (
                  <div className="image-prompt">
                    <small>Prompt: {message.metadata.imagePrompt}</small>
                  </div>
                )}
                {message.metadata.generationTime && (
                  <div className="image-metadata">
                    <small>Generated in {(message.metadata.generationTime / 1000).toFixed(1)}s</small>
                  </div>
                )}
              </div>
            )}
          </div>
        )
      case 'system':
        return (
          <div className="system-content">
            {message.content}
            {/* Show progress bar for image generation */}
            {message.metadata?.imageGenerationStatus === 'processing' && message.metadata?.imageProgress && (
              <div className="generation-progress">
                <div className="progress-bar">
                  <div 
                    className="progress-fill" 
                    style={{ width: `${message.metadata.imageProgress * 100}%` }}
                  />
                </div>
                <div className="progress-info">
                  <small>{Math.round(message.metadata.imageProgress * 100)}% complete</small>
                  {message.metadata?.imageRequestId && (
                    <button 
                      className="cancel-btn"
                      onClick={async () => {
                        try {
                          const success = await imageQueue.cancelRequest(message.metadata!.imageRequestId!);
                          if (success) {
                            // Update message to show cancellation
                            setMessages(prev => prev.map(msg => {
                              if (msg.metadata?.imageRequestId === message.metadata!.imageRequestId) {
                                return {
                                  ...msg,
                                  content: '❌ Image generation cancelled',
                                  metadata: {
                                    ...msg.metadata,
                                    imageGenerationStatus: 'cancelled'
                                  }
                                };
                              }
                              return msg;
                            }));
                          }
                        } catch (error) {
                          console.error('Failed to cancel image generation:', error);
                        }
                      }}
                      title="Cancel image generation"
                    >
                      ❌
                    </button>
                  )}
                </div>
              </div>
            )}
            {/* Show cancel option for queued generations */}
            {message.metadata?.imageGenerationStatus === 'queued' && message.metadata?.imageRequestId && (
              <div className="generation-queue-actions">
                <button 
                  className="cancel-btn"
                  onClick={async () => {
                    try {
                      const success = await imageQueue.cancelRequest(message.metadata!.imageRequestId!);
                      if (success) {
                        // Update message to show cancellation
                        setMessages(prev => prev.map(msg => {
                          if (msg.metadata?.imageRequestId === message.metadata!.imageRequestId) {
                            return {
                              ...msg,
                              content: '❌ Image generation cancelled',
                              metadata: {
                                ...msg.metadata,
                                imageGenerationStatus: 'cancelled'
                              }
                            };
                          }
                          return msg;
                        }));
                      }
                    } catch (error) {
                      console.error('Failed to cancel image generation:', error);
                    }
                  }}
                  title="Cancel queued image generation"
                >
                  ❌ Cancel
                </button>
              </div>
            )}
            {/* Show retry option for failed generations */}
            {message.metadata?.imageGenerationStatus === 'failed' && message.metadata?.imagePrompt && (
              <div className="generation-retry">
                <button 
                  className="retry-btn"
                  onClick={() => requestImage(message.metadata!.imagePrompt)}
                >
                  🔄 Try Again
                </button>
                <button 
                  className="retry-btn modify-btn"
                  onClick={() => {
                    const modifiedPrompt = prompt('Modify the prompt:', message.metadata!.imagePrompt);
                    if (modifiedPrompt && modifiedPrompt.trim()) {
                      requestImage(modifiedPrompt.trim());
                    }
                  }}
                >
                  ✏️ Modify & Retry
                </button>
              </div>
            )}
          </div>
        )
      default:
        return <div className="text-content">{message.content}</div>
    }
  }

  return (
    <div className="chat-interface">
      <div className="chat-header">
        <div className="agent-info">
          <div className="agent-avatar-small">
            <div className="avatar-placeholder">{agent.name[0]}</div>
          </div>
          <div className="agent-details">
            <h3>{agent.name}</h3>
            <p>{agent.personality?.primaryArchetype || 'Custom'} • Online</p>
          </div>
        </div>
        
        <div className="chat-controls">
          <button
            className={`control-btn ${avatarVisible ? 'active' : ''}`}
            onClick={() => setAvatarVisible(!avatarVisible)}
            title="Toggle Avatar Display"
          >
            👁️
          </button>
          <button
            className={`control-btn ${isVoiceMode ? 'active' : ''}`}
            onClick={() => setIsVoiceMode(!isVoiceMode)}
            title="Toggle Voice Mode"
          >
            🎤
          </button>
          <button
            className={`control-btn ${showVoiceControls ? 'active' : ''}`}
            onClick={() => setShowVoiceControls(!showVoiceControls)}
            title="Voice Settings"
          >
            ⚙️
          </button>
          <button
            className={`control-btn ${showImageGeneration ? 'active' : ''}`}
            onClick={() => setShowImageGeneration(!showImageGeneration)}
            title="Image Generation"
          >
            🎨
          </button>
          <button
            className={`control-btn ${showRelationshipDynamics ? 'active' : ''}`}
            onClick={() => setShowRelationshipDynamics(!showRelationshipDynamics)}
            title="Relationship Dynamics"
          >
            💕
          </button>
          <button
            className="control-btn"
            onClick={() => requestImage()}
            title="Request Selfie"
          >
            📸
          </button>
          {/* Image Queue Status Indicator */}
          {(pendingImageRequests.size > 0 || imageQueue.activeRequests.size > 0) && (
            <div className="queue-status-indicator" title={`${pendingImageRequests.size + imageQueue.activeRequests.size} images generating`}>
              <span className="queue-icon">🎨</span>
              <span className="queue-count">{pendingImageRequests.size + imageQueue.activeRequests.size}</span>
              {/* Show processing indicator if any images are actively processing */}
              {Array.from(imageQueue.activeRequests.values()).some(req => req.status === 'processing') && (
                <span className="processing-indicator">⚡</span>
              )}
            </div>
          )}
        </div>
      </div>

      <div className="chat-content">
        {avatarVisible && (
          <div className="avatar-panel">
            <AvatarDisplay 
              agent={agent}
              onImageGenerated={(imageData) => {
                // Handle avatar image updates
                console.log('Avatar image updated')
              }}
            />
          </div>
        )}

        <div className={`messages-panel ${!avatarVisible ? 'full-width' : ''}`}>
          {showVoiceControls && (
            <VoiceControls
              agentId={agent.id}
              onVoiceInput={handleVoiceInput}
              onVoiceOutput={handleVoiceOutput}
              isEnabled={true}
            />
          )}
          
          {showImageGeneration && (
            <ImageGenerationPanel
              agentId={agent.id}
              agentName={agent.name}
              appearance={agent.appearance}
              onImageGenerated={(imageUrl) => {
                // Add generated image to chat
                const imageMessage: Message = {
                  id: crypto.randomUUID(),
                  conversationId: currentConversation?.id || '',
                  type: 'image',
                  sender: 'agent',
                  content: 'Here\'s a new image I generated!',
                  timestamp: new Date(),
                  edited: false,
                  importance: 70,
                  emotionalWeight: 0,
                  metadata: {
                    imageData: imageUrl.split(',')[1], // Remove data:image/png;base64, prefix
                    imagePrompt: 'Generated image',
                    imageSettings: {
                      prompt: 'Generated image',
                      width: 512,
                      height: 512,
                      steps: 30,
                      guidanceScale: 7.5,
                      guidance: 7.5,
                      seed: -1,
                      sampler: 'DPM++ 2M Karras',
                      model: 'default',
                      nsfw: false,
                      style: 'realistic',
                      quality: 'high'
                    }
                  }
                }
                setMessages(prev => [...prev, imageMessage])
              }}
            />
          )}
          
          {showRelationshipDynamics && (
            <RelationshipDynamics
              agentId={agent.id}
              agentProfile={agent}
              onPersonalityUpdate={(updates) => {
                // Update agent profile with personality changes
                if (onAgentChange) {
                  onAgentChange({
                    ...agent,
                    ...updates
                  })
                }
              }}
            />
          )}
          
          <div className="messages-container">
            {messages.length === 0 && (
              <div className="welcome-message">
                <div className="welcome-avatar">
                  <div className="avatar-placeholder large">{agent.name[0]}</div>
                </div>
                <h3>Hi! I'm {agent.name}</h3>
                <p>I'm excited to chat with you! What would you like to talk about?</p>
                <div className="conversation-starters">
                  <button 
                    className="starter-btn"
                    onClick={() => setInputMessage("Tell me about yourself")}
                  >
                    Tell me about yourself
                  </button>
                  <button 
                    className="starter-btn"
                    onClick={() => setInputMessage("What are your interests?")}
                  >
                    What are your interests?
                  </button>
                  <button 
                    className="starter-btn"
                    onClick={() => requestImage("Show me what you look like")}
                  >
                    Show me what you look like
                  </button>
                </div>
              </div>
            )}

            {messages.map((message) => (
              <div key={message.id} className={`message ${message.sender} ${message.type}`}>
                <div className="message-avatar">
                  {message.sender === 'agent' ? (
                    <div className="avatar-placeholder">{agent.name[0]}</div>
                  ) : message.sender === 'user' ? (
                    <div className="avatar-placeholder user">You</div>
                  ) : (
                    <div className="avatar-placeholder system">⚙️</div>
                  )}
                </div>
                <div className="message-content">
                  <div className="message-body">
                    {formatMessage(message)}
                  </div>
                  <div className="message-timestamp">
                    {message.timestamp.toLocaleTimeString([], { 
                      hour: '2-digit', 
                      minute: '2-digit' 
                    })}
                  </div>
                </div>
              </div>
            ))}

            {isTyping && (
              <div className="message agent typing">
                <div className="message-avatar">
                  <div className="avatar-placeholder">{agent.name[0]}</div>
                </div>
                <div className="message-content">
                  <div className="typing-indicator">
                    <span></span>
                    <span></span>
                    <span></span>
                  </div>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          <div className="input-area">
            <div className="input-container">
              {isVoiceMode ? (
                <div className="voice-input">
                  <button
                    className={`voice-record-btn ${isRecording ? 'recording' : ''}`}
                    onClick={() => handleVoiceInput('')}
                    disabled={isLoading}
                  >
                    {isRecording ? '🔴' : '🎤'}
                  </button>
                  <span className="voice-status">
                    {isRecording ? 'Recording...' : 'Click to record'}
                  </span>
                  <button
                    className="voice-toggle-btn"
                    onClick={() => setIsVoiceMode(false)}
                  >
                    💬
                  </button>
                </div>
              ) : (
                <>
                  <textarea
                    ref={inputRef}
                    value={inputMessage}
                    onChange={(e) => setInputMessage(e.target.value)}
                    onKeyPress={handleKeyPress}
                    placeholder={`Message ${agent.name}...`}
                    disabled={isLoading}
                    rows={1}
                    className="message-input"
                  />
                  <div className="input-actions">
                    <button
                      className="action-btn"
                      onClick={() => setIsVoiceMode(true)}
                      title="Switch to Voice Mode"
                    >
                      🎤
                    </button>
                    <button
                      className="send-btn"
                      onClick={sendMessage}
                      disabled={!inputMessage.trim() || isLoading}
                    >
                      {isLoading ? '⏳' : '→'}
                    </button>
                  </div>
                </>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}