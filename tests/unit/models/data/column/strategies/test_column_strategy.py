from typing import Any

from src.models.data.column.column_type import ColumnType
from src.models.data.column.strategies.column_strategy import ColumnStrategy


class TestColumnStrategy:
    """
    Since ColumnStrategy is an abstract base class, we need to create a concrete
    implementation to test its concrete methods.
    """

    class ConcreteColumnStrategy(ColumnStrategy):
        def get_state(self) -> dict[str, Any]:
            pass

        @classmethod
        def from_state(cls, name: str, state: dict[str, Any]) -> ColumnStrategy:
            pass

        @property
        def type(self) -> ColumnType:
            # Calling super().type to cover the 'pass' in the base class
            super().type
            return ColumnType.NUMERIC

    def test_init_and_properties(self):
        strategy = self.ConcreteColumnStrategy(name="Test Strategy")
        assert strategy.name == "Test Strategy"
        assert strategy.type == ColumnType.NUMERIC

    def test_default_methods(self):
        """Test default return values for type-casting methods."""
        strategy = self.ConcreteColumnStrategy(name="Test Strategy")

        assert strategy.as_choice() is None
        assert strategy.as_influence_factor() is None
        assert strategy.as_binary() is None
        assert strategy.as_numeric() is None
        assert strategy.as_categorical() is None
