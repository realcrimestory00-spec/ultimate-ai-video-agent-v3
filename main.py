
"""
Ultimate AI Video Agent V3 - Gemini Edition
Main application entry point.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle."""
    print(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")

    yield

    print("Shutting down Ultimate AI Video Agent V3")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "A modular AI-powered video production backend "
        "using Google Gemini and compatible media generation services."
    ),
    lifespan=lifespan,
)


# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Basic application information."""
    return {
        "project": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "engine": "Google Gemini",
        "message": "AI Video Agent API is ready."
    }


@app.get("/health")
async def health_check():
    """Check application health and configuration."""
    return {
        "status": "healthy",
        "gemini_configured": bool(settings.GOOGLE_API_KEY),
        "video_model_configured": bool(settings.GOOGLE_VIDEO_MODEL),
    }


@app.get("/api/v1/config")
async def get_public_config():
    """Return safe public configuration without exposing secrets."""
    return {
        "app_name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "default_resolution": settings.DEFAULT_RESOLUTION,
        "default_fps": settings.DEFAULT_FPS,
        "default_aspect_ratio": settings.DEFAULT_ASPECT_RATIO,
        "gemini_model": settings.GOOGLE_MODEL,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG,
    )
  
