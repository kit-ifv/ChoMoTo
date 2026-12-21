from typing import Any

from src.models.data.column.column_type import ColumnType
from src.models.data.column.strategies.column_strategy import ColumnStrategy


class PersonIDColumn(ColumnStrategy):
    """
    Implements the strategy for handling a person ID column.
    """

    def get_state(self) -> dict[str, Any]:
        return {}

    @classmethod
    def from_state(cls, name: str, state: dict[str, Any]) -> ColumnStrategy:
        return PersonIDColumn(name=name)

    @property
    def type(self) -> ColumnType:
        return ColumnType.PERSON_ID
