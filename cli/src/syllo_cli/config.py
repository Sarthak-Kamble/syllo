import os
from pathlib import Path

from dotenv import dotenv_values, load_dotenv, set_key

# SYLLO_HOME lets you point the app at a throwaway folder when testing.
APP_DIR = Path(os.environ.get("SYLLO_HOME", Path.home() / ".syllo"))
ENV_PATH = APP_DIR / ".env"
DEFAULT_DB_PATH = APP_DIR / "syllo.db"


def load_env() -> None:
    """Load ~/.syllo/.env. Variables already set in the environment win."""
    load_dotenv(ENV_PATH)


def db_path() -> Path:
    return Path(os.environ.get("SYLLO_DB_PATH") or DEFAULT_DB_PATH).expanduser()


def groq_key() -> str | None:
    return os.environ.get("GROQ_API_KEY") or None


def groq_key_source() -> str | None:
    """'file', 'environment', or None if there is no key."""
    key = groq_key()
    if not key:
        return None
    from_file = dotenv_values(ENV_PATH).get("GROQ_API_KEY")
    return "file" if from_file == key else "environment"


def mask(secret: str) -> str:
    return "..." + secret[-4:]


def save_setting(name: str, value: str) -> None:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    set_key(str(ENV_PATH), name, value)
    os.environ[name] = value