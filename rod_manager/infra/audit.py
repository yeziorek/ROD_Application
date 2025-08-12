"""Audit logging utility."""
from __future__ import annotations
from sqlalchemy.orm import Session
from rod_manager.domain.models import AuditLog
import json

def audit(session: Session, user_id: int | None, entity: str, entity_id: str, action: str, before: dict | None, after: dict | None):
    log = AuditLog(user_id=user_id, entity=entity, entity_id=entity_id, action=action, before_json=before, after_json=after)
    session.add(log)
