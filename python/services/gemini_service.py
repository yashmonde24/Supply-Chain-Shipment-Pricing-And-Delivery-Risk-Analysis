# This is a basic retry implementation. For production, retry only transient failures such as rate limits and temporary server errors. 
# Authentication and invalid-request errors should fail immediately.
import time
from google import genai
from config import GEMINI_API_KEY, GEMINI_MODEL
from utils.logger import get_logger


logger = get_logger(__name__)


if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY is missing.")


client = genai.Client(
    api_key=GEMINI_API_KEY
)


def generate_response( prompt, max_retries=3, initial_delay=1):

    for attempt in range(max_retries):

        try:

            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt
            )

            if not response.text:
                raise ValueError("Gemini returned an empty response.")

            return response.text.strip()

        except Exception as error:

            if attempt == max_retries - 1:

                logger.exception(
                    "Gemini API request failed after retries."
                )

                raise RuntimeError(
                    "Unable to generate an AI response. "
                    "Please try again later."
                ) from error

            delay = initial_delay * (2 ** attempt)

            logger.warning(
                "Gemini request failed. Retrying in %s seconds.",
                delay
            )

            time.sleep(delay)