

import os

from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

# NVIDIA Configuration

NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")

NVIDIA_BASE_URL = os.getenv(
    "NVIDIA_BASE_URL",
    "https://integrate.api.nvidia.com/v1"
)

NVIDIA_MODEL = os.getenv(
    "NVIDIA_MODEL",
    "nvidia/nemotron-3.5-super-vl-120b-a12b"
)

# Local Embedding Configuration

LOCAL_EMBEDDING_MODEL = os.getenv(
    "LOCAL_EMBEDDING_MODEL",
    "BAAI/bge-small-en-v1.5"
)

# GitHub Configuration

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")

# Slack Configuration

SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN", "")

SLACK_APP_TOKEN = os.getenv("SLACK_APP_TOKEN", "")

# Flask Configuration

FLASK_HOST = os.getenv("FLASK_HOST", "127.0.0.1")

FLASK_PORT = int(os.getenv("FLASK_PORT", "5000"))
