"""Generic CRUD service with auditing and simple validation hooks."""
from __future__ import annotations
from typing import Type, TypeVar, Generic, List, Any, Protocol
from sqlalchemy.orm import Session
from sqlalchemy.inspection import inspect
from sqlalchemy import select, and_

from rod_manager.infra.audit import audit
from rod_manager.security.auth import ensure_permission, AuthError
from datetime import date, datetime

class HasTableName(Protocol):
    __tablename__: str

T = TypeVar('T', bound=HasTableName)

class NotFoundError(Exception):
    pass

class ValidationError(Exception):
    pass

class CRUDService(Generic[T]):
    def __init__(self, session: Session, model: Type[T], current_user_id: int | None = None, current_user=None, read_perm: str | None = None, write_perm: str | None = None):
        self.session = session
        self.model = model
        self.current_user_id = current_user_id or (getattr(current_user, 'id', None) if current_user else None)
        self.current_user = current_user
        self.read_perm = read_perm
        self.write_perm = write_perm

    # Overridable hooks
    def validate_create(self, data: dict):
        pass

    def validate_update(self, obj: T, data: dict):
        pass

    def _to_dict(self, obj: T) -> dict:
        insp = inspect(obj)
        out: dict[str, Any] = {}
        for attr in insp.mapper.column_attrs:  # type: ignore[attr-defined]
            val = getattr(obj, attr.key)
            if isinstance(val, (date, datetime)):
                out[attr.key] = val.isoformat()
            else:
                out[attr.key] = val
        return out

    def list(self, limit: int = 100, offset: int = 0, filters: dict | None = None, include_archived: bool = False) -> List[T]:
        if self.read_perm and self.current_user and not ensure_permission(self.current_user, self.read_perm):
            raise AuthError(f"Missing permission: {self.read_perm}")
        stmt = select(self.model)
        conds = []
        if hasattr(self.model, 'archived') and not include_archived:
            conds.append(getattr(self.model, 'archived') == False)  # noqa: E712
        if filters:
            for k, v in filters.items():
                if v is None or v == "":
                    continue
                if hasattr(self.model, k):
                    col = getattr(self.model, k)
                    if isinstance(v, str) and '%' in v:
                        conds.append(col.like(v))  # type: ignore
                    else:
                        conds.append(col == v)  # type: ignore
        if conds:
            stmt = stmt.where(and_(*conds))
        stmt = stmt.limit(limit).offset(offset)
        return list(self.session.execute(stmt).scalars().all())

    def get(self, pk: Any) -> T:
        if self.read_perm and self.current_user and not ensure_permission(self.current_user, self.read_perm):
            raise AuthError(f"Missing permission: {self.read_perm}")
        obj = self.session.get(self.model, pk)
        if not obj:
            raise NotFoundError(f"{self.model.__name__}({pk}) not found")
        return obj

    def create(self, data: dict) -> T:
        if self.write_perm and self.current_user and not ensure_permission(self.current_user, self.write_perm):
            raise AuthError(f"Missing permission: {self.write_perm}")
        self.validate_create(data)
        obj = self.model(**data)  # type: ignore[arg-type]
        self.session.add(obj)
        self.session.flush()
        after = self._to_dict(obj)
        audit(self.session, self.current_user_id, self.model.__tablename__, str(list(after.values())[0]), 'create', None, after)
        self.session.commit()
        return obj

    def update(self, pk: Any, data: dict) -> T:
        if self.write_perm and self.current_user and not ensure_permission(self.current_user, self.write_perm):
            raise AuthError(f"Missing permission: {self.write_perm}")
        obj = self.get(pk)
        before = self._to_dict(obj)
        self.validate_update(obj, data)
        for k, v in data.items():
            if hasattr(obj, k):
                setattr(obj, k, v)
        after = self._to_dict(obj)
        diff = self._diff(before, after)
        audit(self.session, self.current_user_id, self.model.__tablename__, str(pk), 'update', before if diff else None, diff if diff else None)
        self.session.commit()
        return obj

    def delete(self, pk: Any, hard: bool = False):
        if self.write_perm and self.current_user and not ensure_permission(self.current_user, self.write_perm):
            raise AuthError(f"Missing permission: {self.write_perm}")
        obj = self.get(pk)
        before = self._to_dict(obj)
        if hasattr(obj, 'archived') and not hard:
            setattr(obj, 'archived', True)
            after = self._to_dict(obj)
            audit(self.session, self.current_user_id, self.model.__tablename__, str(pk), 'archive', before, after)
        else:
            self.session.delete(obj)
            audit(self.session, self.current_user_id, self.model.__tablename__, str(pk), 'delete', before, None)
        self.session.commit()

    def _diff(self, before: dict, after: dict) -> dict:
        diff = {}
        for k, v in after.items():
            if before.get(k) != v:
                diff[k] = {'before': before.get(k), 'after': v}
        return diff
