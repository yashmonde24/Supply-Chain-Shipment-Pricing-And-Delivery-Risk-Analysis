# This file will centralize application settings.
import os
from pathlib import Path

from dotenv import load_dotenv



# Project paths


BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent

ENV_PATH = PROJECT_ROOT / ".env"

load_dotenv(dotenv_path=ENV_PATH,override=False)



# Gemini configuration
# --------------------------------------------------

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


# --------------------------------------------------
# Database configuration
# --------------------------------------------------

DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST")

DB_PORT = os.getenv("DB_PORT","5432")

DB_NAME = os.getenv("DB_NAME")


# --------------------------------------------------
# Application configuration


APP_NAME = "Supply Chain AI Assistant"

MAX_QUERY_ROWS = 1000

QUERY_TIMEOUT = 30

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

CACHE_TTL = 300

print("ENV FILE:", ENV_PATH)
print("ENV FILE EXISTS:", ENV_PATH.exists())
print("GEMINI KEY LOADED:", bool(os.getenv("GEMINI_API_KEY")))