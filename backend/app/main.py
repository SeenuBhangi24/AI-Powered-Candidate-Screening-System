import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.config import settings
from backend.app.utils.logger import logger
from backend.app.database import db_manager
from backend.app.ai.rag import initialize_rag
from backend.app.routes.interview import router as interview_router

app = FastAPI(
    title="AI-Powered Role-Based Candidate Screening System",
    description="FastAPI Backend for Retrieval-Augmented Technical Interviews",
    version="1.0.0"
)

# Configure CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    logger.info("Initializing Backend Application...")
    
    # 1. Connect to Database (Mongo or Fallback)
    await db_manager.connect()
    
    # 2. Setup Upload folders
    os.makedirs(settings.upload_folder, exist_ok=True)
    os.makedirs(settings.reports_dir, exist_ok=True)
    
    # 3. Initialize RAG (Generate books & Build/Load Vector Database index)
    try:
        initialize_rag()
        logger.info("RAG Initialization complete.")
    except Exception as e:
        logger.error(f"Failed to initialize RAG pipeline: {e}")

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Shutting down application...")

# Register Router
app.include_router(interview_router)

@app.get("/")
async def root():
    return {
        "status": "online",
        "service": "AI Candidate Screening API",
        "database": "mock_json" if db_manager.is_mock else "mongodb"
    }
