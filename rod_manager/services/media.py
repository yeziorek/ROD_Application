"""Service layer for media readings pricing logic."""
from __future__ import annotations
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from sqlalchemy.orm import Session
from sqlalchemy import select
from rod_manager.domain.models import MediaCena, MediaOdczyt


def _select_rate(session: Session, typ_media: str, day: date) -> Decimal:
    stmt = (
        select(MediaCena)
        .where(MediaCena.typ_media == typ_media)
        .where(MediaCena.data_od <= day)
        .where((MediaCena.data_do.is_(None)) | (MediaCena.data_do > day))
        .order_by(MediaCena.data_od.desc())
        .limit(1)
    )
    row = session.execute(stmt).scalar_one()
    return Decimal(row.cena)


def compute_consumption(prev_value: Decimal, curr_value: Decimal) -> Decimal:
    if curr_value < prev_value:
        raise ValueError("Current reading lower than previous")
    return curr_value - prev_value


def compute_total(consumption: Decimal, unit_price: Decimal) -> Decimal:
    return (consumption * unit_price).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def price_reading(session: Session, dzialka: str, typ_media: str, prev_reading: Decimal, curr_reading: Decimal, reading_date: date) -> dict:
    rate = _select_rate(session, typ_media, reading_date)
    consumption = compute_consumption(prev_reading, curr_reading)
    total = compute_total(consumption, rate)
    return {
        "dzialka": dzialka,
        "typ_media": typ_media,
        "consumption": consumption,
        "unit_price": rate,
        "total": total,
        "date": reading_date,
    }
