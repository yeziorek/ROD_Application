# ROD Manager

Offline-first desktop application to manage allotment garden operations (ROD). This repository contains an initial scaffold following the specification in `prompt.txt`.

## Features (Planned)
- Gardeners & Plots CRUD
- Media (utilities) readings & pricing logic
- Payments & receipts (HTML -> PDF)
- Resolutions templates with Jinja2
- User, Roles, Permissions (Argon2 hashing)
- Audit log & conflict-aware sync layer
- Encrypted cloud backups to S3 compatible storage
- Alembic migrations & seeding
- PySide6 desktop UI (Linux/Windows) packaged by PyInstaller
 - Permissions & roles system
 - Audit log & sync queue

## Project Layout
```
rod_manager/
  domain/        # ORM models, domain logic
  infra/         # DB session, repositories, backup, encryption
  services/      # Use cases / business services
  ui/            # Qt widgets, main window, view-models
  templates/     # Jinja2 templates (receipts, resolutions)
  config/        # App configuration, settings loader
  security/      # Auth, password policy, permissions
scripts/         # CLI helpers (seed, backup)
```

## Quick Start (Dev)
```bash
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e .[pdf]
rod-manager-seed  # create SQLite DB and seed sample data
rod-manager       # launch UI (stub)
```

## Running Tests
```bash
pytest --cov
```

## Migrations
Run migrations (already bootstrapped):
```bash
alembic upgrade head
```

## Packaging
```bash
pyinstaller rod_manager.spec
```

## Environment Variables
| Variable | Purpose | Default |
|----------|---------|---------|
| ROD_SQLITE_PATH | Path to SQLite database file | data/rod_manager.sqlite |
| ROD_BACKUP_DIR | Directory for encrypted backups | backups |
| ROD_KEY_FILE | Encryption key file path (Fernet) | secrets/key.bin |
| ROD_BACKUP_RETAIN | Number of recent backups to keep | 5 |
| ROD_S3_ENDPOINT | Optional S3 endpoint (e.g. MinIO) | (empty) |
| ROD_S3_BUCKET | S3 bucket name | (empty) |
| ROD_S3_ACCESS_KEY | S3 access key | (empty) |
| ROD_S3_SECRET_KEY | S3 secret key | (empty) |
| ROD_LOG_JSON | Set 1 for JSON log output | 0 |

## Backup & Restore
Create backup (CLI):
```bash
rod-manager-backup
```
Decrypt & restore manually:
```bash
python - <<'PY'
from cryptography.fernet import Fernet
from pathlib import Path
key = Path('secrets/key.bin').read_bytes()
f = Fernet(key)
enc = Path('backups').glob('backup_*.zip.enc')
latest = max(enc, key=lambda p: p.stat().st_mtime)
zip_data = f.decrypt(latest.read_bytes())
Path('restore.zip').write_bytes(zip_data)
print('Wrote restore.zip')
PY
unzip restore.zip -d restore_dir
cp restore_dir/rod_manager.sqlite data/rod_manager.sqlite
```
Ensure application is closed before restoring database file.

## License
MIT
