from src.models.data.column.column_type import ColumnType
from src.models.data.column.strategies.availability_column import AvailabilityColumn


class TestAvailabilityColumn:
    def test_initialization(self):
        col = AvailabilityColumn(name="Avail")
        assert col.name == "Avail"
        assert col.type == ColumnType.AVAILABILITY

    def test_inheritance(self):
        col = AvailabilityColumn(name="Avail")
        # Ensure it behaves like a ColumnStrategy
        assert col.as_choice() is None
        assert col.as_influence_factor() is None
