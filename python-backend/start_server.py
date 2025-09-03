#!/usr/bin/env python3
"""
Simple server startup script
"""
import uvicorn
from api.main import app

if __name__ == "__main__":
    print("Starting AI Girlfriend Assistant API server...")
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info"
    )