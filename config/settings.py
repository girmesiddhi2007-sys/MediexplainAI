"""
Central configuration for MediExplain AI.
Loads environment variables and exposes simple constants used across modules.
"""
import os
import tempfile
from dotenv import load_dotenv

load_dotenv()

APP_NAME = "MediExplain AI"
APP_TAGLINE = "Multilingual Medical Report Simplifier with Voice Assistance"

SUPPORTED_LANGUAGES = {
    "English": "en",
    "Marathi": "mr",
    "Hindi": "hi",
    # Future scope (kept here so adding a language later is a one-line change):
    # "Gujarati": "gu", "Kannada": "kn", "Tamil": "ta",
    # "Telugu": "te", "Bengali": "bn", "Punjabi": "pa",
}

ALLOWED_FILE_TYPES = ["pdf", "jpg", "jpeg", "png"]
MAX_FILE_SIZE_MB = 15

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "").strip()
TESSERACT_CMD = os.getenv("TESSERACT_CMD", "").strip()
POPPLER_PATH = os.getenv("POPPLER_PATH", "").strip()
FORCE_OFFLINE_DEMO = os.getenv("FORCE_OFFLINE_DEMO", "false").strip().lower() == "true"

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IS_VERCEL = bool(os.getenv("VERCEL") or os.getenv("VERCEL_ENV"))
# Vercel functions only allow writes inside /tmp.
_RUNTIME_DIR = os.path.join(tempfile.gettempdir(), "mediexplain-ai") if IS_VERCEL else BASE_DIR

DB_PATH = os.path.join(_RUNTIME_DIR, "database", "mediexplain.db")
UPLOAD_DIR = os.path.join(_RUNTIME_DIR, "uploads")
OUTPUT_DIR = os.path.join(_RUNTIME_DIR, "outputs")
SAMPLE_REPORT_PATH = os.path.join(BASE_DIR, "data", "sample_report.txt")

SAFETY_DISCLAIMER = (
    "For educational / report-understanding purposes only. This does not provide "
    "diagnosis or treatment. Consult a qualified healthcare professional."
)
