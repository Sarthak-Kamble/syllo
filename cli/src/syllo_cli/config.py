import os
from pathlib import Path

# SYLLO_HOME lets you point the app at a throwaway folder when testing.
APP_DIR = Path(os.environ.get("SYLLO_HOME", Path.home() / ".syllo"))
DB_PATH = APP_DIR / "syllo.db"