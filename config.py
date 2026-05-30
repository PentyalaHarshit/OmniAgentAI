from pathlib import Path
import os
import tempfile
from dotenv import load_dotenv

load_dotenv()
BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_DIR = BASE_DIR / "workspace"
LOG_DIR = BASE_DIR / "logs"
KNOWLEDGE_DIR = BASE_DIR / "knowledge"
DATA_DIR = BASE_DIR / "data"
TEMP_DIR = Path(tempfile.gettempdir()) / "OmniAgentAI"

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:14b")
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY", "")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")

WORKSPACE_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)
TEMP_DIR.mkdir(exist_ok=True)
