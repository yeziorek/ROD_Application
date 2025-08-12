from __future__ import annotations
from rod_manager.services.base import CRUDService, ValidationError
from rod_manager.domain.models import Dzialkowiec
import re

POSTAL_RE = re.compile(r"^\d{2}-\d{3}$")

class GardenersService(CRUDService[Dzialkowiec]):
    def validate_create(self, data: dict):  # type: ignore[override]
        if not POSTAL_RE.match(data.get('kod_pocztowy','')):
            raise ValidationError('Invalid postal code')
        # Additional PESEL checksum placeholder
        if len(data.get('pesel','')) != 11:
            raise ValidationError('Invalid PESEL length')

    def validate_update(self, obj: Dzialkowiec, data: dict):  # type: ignore[override]
        if 'kod_pocztowy' in data and not POSTAL_RE.match(data['kod_pocztowy']):
            raise ValidationError('Invalid postal code')
