import json
from groq import Groq
from backend.app.config import settings
from backend.app.utils.logger import logger

# Initialize Groq client
client = None
if settings.groq_api_key and settings.groq_api_key != "placeholder":
    try:
        client = Groq(api_key=settings.groq_api_key)
        logger.info("Groq client successfully initialized.")
    except Exception as e:
        logger.error(f"Error initializing Groq client: {e}")
else:
    logger.warning("GROQ_API_KEY is not set or is placeholder. AI models will not work.")

async def generate_completion(
    prompt: str,
    system_prompt: str = "You are an expert technical interviewer.",
    temperature: float = 0.5,
    json_mode: bool = False
) -> str:
    """
    Sends a request to Groq API for chat completion.
    """
    if not client:
        raise ValueError("Groq client is not initialized. Please verify your GROQ_API_KEY.")

    try:
        response_format = {"type": "json_object"} if json_mode else None
        
        # Run in executor if necessary or use synchronous groq client
        # In a real environment, we'd use the async client, but groq client is very fast
        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            model=settings.groq_model,
            temperature=temperature,
            response_format=response_format
        )
        return chat_completion.choices[0].message.content
    except Exception as e:
        logger.error(f"Error calling Groq API: {str(e)}")
        raise e
