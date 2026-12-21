from typing import Any

from src.models.data.column.column_type import ColumnType
from src.models.data.column.strategies.column_strategy import ColumnStrategy


class AvailabilityColumn(ColumnStrategy):
    """
    Implements the strategy for handling an availability column.

    Availability columns are assigned to a specific alternative and determine
    if that alternative is available in a choice situation.
    """

    @property
    def type(self) -> ColumnType:
        return ColumnType.AVAILABILITY

    def get_state(self) -> dict[str, Any]:
        return {}

    @classmethod
    def from_state(cls, name: str, state: dict[str, Any]) -> ColumnStrategy:
        return AvailabilityColumn(
            name=name,
        )
