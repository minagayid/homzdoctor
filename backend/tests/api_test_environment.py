"""Shared process-local settings for backend test collection."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory

_sandbox = TemporaryDirectory(prefix="homzdoctor-tests-")
_root = Path(_sandbox.name)
DATABASE_FILE = _root / "homzdoctor.db"
UPLOAD_DIRECTORY = _root / "uploads"
os.environ.update(
    DATABASE_URL=f"sqlite+aiosqlite:///{DATABASE_FILE.as_posix()}",
    ENVIRONMENT="test",
    DEBUG="false",
    SEED_DEMO_DATA="false",
    UPLOAD_DIR=str(UPLOAD_DIRECTORY),
    UPLOAD_STORAGE="local",
    DB_SCHEMA="",
    HF_TOKEN="",
    LOCAL_LLM_BASE_URL="",
    QDRANT_URL="",
)
