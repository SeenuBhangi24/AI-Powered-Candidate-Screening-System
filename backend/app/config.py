import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    groq_api_key: str = Field(..., alias="groq_api_key")
    mongodb_uri: str = "mongodb://localhost:27017"
    jwt_secret: str = "supersecretdevelopmentjwtsecretkey12345"
    upload_folder: str = "backend_uploads"
    vector_store_dir: str = "backend_vector_store"
    knowledge_base_dir: str = "backend_knowledge_base"
    reports_dir: str = "backend_reports"
    
    # RAG settings
    chunk_size: int = 700
    chunk_overlap: int = 150
    retrieval_k: int = 5
    
    # Model settings
    # llama-3.3-70b-versatile: best quality, free on Groq
    # llama-3.1-8b-instant: fastest, also free on Groq
    groq_model: str = "llama-3.3-70b-versatile"
    
    # Interview settings
    max_questions: int = 5 # Standard interview size

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

# Instantiate settings
# In some environments, groq_api_key might be in the environment directly.
# We will load from .env first, then system environment variables.
try:
    settings = Settings()
except Exception as e:
    # If validation fails because groq_api_key is missing or aliased differently,
    # let's fallback to checking environment variables manually.
    groq_key = os.environ.get("GROQ_API_KEY") or os.environ.get("groq_api_key")
    if not groq_key:
        # Check if we can parse it manually from .env
        if os.path.exists(".env"):
            with open(".env", "r") as f:
                for line in f:
                    if "groq_api_key" in line.lower() and "=" in line:
                        parts = line.split("=", 1)
                        groq_key = parts[1].strip().strip("'").strip('"')
                        break
    
    if not groq_key:
        # Default placeholder if not found, but we know it's in .env
        groq_key = "placeholder"
        
    class FallbackSettings:
        groq_api_key = groq_key
        mongodb_uri = os.environ.get("MONGODB_URI", "mongodb://localhost:27017")
        jwt_secret = os.environ.get("JWT_SECRET", "supersecretdevelopmentjwtsecretkey12345")
        upload_folder = "backend_uploads"
        vector_store_dir = "backend_vector_store"
        knowledge_base_dir = "backend_knowledge_base"
        reports_dir = "backend_reports"
        chunk_size = 700
        chunk_overlap = 150
        retrieval_k = 5
        groq_model = "llama-3.3-70b-versatile"
        max_questions = 5
        
    settings = FallbackSettings()
