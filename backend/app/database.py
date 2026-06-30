import os
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from backend.app.config import settings
from backend.app.utils.logger import logger
from backend.app.utils.db_fallback import MockDatabase

class DatabaseManager:
    def __init__(self):
        self.client = None
        self.db = None
        self.is_mock = False

    async def connect(self):
        try:
            logger.info(f"Attempting to connect to MongoDB at {settings.mongodb_uri}...")
            # Try to connect with a short timeout so we don't hang if Mongo is offline
            self.client = AsyncIOMotorClient(
                settings.mongodb_uri,
                serverSelectionTimeoutMS=2000
            )
            # Trigger a command to verify connection
            await self.client.admin.command('ping')
            self.db = self.client.get_database("candidate_screening")
            self.is_mock = False
            logger.info("Successfully connected to MongoDB.")
        except (ConnectionFailure, ServerSelectionTimeoutError, Exception) as e:
            logger.warning(
                f"MongoDB connection failed: {str(e)}. "
                "Falling back to local file-backed MockDatabase (JSON-based) database layer."
            )
            self.is_mock = True
            # Create local fallback directory
            fallback_dir = os.path.join(os.getcwd(), "backend_data")
            self.db = MockDatabase(fallback_dir)
            logger.info(f"MockDatabase initialized at {fallback_dir}.")

db_manager = DatabaseManager()

# Dependency to get db
def get_db():
    if db_manager.db is None:
        # Since connect is async, we may need to initialize it.
        # We will handle startup in main.py, but this acts as safety.
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # if we are in an event loop, we shouldn't run blockingly,
            # but we will make sure it is initialized in startup.
            pass
    return db_manager.db
