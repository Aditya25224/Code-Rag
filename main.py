#!/usr/bin/env python3
"""
Main entry point for the Code RAG API.
This file provides a simple way to run the FastAPI application.
"""
import uvicorn
from api import app

if __name__ == "__main__":
    print("Starting Code RAG API server...")
    print("Visit http://localhost:8000/docs for Swagger UI")
    print("Press Ctrl+C to stop")

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        reload=True,
        access_log=True
    )