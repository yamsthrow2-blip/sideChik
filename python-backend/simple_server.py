#!/usr/bin/env python3
"""
Simple test server without websockets
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import sys
from pathlib import Path

# Add the parent directory to the path so we can import our modules
sys.path.append(str(Path(__file__).parent))

from api.routes import agents, images, models
from models.database import init_database

app = FastAPI(
    title="AI Girlfriend Assistant API",
    description="Backend API for AI Girlfriend Assistant Desktop Application",
    version="1.0.0"
)

# Setup CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup routes
app.include_router(agents.router, prefix="/api/agents", tags=["agents"])
app.include_router(images.router, prefix="/api/images", tags=["images"])
app.include_router(models.router, prefix="/api/models", tags=["models"])

# Health check endpoint
@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "message": "AI Girlfriend Assistant API is running",
        "version": "1.0.0"
    }

# Initialize database
init_database()

if __name__ == "__main__":
    print("Starting simple AI Girlfriend Assistant API server...")
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info"
    )