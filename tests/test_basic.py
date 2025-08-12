from rod_manager.security.passwords import hash_password, verify_password
from rod_manager.domain import models
from rod_manager.infra.db import get_engine
from rod_manager.infra.backup import create_encrypted_backup
from pathlib import Path

def test_password_hash_roundtrip():
    h = hash_password("StrongPassw0rd!")
    assert verify_password("StrongPassw0rd!", h)


def test_metadata_tables():
    engine = get_engine()
    models.Base.metadata.create_all(engine)
    expected = {"dzialkowcy", "dzialki", "media_ceny", "media_odczyty", "oplaty_skladniki", "oplaty_stawki", "platnosci"}
    for name in expected:
        assert name in models.Base.metadata.tables


def test_backup_creation(tmp_path: Path, monkeypatch):
    # Point settings env vars to temp paths
    monkeypatch.setenv("ROD_SQLITE_PATH", str(tmp_path / "test.sqlite"))
    monkeypatch.setenv("ROD_BACKUP_DIR", str(tmp_path / "backups"))
    monkeypatch.setenv("ROD_KEY_FILE", str(tmp_path / "key.bin"))
    engine = get_engine(tmp_path / "test.sqlite")
    models.Base.metadata.create_all(engine)
    backup_file = create_encrypted_backup(tmp_path / "test.sqlite")
    assert backup_file.exists()
    assert backup_file.suffix == ".enc"
