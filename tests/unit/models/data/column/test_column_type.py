import pytest

from src.models.data.column.column_type import ColumnType


class TestColumnType:
    @pytest.mark.parametrize(
        "initial_type, target_type, expected",
        [
            # BINARY initial
            (ColumnType.BINARY, ColumnType.BINARY, True),
            (ColumnType.BINARY, ColumnType.NUMERIC, True),
            (ColumnType.BINARY, ColumnType.CATEGORICAL, True),
            (ColumnType.BINARY, ColumnType.CHOICE, True),
            (ColumnType.BINARY, ColumnType.AVAILABILITY, True),
            (ColumnType.BINARY, ColumnType.IGNORED, True),
            # NUMERIC initial
            (ColumnType.NUMERIC, ColumnType.BINARY, False),
            (ColumnType.NUMERIC, ColumnType.NUMERIC, True),
            (ColumnType.NUMERIC, ColumnType.CATEGORICAL, True),
            (ColumnType.NUMERIC, ColumnType.CHOICE, True),
            (ColumnType.NUMERIC, ColumnType.AVAILABILITY, False),
            (ColumnType.NUMERIC, ColumnType.IGNORED, True),
            # CATEGORICAL initial
            (ColumnType.CATEGORICAL, ColumnType.BINARY, False),
            (ColumnType.CATEGORICAL, ColumnType.NUMERIC, False),
            (ColumnType.CATEGORICAL, ColumnType.CATEGORICAL, True),
            (ColumnType.CATEGORICAL, ColumnType.CHOICE, True),
            (ColumnType.CATEGORICAL, ColumnType.AVAILABILITY, False),
            (ColumnType.CATEGORICAL, ColumnType.IGNORED, True),
        ],
    )
    def test_is_compatible_with(self, initial_type, target_type, expected):
        """
        Tests the is_compatible_with method of ColumnType.
        Verifies that:
        - BINARY/AVAILABILITY targets require BINARY initial data.
        - NUMERIC target requires NUMERIC or BINARY initial data.
        - Other targets allow any initial data.
        """
        assert target_type.is_compatible_with(initial_type) == expected


def test_from_name_success():
    assert ColumnType.get_column_type_by_name("Binary") == ColumnType.BINARY
    assert ColumnType.get_column_type_by_name("Numeric") == ColumnType.NUMERIC
    assert ColumnType.get_column_type_by_name("Categorical") == ColumnType.CATEGORICAL
    assert ColumnType.get_column_type_by_name("Choice") == ColumnType.CHOICE
    assert ColumnType.get_column_type_by_name("Availability") == ColumnType.AVAILABILITY
    assert ColumnType.get_column_type_by_name("Ignored") == ColumnType.IGNORED
    assert ColumnType.get_column_type_by_name("Person ID") == ColumnType.PERSON_ID
    assert ColumnType.get_column_type_by_name("WHATERVER") is None
