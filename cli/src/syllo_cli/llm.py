import os

import groq

from dotenv import load_dotenv

from syllo_cli import config

# from syllo_cli.config import APP_DIR

DEFAULT_MODEL = "openai/gpt-oss-120b"

class LLMError(Exception):
    """A problem talking to the LLM. The message is safe to show to the user."""

class KeyRejectedError(LLMError):
    """Groq says this API key is not valid."""

def generate(system: str, user: str) -> str:

    api_key = config.groq_key()
    
    if not api_key:
        raise LLMError("No Groq API key found. Run 'syllo init' to add one.")

    model = os.environ.get("SYLLO_MODEL", DEFAULT_MODEL)
    client = groq.Groq(api_key=api_key)

    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0.7,
        )
    except groq.AuthenticationError:
        raise LLMError("Groq rejected the API key. Check GROQ_API_KEY.") from None
    except groq.RateLimitError:
        raise LLMError("Groq rate limit reached. Wait a bit and try again.") from None
    except groq.APIConnectionError:
        raise LLMError("Could not reach Groq. Check your internet connection.") from None
    except groq.APIStatusError as e:
        raise LLMError(
            f"Groq returned an error (status {e.status_code}). "
            "If it mentions the model, check SYLLO_MODEL."
        ) from None

    text = response.choices[0].message.content
    if not text or not text.strip():
        raise LLMError("The model returned an empty reply. Try again.")
    return text.strip()

# Function to check if the Added Groq is valid or not
def check_key(api_key: str) -> None:
    """Make one cheap call to find out whether Groq accepts the key."""
    client = groq.Groq(api_key=api_key)
    try:
        client.models.list()
    except groq.AuthenticationError:
        raise KeyRejectedError("Groq rejected that key.") from None
    except groq.APIConnectionError:
        raise LLMError("Could not reach Groq to check the key.") from None
    except groq.APIStatusError as e:
        raise LLMError(f"Groq returned an error (status {e.status_code}).") from None