from unittest.mock import Mock, patch

import pytest

from src.models.data.column.column_strategy_factory import ColumnStrategyFactory
from src.models.data.column.column_type import ColumnType
from src.models.data.parser.column_parser import ColumnParser


class TestColumnStrategyFactory:
    @pytest.fixture
    def mock_parser(self):
        return Mock(spec=ColumnParser)

    @patch("src.models.data.column.column_strategy_factory.BinaryInfluenceFactor")
    def test_create_strategy_binary(self, mock_binary_cls, mock_parser):
        """Test creation of BinaryInfluenceFactor."""
        strategy = ColumnStrategyFactory.create_strategy(
            name="Binary Col", column_type=ColumnType.BINARY, column_parser=mock_parser, column_index=0
        )

        mock_binary_cls.assert_called_once_with(name="Binary Col")
        assert strategy == mock_binary_cls.return_value

    @patch("src.models.data.column.column_strategy_factory.AvailabilityColumn")
    def test_create_strategy_availability(self, mock_avail_cls, mock_parser):
        """Test creation of AvailabilityColumn."""
        strategy = ColumnStrategyFactory.create_strategy(
            name="Avail Col", column_type=ColumnType.AVAILABILITY, column_parser=mock_parser, column_index=1
        )

        mock_avail_cls.assert_called_once_with(name="Avail Col")
        assert strategy == mock_avail_cls.return_value

    @patch("src.models.data.column.column_strategy_factory.IgnoredColumn")
    def test_create_strategy_ignored(self, mock_ignored_cls, mock_parser):
        """Test creation of IgnoredColumn."""
        strategy = ColumnStrategyFactory.create_strategy(
            name="Ignored Col", column_type=ColumnType.IGNORED, column_parser=mock_parser, column_index=2
        )

        mock_ignored_cls.assert_called_once_with(name="Ignored Col")
        assert strategy == mock_ignored_cls.return_value

    @patch("src.models.data.column.column_strategy_factory.NumericInfluenceFactor")
    def test_create_strategy_numeric(self, mock_numeric_cls, mock_parser):
        """Test creation of NumericInfluenceFactor with range reading."""
        mock_parser.read_numeric_range.return_value = (0, 100)

        strategy = ColumnStrategyFactory.create_strategy(
            name="Num Col", column_type=ColumnType.NUMERIC, column_parser=mock_parser, column_index=3
        )

        mock_parser.read_numeric_range.assert_called_once_with(3)
        mock_numeric_cls.assert_called_once_with(name="Num Col", value_range=(0, 100))
        assert strategy == mock_numeric_cls.return_value

    @patch("src.models.data.column.column_strategy_factory.CategoricalInfluenceFactor")
    def test_create_strategy_categorical(self, mock_cat_cls, mock_parser):
        """Test creation of CategoricalInfluenceFactor with unique values reading."""
        mock_parser.read_unique_values.return_value = ["A", "B"]

        strategy = ColumnStrategyFactory.create_strategy(
            name="Cat Col", column_type=ColumnType.CATEGORICAL, column_parser=mock_parser, column_index=4
        )

        mock_parser.read_unique_values.assert_called_once_with(4)
        # Check that unique_values is passed as a set
        mock_cat_cls.create.assert_called_once_with(name="Cat Col", unique_values={"A", "B"})
        assert strategy == mock_cat_cls.create.return_value

    @patch("src.models.data.column.column_strategy_factory.ChoiceColumn")
    def test_create_strategy_choice(self, mock_choice_cls, mock_parser):
        """Test creation of ChoiceColumn with unique values reading."""
        mock_parser.read_unique_values.return_value = ["X", "Y"]

        strategy = ColumnStrategyFactory.create_strategy(
            name="Choice Col", column_type=ColumnType.CHOICE, column_parser=mock_parser, column_index=5
        )

        mock_parser.read_unique_values.assert_called_once_with(5)
        call_args = mock_choice_cls.create.call_args
        assert call_args.kwargs["name"] == "Choice Col"
        assert call_args.kwargs["unique_values"] == {"X", "Y"}
        assert strategy == mock_choice_cls.create.return_value
