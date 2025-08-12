"""CLI script to generate encrypted backup."""
from __future__ import annotations
from rod_manager.infra.backup import create_encrypted_backup

def main():  # pragma: no cover
    path = create_encrypted_backup()
    print(f"Created encrypted backup: {path}")

if __name__ == "__main__":  # pragma: no cover
    main()
