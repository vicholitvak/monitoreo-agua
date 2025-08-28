#!/usr/bin/env python3
"""
Simple test server to verify FastAPI works
"""

from fastapi import FastAPI
import uvicorn

app = FastAPI(title="Test Server")

@app.get("/")
async def root():
    return {"message": "Server is working!", "status": "ok"}

@app.get("/health")
async def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    print("Test server starting...")
    print("Available at: http://localhost:8001")
    uvicorn.run(app, host="0.0.0.0", port=8001)