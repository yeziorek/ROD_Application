from __future__ import annotations
from rod_manager.services.base import CRUDService, ValidationError
from rod_manager.domain.models import Dzialka

class PlotsService(CRUDService[Dzialka]):
    def validate_create(self, data: dict):  # type: ignore[override]
        if len(data.get('numer','')) == 0:
            raise ValidationError('Plot numer required')
        if not isinstance(data.get('rozmiar'), int) or data['rozmiar'] <= 0:
            raise ValidationError('rozmiar must be positive int')

    def validate_update(self, obj: Dzialka, data: dict):  # type: ignore[override]
        if 'rozmiar' in data and (not isinstance(data['rozmiar'], int) or data['rozmiar'] <= 0):
            raise ValidationError('rozmiar must be positive int')
