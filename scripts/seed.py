"""Seed script to initialize database with sample data."""
from __future__ import annotations
from pathlib import Path
from sqlalchemy.orm import Session
from rod_manager.infra.db import get_engine, create_session
from rod_manager.domain import models

def create_schema(engine):
    models.Base.metadata.create_all(engine)

def seed_basic(session: Session):
    if session.query(models.Dzialkowiec).count():
        return
    dz = models.Dzialkowiec(
        numer=1,
        imie="Jan",
        nazwisko="Kowalski",
        adres="Ul. Ogrodowa 1",
        kod_pocztowy="00-000",
        miasto="Warszawa",
        wojewodztwo="Mazowieckie",
        pesel="01234567890",
        dataurodzenia="1970-01-01",
        telefon="123456789",
        email="jan@example.com",
        wpzd=False,
    )
    session.add(dz)
    session.commit()


def main():  # pragma: no cover
    engine = get_engine()
    create_schema(engine)
    session = create_session()
    seed_basic(session)
    print("Seed complete.")

if __name__ == "__main__":  # pragma: no cover
    main()
