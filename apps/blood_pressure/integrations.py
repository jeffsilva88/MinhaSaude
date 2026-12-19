from datetime import datetime
from typing import Protocol


class MedicationHistory(Protocol):
    """Contrato pendente do serviço de medicamentos da Sprint 12."""

    def medications(
        self, profile_id: int, at: datetime
    ) -> list[tuple[str, str, datetime]]: ...
