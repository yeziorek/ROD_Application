"""Backup & encryption utilities.
Simplified initial implementation: copies SQLite file, zips, encrypts with Fernet.
"""
from __future__ import annotations
from pathlib import Path
from datetime import datetime
import zipfile
from cryptography.fernet import Fernet
import os

from rod_manager.config.settings import load_settings
import boto3


def _load_or_create_key(path: Path) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        key = Fernet.generate_key()
        path.write_bytes(key)
    return path.read_bytes()


def _enforce_retention(dir_path: Path, retain: int):
    files = sorted(dir_path.glob("backup_*.zip.enc"), key=lambda p: p.stat().st_mtime, reverse=True)
    for f in files[retain:]:
        try:
            f.unlink()
        except OSError:
            pass


def _maybe_upload_s3(settings, enc_path: Path):  # type: ignore
    if not (settings.s3_bucket and settings.s3_access_key and settings.s3_secret_key):
        return
    session = boto3.Session(
        aws_access_key_id=settings.s3_access_key,
        aws_secret_access_key=settings.s3_secret_key,
    )
    client = session.client("s3", endpoint_url=settings.s3_endpoint)
    client.upload_file(str(enc_path), settings.s3_bucket, enc_path.name)


def create_encrypted_backup(sqlite_path: Path | None = None, ts: str | None = None) -> Path:
    settings = load_settings()
    db_path = sqlite_path or settings.sqlite_path
    key = _load_or_create_key(settings.encryption_key_file)
    f = Fernet(key)

    ts = ts or datetime.utcnow().strftime("%Y%m%d%H%M%S")
    settings.backup_dir.mkdir(parents=True, exist_ok=True)
    zip_path = settings.backup_dir / f"backup_{ts}.zip"
    enc_path = settings.backup_dir / f"backup_{ts}.zip.enc"

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(db_path, arcname=db_path.name)

    token = f.encrypt(zip_path.read_bytes())
    enc_path.write_bytes(token)
    os.remove(zip_path)
    _enforce_retention(settings.backup_dir, settings.backup_retain)
    _maybe_upload_s3(settings, enc_path)
    return enc_path
