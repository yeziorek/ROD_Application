"""SQLAlchemy events to populate sync_queue."""
from __future__ import annotations
from sqlalchemy import event, inspect as sa_inspect
from sqlalchemy.orm import Session
from rod_manager.domain import models

SYNC_TABLE_SKIP = {"sync_queue", "audit_log"}


def _enqueue(session: Session, table: str, pk: str, op: str, payload: dict | None):
    session.add(models.SyncQueue(table_name=table, pk=pk, operation=op, payload=payload))


def after_insert(mapper, connection, target):  # type: ignore
    if target.__tablename__ in SYNC_TABLE_SKIP:
        return
    session = Session(bind=connection)
    pk = getattr(target, list(mapper.primary_key)[0].name)
    _enqueue(session, target.__tablename__, str(pk), "INS", None)
    session.commit()


def after_update(mapper, connection, target):  # type: ignore
    if target.__tablename__ in SYNC_TABLE_SKIP:
        return
    session = Session(bind=connection)
    pk_col = list(mapper.primary_key)[0].name
    pk = getattr(target, pk_col)
    op = "UPD"
    payload = None
    # Detect archived transition => ARC
    if hasattr(target, 'archived'):
        state = sa_inspect(target)
        hist = state.attrs.archived.history  # type: ignore[attr-defined]
        if hist.has_changes() and hist.added and hist.added[0] is True:
            # Only treat False->True as archive
            prev = hist.deleted[0] if hist.deleted else None
            if prev is False:
                op = "ARC"
                payload = {"archived": True}
    _enqueue(session, target.__tablename__, str(pk), op, payload)
    session.commit()


def after_delete(mapper, connection, target):  # type: ignore
    if target.__tablename__ in SYNC_TABLE_SKIP:
        return
    session = Session(bind=connection)
    pk = getattr(target, list(mapper.primary_key)[0].name)
    _enqueue(session, target.__tablename__, str(pk), "DEL", None)
    session.commit()

for cls in [
    models.Dzialkowiec, models.Dzialka, models.MediaCena, models.MediaOdczyt,
    models.OplataSkladnik, models.OplataStawka, models.Platnosc
]:
    event.listen(cls, 'after_insert', after_insert)
    event.listen(cls, 'after_update', after_update)
    event.listen(cls, 'after_delete', after_delete)
