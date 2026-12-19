import os

import groq

from dotenv import load_dotenv

from syllo_cli.config import APP_DIR

DEFAULT_MODEL = "openai/gpt-oss-120b"

class LLMError(Exception):
    """A problem talking to the LLM. The message is safe to show to the user."""


def generate(system: str, user: str) -> str:

    load_dotenv(APP_DIR / ".env")

    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise LLMError(
            "GROQ_API_KEY is not set. Create a key at https://console.groq.com/keys "
            "and set it as an environment variable."
        )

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