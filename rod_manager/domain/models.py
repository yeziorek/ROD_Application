"""SQLAlchemy ORM models for ROD Manager.
Initial subset based on specification in prompt.txt. Additional relationships
and tables (users, roles, audit, sync queue) will be added iteratively.
"""
from __future__ import annotations
from typing import Optional
from datetime import datetime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import String, Integer, Date, DateTime, ForeignKey, Boolean, Numeric, CheckConstraint, UniqueConstraint, func, JSON, Text

class Base(DeclarativeBase):
    pass

class TimeStamped:
    created_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

class Dzialkowiec(Base, TimeStamped):
    __tablename__ = "dzialkowcy"
    numer: Mapped[int] = mapped_column(Integer, primary_key=True)
    imie: Mapped[str] = mapped_column(String(50), nullable=False)
    drugieimie: Mapped[Optional[str]] = mapped_column(String(50))
    nazwisko: Mapped[str] = mapped_column(String(50), nullable=False)
    adres: Mapped[str] = mapped_column(String(100), nullable=False)
    kod_pocztowy: Mapped[str] = mapped_column(String(6), nullable=False)
    miasto: Mapped[str] = mapped_column(String(50), nullable=False)
    wojewodztwo: Mapped[str] = mapped_column(String(50), nullable=False)
    pesel: Mapped[str] = mapped_column("PESEL", String(11), nullable=False)
    dataurodzenia: Mapped[str] = mapped_column(Date, nullable=False)
    telefon: Mapped[str] = mapped_column(String(15), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(100))
    wpzd: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

class Dzialka(Base, TimeStamped):
    __tablename__ = "dzialki"
    numer: Mapped[str] = mapped_column(String(4), primary_key=True)
    rozmiar: Mapped[int] = mapped_column(Integer, nullable=False)
    aleja: Mapped[int] = mapped_column(Integer, nullable=False)
    dzialkowiec: Mapped[Optional[int]] = mapped_column(ForeignKey("dzialkowcy.numer"))
    wspoldzialkowiec: Mapped[Optional[int]] = mapped_column(ForeignKey("dzialkowcy.numer"))
    pod_zarzadem: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    jest_prad: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    jest_woda: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

class MediaCena(Base, TimeStamped):
    __tablename__ = "media_ceny"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    typ_media: Mapped[str] = mapped_column(String(20), nullable=False)
    cena: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    data_od: Mapped[str] = mapped_column(Date, nullable=False)
    data_do: Mapped[Optional[str]] = mapped_column(Date)
    __table_args__ = (
        CheckConstraint("typ_media IN ('PRAD_PODSTAWOWY','PRAD_DODATKOWY','WODA')", name="ck_media_typ"),
    )

class MediaOdczyt(Base, TimeStamped):
    __tablename__ = "media_odczyty"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dzialka: Mapped[str] = mapped_column(ForeignKey("dzialki.numer"), nullable=False)
    typ_media: Mapped[str] = mapped_column(String(10), nullable=False)
    wartosc: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    data_odczytu: Mapped[str] = mapped_column(Date, nullable=False)
    __table_args__ = (
        CheckConstraint("typ_media IN ('PRAD','WODA')", name="ck_odczyt_typ"),
        UniqueConstraint("dzialka", "typ_media", "data_odczytu", name="uq_odczyt_unique"),
    )

class OplataSkladnik(Base, TimeStamped):
    __tablename__ = "oplaty_skladniki"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nazwa: Mapped[str] = mapped_column(String(100), nullable=False)
    opis: Mapped[Optional[str]] = mapped_column(String(500))
    aktywny: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

class OplataStawka(Base, TimeStamped):
    __tablename__ = "oplaty_stawki"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    skladnik_id: Mapped[int] = mapped_column(ForeignKey("oplaty_skladniki.id"), nullable=False)
    rok: Mapped[int] = mapped_column(Integer, nullable=False)
    wartosc: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    czy_od_metra: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    __table_args__ = (UniqueConstraint("skladnik_id", "rok", name="uq_stawka_skladnik_rok"),)

class Platnosc(Base, TimeStamped):
    __tablename__ = "platnosci"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dzialka: Mapped[str] = mapped_column(ForeignKey("dzialki.numer"), nullable=False)
    typ_platnosci: Mapped[str] = mapped_column(String(20), nullable=False)
    kwota: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    data_platnosci: Mapped[str] = mapped_column(Date, nullable=False)
    rok_rozliczeniowy: Mapped[int] = mapped_column(Integer, nullable=False)
    odczyt_id: Mapped[Optional[int]] = mapped_column(ForeignKey("media_odczyty.id"))
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    pozostalo_do_zaplaty: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False, default=0)
    platnosc_korygujaca: Mapped[Optional[int]] = mapped_column(ForeignKey("platnosci.id"))
    __table_args__ = (
        CheckConstraint("typ_platnosci IN ('MEDIA_PRAD','MEDIA_WODA','SKLADKA','INNE')", name="ck_platnosc_typ"),
        CheckConstraint("status IN ('NOWA','ZAKSIEGOWANA','ANULOWANA')", name="ck_platnosc_status"),
    )


class User(Base, TimeStamped):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    failed_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # type: ignore[name-defined]
    roles: Mapped[list[Role]] = relationship("Role", secondary="user_roles", back_populates="users")  # type: ignore


class Role(Base, TimeStamped):
    __tablename__ = "roles"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(String(200))
    users: Mapped[list[User]] = relationship("User", secondary="user_roles", back_populates="roles")  # type: ignore
    permissions: Mapped[list[Permission]] = relationship("Permission", secondary="role_permissions", back_populates="roles")  # type: ignore


class Permission(Base):
    __tablename__ = "permissions"
    code: Mapped[str] = mapped_column(String(120), primary_key=True)
    description: Mapped[str | None] = mapped_column(String(200))
    roles: Mapped[list[Role]] = relationship("Role", secondary="role_permissions", back_populates="permissions")  # type: ignore


class UserRole(Base):
    __tablename__ = "user_roles"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"), primary_key=True)


class RolePermission(Base):
    __tablename__ = "role_permissions"
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"), primary_key=True)
    permission_code: Mapped[str] = mapped_column(ForeignKey("permissions.code"), primary_key=True)


class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    entity: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(100), nullable=False)
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    before_json: Mapped[dict | None] = mapped_column(JSON)
    after_json: Mapped[dict | None] = mapped_column(JSON)


class SyncQueue(Base):
    __tablename__ = "sync_queue"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    table_name: Mapped[str] = mapped_column(String(100), nullable=False)
    pk: Mapped[str] = mapped_column(String(100), nullable=False)
    operation: Mapped[str] = mapped_column(String(10), nullable=False)  # INS/UPD/DEL
    payload: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    __table_args__ = (UniqueConstraint("table_name", "pk", "operation", name="uq_sync_unique"),)
