from unittest.mock import MagicMock

import pytest

from src.models.data.column.column_type import ColumnType
from src.viewmodels.pages.datatype_view_model import DatatypeViewModel


@pytest.fixture
def comm_mock():
    comm_mock = MagicMock()

    # Mock columns.
    mock_col1 = MagicMock()
    mock_col1.column_strategy.name = "Col1"
    mock_col1.column_strategy.type.value = "Categorial"
    mock_col1.index = 0
    mock_col1.load_values.return_value = ["pkv", "oev", "auto"]

    mock_col2 = MagicMock()
    mock_col2.column_strategy.name = "Col2"
    mock_col2.column_strategy.type.value = "Numeric"
    mock_col2.index = 1
    mock_col2.load_values.return_value = [4, 5, 6]

    comm_mock.column_data.columns = [mock_col1, mock_col2]
    comm_mock.column_type_handler.convert_type.return_value = True
    return comm_mock


@pytest.fixture
def viewmodel(comm_mock):
    return DatatypeViewModel(navigation_manager=MagicMock(), model_communicator=comm_mock)


def test_update_and_cached_properties(viewmodel, comm_mock):
    viewmodel.update()
    assert len(viewmodel.columns_to_column_ids) == 2

    column_to_column_type = viewmodel.columns_to_column_type
    assert column_to_column_type == {"Col1": "Categorial", "Col2": "Numeric"}

    columns_to_column_ids = viewmodel.columns_to_column_ids
    assert columns_to_column_ids == {"Col1": 0, "Col2": 1}

    matrix = viewmodel.matrix
    assert matrix == {"Col1": ["pkv", "oev", "auto"], "Col2": [4, 5, 6]}


def test_on_change_datatype_clears_cache(viewmodel):
    # Mocking the column.
    mock_col = MagicMock()
    mock_col.column_strategy.name = "Col1"
    mock_col.column_strategy.type = ColumnType.CATEGORICAL
    mock_col.index = 0
    mock_col.load_values.return_value = [1, 2, 3]

    viewmodel._column_data.columns = [mock_col]

    viewmodel._column_type_handler.convert_type = MagicMock(return_value=True)

    _ = viewmodel.columns_to_column_type
    _ = viewmodel.columns_to_numeric_range

    # Checking if the properties are cached
    assert "columns_to_column_type" in viewmodel.__dict__
    assert "columns_to_numeric_range" in viewmodel.__dict__

    viewmodel.on_change_datatype(column_id=0, new_datatype="Numeric")  # string, pasuje do mocka

    viewmodel._column_type_handler.convert_type.assert_called_once()

    # Checking if the properties cache is empty.
    assert "columns_to_column_type" not in viewmodel.__dict__
    assert "columns_to_numeric_range" not in viewmodel.__dict__


def test_on_change_datatype_fails(viewmodel):
    # Mocking the column.
    mock_col = MagicMock()
    mock_col.column_strategy.name = "Col1"
    mock_col.column_strategy.type = ColumnType.CATEGORICAL
    mock_col.index = 0
    mock_col.load_values.return_value = [1, 2, 3]

    viewmodel._column_data.columns = [mock_col]

    viewmodel._column_type_handler.convert_type = MagicMock(return_value=False)

    _ = viewmodel.columns_to_column_type
    _ = viewmodel.columns_to_numeric_range

    # Checking if the properties are cached
    assert "columns_to_column_type" in viewmodel.__dict__
    assert "columns_to_numeric_range" in viewmodel.__dict__

    viewmodel.on_change_datatype(column_id=0, new_datatype="Numeric")  # string, pasuje do mocka

    viewmodel._column_type_handler.convert_type.assert_called_once()

    # Checking if the properties are still cached.
    assert "columns_to_column_type" in viewmodel.__dict__
    assert "columns_to_numeric_range" in viewmodel.__dict__


# TODO: Tests for the properties
