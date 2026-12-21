from typing import Any

from src.models.data.column.column_type import ColumnType
from src.models.data.column.strategies.column_strategy import ColumnStrategy


class IgnoredColumn(ColumnStrategy):
    """
    Implements the strategy for handling an ignored column.

    Ignored columns are irrelevant for the calculation of the model.
    """

    @property
    def type(self) -> ColumnType:
        return ColumnType.IGNORED

    def get_state(self) -> dict[str, Any]:
        return {}

    @classmethod
    def from_state(cls, name: str, state: dict[str, Any]) -> ColumnStrategy:
        return IgnoredColumn(
            name=name,
        )
