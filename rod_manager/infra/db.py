"""Database session / engine factory for ROD Manager."""
from __future__ import annotations
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from contextlib import contextmanager
from typing import Iterator
from typing import Callable, List
from sqlalchemy import event

_DEFAULT_DB_PATH = Path("data/rod_manager.sqlite")

_engine_cache = {}


def get_engine(sqlite_path: Path | None = None):
    path = sqlite_path or _DEFAULT_DB_PATH
    if path not in _engine_cache:
        path.parent.mkdir(parents=True, exist_ok=True)
        engine = create_engine(f"sqlite+pysqlite:///{path}", echo=False, future=True)
        _engine_cache[path] = engine
    return _engine_cache[path]


_SessionFactory_cache: dict[Path, sessionmaker] = {}

def _get_session_factory(sqlite_path: Path | None = None) -> sessionmaker:
    engine = get_engine(sqlite_path)
    key = Path(str(engine.url.database))  # type: ignore
    if key not in _SessionFactory_cache:
        _SessionFactory_cache[key] = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)
    return _SessionFactory_cache[key]

def create_session(sqlite_path: Path | None = None) -> Session:
    return _get_session_factory(sqlite_path)()

@contextmanager
def session_scope(sqlite_path: Path | None = None) -> Iterator[Session]:
    """Provide a transactional scope around a series of operations.

    Commits on success; rolls back on exception.
    """
    session = create_session(sqlite_path)
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


class UnitOfWork:
    """Application-level Unit of Work holding a long-lived session.

    Use for multi-view transactions. Remember to call commit() explicitly
    or close() on application shutdown.
    """
    def __init__(self, sqlite_path: Path | None = None):
        self._sqlite_path = sqlite_path
        self.session: Session = create_session(sqlite_path)
        self._observers: List[Callable[[str], None]] = []
        event.listen(self.session, 'after_flush', self._after_flush)
        event.listen(self.session, 'after_commit', self._after_commit)
        event.listen(self.session, 'after_rollback', self._after_rollback)

    def commit(self):
        self.session.commit()

    def rollback(self):
        self.session.rollback()

    def close(self):
        self.session.close()

    def __exit__(self, exc_type, exc, tb):
        if exc:
            self.rollback()
        else:
            try:
                self.commit()
            except Exception:
                self.rollback()
                raise
        self.close()

    @property
    def is_dirty(self) -> bool:
        s = self.session
        return bool(s.new or s.dirty or s.deleted)

    # Observer management
    def register(self, callback: Callable[[str], None]):
        if callback not in self._observers:
            self._observers.append(callback)
            callback('dirty' if self.is_dirty else 'clean')

    def unregister(self, callback: Callable[[str], None]):
        if callback in self._observers:
            self._observers.remove(callback)

    def _notify(self, state: str):
        for cb in list(self._observers):
            try:
                cb(state)
            except Exception:
                pass

    # SQLAlchemy event handlers
    def _after_flush(self, session, context):  # type: ignore[override]
        self._notify('dirty' if self.is_dirty else 'clean')

    def _after_commit(self, session):  # type: ignore[override]
        self._notify('clean')

    def _after_rollback(self, session):  # type: ignore[override]
        self._notify('clean')


# ---- Application-level UnitOfWork singleton helpers ----
_app_uow: UnitOfWork | None = None

def get_app_uow(sqlite_path: Path | None = None) -> UnitOfWork:
    """Return (and lazily create) a global UnitOfWork instance."""
    global _app_uow
    if _app_uow is None:
        _app_uow = UnitOfWork(sqlite_path)
    return _app_uow

def shutdown_app_uow():
    """Close and clear the global UnitOfWork instance."""
    global _app_uow
    if _app_uow is not None:
        try:
            _app_uow.close()
        finally:
            _app_uow = None
