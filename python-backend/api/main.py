from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import uvicorn
import os
import sys
from pathlib import Path

# Add the parent directory to the path so we can import our modules
sys.path.append(str(Path(__file__).parent.parent))

from api.routes import chat, agents, models, images, voice, assistant, image_queue, performance, image_storage  # , memory
from api.websocket import WebSocketManager
from models.database import init_database
from services.error_handling_service import error_handler, ErrorCategory, ErrorSeverity
from services.websocket_integration_service import initialize_websocket_integration

class AIGirlfriendAPI:
    def __init__(self):
        self.app = FastAPI(
            title="AI Girlfriend Assistant API",
            description="Backend API for AI Girlfriend Assistant Desktop Application",
            version="1.0.0"
        )
        
        self.setup_middleware()
        self.setup_routes()
        self.setup_websocket()
        
        # Initialize database on startup
        init_database()
    
    def setup_middleware(self):
        """Setup CORS and other middleware"""
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],  # In production, specify exact origins
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        
        # Setup global exception handler
        self.setup_exception_handlers()
    
    def setup_exception_handlers(self):
        """Setup global exception handlers"""
        
        @self.app.exception_handler(Exception)
        async def global_exception_handler(request, exc):
            """Handle all unhandled exceptions"""
            
            # Determine error category based on the exception type and context
            category = ErrorCategory.API
            severity = ErrorSeverity.HIGH
            
            if "model" in str(exc).lower():
                category = ErrorCategory.MODEL_INFERENCE
            elif "database" in str(exc).lower() or "sqlite" in str(exc).lower():
                category = ErrorCategory.DATABASE
            elif "file" in str(exc).lower() or "path" in str(exc).lower():
                category = ErrorCategory.FILE_SYSTEM
            elif "network" in str(exc).lower() or "connection" in str(exc).lower():
                category = ErrorCategory.NETWORK
            
            # Handle the error
            error_result = await error_handler.handle_error(
                error=exc,
                category=category,
                context={
                    "endpoint": str(request.url),
                    "method": request.method,
                    "client": request.client.host if request.client else "unknown"
                },
                severity=severity,
                user_message="An unexpected error occurred. Please try again."
            )
            
            # Return appropriate HTTP response
            status_code = 500
            if category == ErrorCategory.DATABASE:
                status_code = 503
            elif category == ErrorCategory.NETWORK:
                status_code = 502
            
            return HTTPException(
                status_code=status_code,
                detail={
                    "error": error_result["message"],
                    "error_id": error_result["error_id"],
                    "recovery_attempted": error_result["recovery_attempted"],
                    "fallback_available": error_result["recovery_successful"]
                }
            )
    
    def setup_routes(self):
        """Setup API routes"""
        self.app.include_router(chat.router, prefix="/api/chat", tags=["chat"])
        self.app.include_router(agents.router, prefix="/api/agents", tags=["agents"])
        self.app.include_router(models.router, prefix="/api/models", tags=["models"])
        self.app.include_router(images.router, prefix="/api/images", tags=["images"])
        self.app.include_router(image_storage.router, prefix="/api", tags=["image-storage"])
        self.app.include_router(voice.router, prefix="/api/voice", tags=["voice"])
        self.app.include_router(assistant.router, prefix="/api/assistant", tags=["assistant"])
        self.app.include_router(image_queue.router, prefix="/api/image-queue", tags=["image-queue"])
        self.app.include_router(performance.router, prefix="/api", tags=["performance"])
        # self.app.include_router(memory.router, prefix="/api/memory", tags=["memory"])
        
        # Health check endpoint
        @self.app.get("/api/health")
        async def health_check():
            return {
                "status": "healthy",
                "message": "AI Girlfriend Assistant API is running",
                "version": "1.0.0"
            }
    
    def setup_websocket(self):
        """Setup WebSocket connections"""
        websocket_manager = WebSocketManager()
        
        # Initialize WebSocket integration with image queue
        initialize_websocket_integration(websocket_manager)
        
        @self.app.websocket("/ws/{agent_id}")
        async def websocket_endpoint(websocket: WebSocket, agent_id: str):
            await websocket_manager.connect(websocket, agent_id)
            try:
                while True:
                    data = await websocket.receive_json()
                    await websocket_manager.handle_message(agent_id, data)
            except WebSocketDisconnect:
                websocket_manager.disconnect(agent_id)

# Create the API instance
api = AIGirlfriendAPI()
app = api.app

if __name__ == "__main__":
    # For development
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8000,
        reload=False,
        log_level="info"
    )