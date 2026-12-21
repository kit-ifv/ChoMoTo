from src.models.data.column.column_type import ColumnType
from src.models.data.column.strategies.ignored_column import IgnoredColumn


class TestIgnoredColumn:
    def test_initialization(self):
        col = IgnoredColumn(name="Ignored")
        assert col.name == "Ignored"
        assert col.type == ColumnType.IGNORED

    def test_inheritance(self):
        col = IgnoredColumn(name="Ignored")
        assert col.as_choice() is None
        assert col.as_influence_factor() is None
