from unittest.mock import Mock, patch

import pytest

from src.models.data.column.column import Column
from src.models.data.column.column_type import ColumnType
from src.models.data.column.strategies.column_strategy import ColumnStrategy
from src.models.data.parser.column_parser import ColumnParser


class TestColumn:
    @pytest.fixture
    def mock_parser(self):
        parser = Mock(spec=ColumnParser)
        # Setup default behaviors
        parser.read_header.return_value = "Test Column"
        parser.read_column_type.return_value = ColumnType.NUMERIC
        parser.read_unique_values.return_value = ["1", "2", "3"]
        return parser

    @pytest.fixture
    def mock_strategy_factory(self):
        with patch("src.models.data.column.column.ColumnStrategyFactory") as factory:
            yield factory

    def test_init(self, mock_parser, mock_strategy_factory):
        """
        Tests that __init__ correctly initializes the column, reading header and type,
        and creating the initial strategy.
        """
        mock_strategy = Mock(spec=ColumnStrategy)
        mock_strategy_factory.create_strategy.return_value = mock_strategy

        column = Column.create(index=0, column_parser=mock_parser)

        assert column._index == 0
        assert column._column_parser == mock_parser
        assert column._initial_column_type == ColumnType.NUMERIC
        assert column.column_strategy == mock_strategy

        mock_parser.read_column_type.assert_called_once_with(0)
        mock_parser.read_header.assert_called_once_with(0)
        mock_strategy_factory.create_strategy.assert_called_once_with(
            name="Test Column", column_type=ColumnType.NUMERIC, column_parser=mock_parser, column_index=0
        )

    def test_load_values(self, mock_parser, mock_strategy_factory):
        """
        Tests that load_values delegates to the parser.
        """
        # Ensure create_strategy returns a mock to avoid issues during init
        mock_strategy_factory.create_strategy.return_value = Mock(spec=ColumnStrategy)

        column = Column.create(index=1, column_parser=mock_parser)
        mock_parser.read_column_entries.return_value = ["1", "2", "3"]

        values = column.load_values(amount=3)

        assert values == ["1", "2", "3"]
        mock_parser.read_column_entries.assert_called_once_with(index=1, amount=3)

    def test_convert_to_success(self, mock_parser, mock_strategy_factory):
        """
        Tests successful conversion to a compatible and different type.
        """
        # Initial type NUMERIC
        mock_parser.read_column_type.return_value = ColumnType.NUMERIC

        # Initial strategy
        initial_strategy = Mock(spec=ColumnStrategy)
        initial_strategy.type = ColumnType.NUMERIC  # Current type
        initial_strategy.name = "Test Column"

        # New strategy
        new_strategy = Mock(spec=ColumnStrategy)

        # Setup factory to return initial then new strategy
        mock_strategy_factory.create_strategy.side_effect = [initial_strategy, new_strategy]

        column = Column.create(index=0, column_parser=mock_parser)

        # Attempt convert to IGNORED (compatible with any)
        column.convert_to(ColumnType.IGNORED)

        assert column.column_strategy == new_strategy

        # Verify factory called for conversion
        mock_strategy_factory.create_strategy.assert_called_with(
            name="Test Column", column_type=ColumnType.IGNORED, column_parser=mock_parser, column_index=0
        )

    def test_get_possible_conversions(self, mock_parser, mock_strategy_factory):
        """
        Tests get_possible_conversions returns correct set based on initial type.
        """
        # Setup mocks for init
        mock_strategy_factory.create_strategy.return_value = Mock(spec=ColumnStrategy)

        # Test with NUMERIC initial type
        mock_parser.read_column_type.return_value = ColumnType.NUMERIC
        column = Column.create(index=0, column_parser=mock_parser)

        possible = column.get_possible_conversions()

        # NUMERIC is compatible with: NUMERIC, CATEGORICAL, CHOICE, IGNORED.
        # NOT compatible with: BINARY, AVAILABILITY (require BINARY initial)

        assert ColumnType.NUMERIC in possible
        assert ColumnType.CATEGORICAL in possible
        assert ColumnType.CHOICE in possible
        assert ColumnType.IGNORED in possible
        assert ColumnType.BINARY not in possible
        assert ColumnType.AVAILABILITY not in possible

        # Test with BINARY initial type
        mock_parser.read_column_type.return_value = ColumnType.BINARY
        # Re-init column or patch property? Better new instance
        column_bin = Column.create(index=0, column_parser=mock_parser)

        possible_bin = column_bin.get_possible_conversions()
        # BINARY is compatible with ALL
        assert len(possible_bin) == len(ColumnType)
