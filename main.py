
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api import router as api_router


app = FastAPI(
    title="Ultimate AI Video Agent V3",
    description="Gemini-powered AI video production backend.",
    version="3.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routes
app.include_router(api_router)


@app.get("/")
async def root():
    return {
        "success": True,
        "name": "Ultimate AI Video Agent V3",
        "version": "3.0.0",
        "status": "running",
        "documentation": "/docs",
    }


@app.get("/health")
async def health():
    return {
        "success": True,
        "status": "healthy",
    }


@app.get("/config")
async def public_config():
    return {
        "app_name": "Ultimate AI Video Agent V3",
        "version": "3.0.0",
        "api_documentation": "/docs",
    }
