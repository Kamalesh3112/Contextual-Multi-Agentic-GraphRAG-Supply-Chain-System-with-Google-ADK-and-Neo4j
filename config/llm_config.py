import logging
from typing import Any

from openai import OpenAI

from config.settings import settings

logger = logging.getLogger(__name__)

#Open AI Compatible API for SDK adoption
client = OpenAI(
    api_key = settings.OPENROUTER_API_KEY,
    base_url = settings.OPENROUTER_BASE_URL,
)

def generate_llm_output(prompt: str, chat_completion: Any) -> str:
    try:
        responses= client.chat.completions.create(
            model = settings.LLM_MODEL,
            temperature = 0.2,
            messages = [
                {"role": "user", "content": prompt} 
            ]
        )

        return responses.choices[0].message.content or "No response generated from the LLM model."
    
    except Exception:             
        
        logger.exception(
            msg="Primary model failed"
        )
                      
        print(
            f"Primary model has failed, let me check the exception or switching into an Fall Back model!"
            f"Switching to {settings.FALLBACK_MODEL}"
        )

        response = client.chat.completions.create(
            model = settings.FALLBACK_MODEL,
            temperature = 0.2,
            messages = [
                {"role": "user", "content": prompt}
            ]
        )

        return response.choices[0].message.content or "No response generated from the Fallback LLM model."