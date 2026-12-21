from unittest.mock import Mock, patch

import pytest

from src.models.data.column.column_data import ColumnData
from src.models.data.column.column_type import ColumnType
from src.models.data.parser.column_parser import ColumnParser


class TestColumnData:
    @pytest.fixture
    def mock_parser(self):
        parser = Mock(spec=ColumnParser)
        parser.column_count = 3
        return parser

    @pytest.fixture
    def mock_column_create(self):
        with patch("src.models.data.column.column_data.Column.create") as mock_create:
            yield mock_create

    def test_init(self, mock_parser, mock_column_create):
        """
        Tests that __init__ creates the correct number of Column instances.
        """
        # Setup mock columns to be returned by constructor
        col1 = Mock()
        col2 = Mock()
        col3 = Mock()
        mock_column_create.side_effect = [col1, col2, col3]

        column_data = ColumnData.create(column_parser=mock_parser)

        assert len(column_data.columns) == 3
        assert column_data.columns == [col1, col2, col3]

        # Verify calls to Column constructor
        assert mock_column_create.call_count == 3
        mock_column_create.assert_any_call(index=0, column_parser=mock_parser)
        mock_column_create.assert_any_call(index=1, column_parser=mock_parser)
        mock_column_create.assert_any_call(index=2, column_parser=mock_parser)

    def test_get_columns_by_type(self, mock_parser, mock_column_create):
        """
        Tests filtering columns by type.
        """
        # Create mock columns with specific strategies
        col_numeric = Mock()
        col_numeric.column_strategy.type = ColumnType.NUMERIC

        col_categorical = Mock()
        col_categorical.column_strategy.type = ColumnType.CATEGORICAL

        col_numeric_2 = Mock()
        col_numeric_2.column_strategy.type = ColumnType.NUMERIC

        mock_column_create.side_effect = [col_numeric, col_categorical, col_numeric_2]

        column_data = ColumnData.create(column_parser=mock_parser)

        # Filter for NUMERIC
        numeric_cols = column_data.get_columns_by_type(ColumnType.NUMERIC)
        assert len(numeric_cols) == 2
        assert col_numeric in numeric_cols
        assert col_numeric_2 in numeric_cols
        assert col_categorical not in numeric_cols

        # Filter for CATEGORICAL
        categorical_cols = column_data.get_columns_by_type(ColumnType.CATEGORICAL)
        assert len(categorical_cols) == 1
        assert categorical_cols[0] == col_categorical

        # Filter for BINARY (none)
        binary_cols = column_data.get_columns_by_type(ColumnType.BINARY)
        assert len(binary_cols) == 0

    def test_get_choice_column_found(self, mock_parser, mock_column_create):
        """
        Tests retrieving the choice column when it exists.
        """
        col_numeric = Mock()
        col_numeric.column_strategy.type = ColumnType.NUMERIC

        col_choice = Mock()
        col_choice.column_strategy.type = ColumnType.CHOICE
        mock_choice_strategy = Mock()
        col_choice.column_strategy.as_choice.return_value = mock_choice_strategy

        col_other = Mock()
        col_other.column_strategy.type = ColumnType.IGNORED

        mock_column_create.side_effect = [col_numeric, col_choice, col_other]

        column_data = ColumnData.create(column_parser=mock_parser)

        result = column_data.get_choice_column()

        assert result == mock_choice_strategy
        col_choice.column_strategy.as_choice.assert_called_once()

    def test_get_choice_column_not_found(self, mock_parser, mock_column_create):
        """
        Tests retrieving the choice column when it does not exist.
        """
        col1 = Mock()
        col1.column_strategy.type = ColumnType.NUMERIC

        col2 = Mock()
        col2.column_strategy.type = ColumnType.CATEGORICAL

        col3 = Mock()
        col3.column_strategy.type = ColumnType.IGNORED

        mock_column_create.side_effect = [col1, col2, col3]

        column_data = ColumnData.create(column_parser=mock_parser)

        result = column_data.get_choice_column()

        assert result is None
