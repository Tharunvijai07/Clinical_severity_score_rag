# app/llm/gemini_client.py
import os
from utils.logger import get_logger

logger = get_logger(__name__)

# Check if native google.generativeai is available & GEMINI_API_KEY set
_USE_NATIVE_GEMINI = False
try:
    if os.getenv("GEMINI_API_KEY"):
        import google.generativeai as genai
        genai.configure(api_key=os.environ["GEMINI_API_KEY"])
        _USE_NATIVE_GEMINI = True
        logger.info("Using native google.generativeai client.")
except Exception as e:
    logger.debug(f"Native google.generativeai not active: {e}")

if not _USE_NATIVE_GEMINI:
    from llm.gemini_client import OpenRouterClient
    _openrouter_client = OpenRouterClient()


def generate_reasoning(prompt: str) -> str:
    """
    Send prompt to Gemini / LLM and return raw response text.
    """
    if _USE_NATIVE_GEMINI:
        try:
            import google.generativeai as genai
            model = genai.GenerativeModel(
                model_name=os.getenv("GEMINI_MODEL_NAME", "gemini-2.5-pro"),
                generation_config={"response_mime_type": "application/json"}
            )
            response = model.generate_content(prompt)
            return response.text
        except Exception as exc:
            logger.warning(f"Native Gemini call failed: {exc}. Falling back to OpenRouter client.")

    return _openrouter_client.generate(
        prompt=prompt,
        system_instruction="You are a clinical AI assistant providing structured risk reasoning in JSON format."
    )
