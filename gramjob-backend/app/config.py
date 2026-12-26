"""Path and environment configuration for the standalone GramJob FastAPI backend."""

from __future__ import annotations

import os
from pathlib import Path
import sys

BACKEND_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = BACKEND_ROOT.parent


def get_ai_root() -> Path:
    """Resolve the GramJob AI module directory (`GRAMJOB_AI_DIR` or sibling `../gramjob-ai`)."""
    env_dir = os.environ.get("GRAMJOB_AI_DIR")
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    return (WORKSPACE_ROOT / "gramjob-ai").resolve()


def ensure_ai_on_path() -> Path:
    """Add `gramjob-ai` to `sys.path` once so `src.*` AI imports work from anywhere."""
    ai_root = get_ai_root()
    ai_str = str(ai_root)
    if ai_root.is_dir() and ai_str not in sys.path:
        sys.path.insert(0, ai_str)
    return ai_root


def get_default_sqlite_path() -> Path:
    """Default SQLite database location inside the standalone backend folder."""
    return BACKEND_ROOT / "data" / "gramjob_dev.db"


def get_models_dir() -> Path:
    """Resolve the trained AI models directory."""
    env_models = os.environ.get("GRAMJOB_MODELS_DIR")
    if env_models:
        return Path(env_models).expanduser().resolve()
    return get_ai_root() / "models"
