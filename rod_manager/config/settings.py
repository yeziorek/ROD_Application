"""Application settings loading (env + defaults).
Future: load from YAML stored in user config dir and allow runtime modification.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import os

@dataclass
class Settings:
    sqlite_path: Path
    backup_dir: Path
    s3_endpoint: str | None
    s3_bucket: str | None
    s3_access_key: str | None
    s3_secret_key: str | None
    encryption_key_file: Path
    backup_retain: int


def load_settings() -> Settings:
    return Settings(
        sqlite_path=Path(os.getenv("ROD_SQLITE_PATH", "data/rod_manager.sqlite")),
        backup_dir=Path(os.getenv("ROD_BACKUP_DIR", "backups")),
        s3_endpoint=os.getenv("ROD_S3_ENDPOINT"),
        s3_bucket=os.getenv("ROD_S3_BUCKET"),
        s3_access_key=os.getenv("ROD_S3_ACCESS_KEY"),
        s3_secret_key=os.getenv("ROD_S3_SECRET_KEY"),
        encryption_key_file=Path(os.getenv("ROD_KEY_FILE", "secrets/key.bin")),
        backup_retain=int(os.getenv("ROD_BACKUP_RETAIN", "5")),
    )
