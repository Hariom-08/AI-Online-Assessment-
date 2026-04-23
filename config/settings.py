"""
Configuration settings for the Interview AI platform.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(".env.local")
load_dotenv(".env")

PROJECT_ROOT = Path(__file__).parent.parent

# AI configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
GEMINI_TIMEOUT_SECONDS = int(os.getenv("GEMINI_TIMEOUT_SECONDS", "10"))

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{PROJECT_ROOT}/data/interview_agent.db")
SQLITE_DB_PATH = os.getenv("SQLITE_DB_PATH", str(PROJECT_ROOT / "data" / "interview_agent.db"))

# Resume upload configuration
RESUME_UPLOAD_DIR = os.getenv("RESUME_UPLOAD_DIR", str(PROJECT_ROOT / "data" / "resumes"))
MAX_RESUME_SIZE = int(os.getenv("MAX_RESUME_SIZE", "10485760"))
ALLOWED_RESUME_FORMATS = ["pdf", "docx", "doc", "txt"]
TESSERACT_CMD = os.getenv("TESSERACT_CMD", "")

# Logging / output
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_DIR = PROJECT_ROOT / "logs"
LOG_FILE = LOG_DIR / "interview_agent.log"
INTERVIEW_OUTPUT_FILE = os.getenv(
    "INTERVIEW_OUTPUT_FILE",
    str(PROJECT_ROOT / "data" / "interview_answers.txt"),
)

# Interview defaults
DEFAULT_JOB_ROLE = os.getenv("DEFAULT_JOB_ROLE", "Software Engineer")
DEFAULT_MAX_QUESTIONS = int(os.getenv("DEFAULT_MAX_QUESTIONS", "5"))

os.makedirs(LOG_DIR, exist_ok=True)
os.makedirs(PROJECT_ROOT / "data", exist_ok=True)
os.makedirs(RESUME_UPLOAD_DIR, exist_ok=True)
