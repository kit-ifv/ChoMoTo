from unittest.mock import MagicMock

import pytest

from src.viewmodels.pages.data_load_view_model import DataLoadViewModel


@pytest.fixture()
def comm_mock():
    comm_mock = MagicMock()

    return comm_mock


@pytest.fixture()
def viewmodel(comm_mock):
    return DataLoadViewModel(navigation_manager=MagicMock(), model_communicator=comm_mock)


def test_init(viewmodel):
    assert viewmodel.VIEW_MODEL_NAME == "Load project"
    assert viewmodel.column_count == 0


def test_update_data(viewmodel, comm_mock):
    mock_project = MagicMock()
    mock_columns = [MagicMock(), MagicMock()]

    comm_mock.application_state.loaded_project = mock_project
    comm_mock.column_data.columns = mock_columns
    viewmodel._reload_services = MagicMock()

    viewmodel.update()

    viewmodel._reload_services.assert_called_once()
    assert viewmodel.column_count == 2
    assert viewmodel._current_project == mock_project


def test_on_set_project_name(viewmodel):
    viewmodel._current_project = MagicMock()
    viewmodel.on_set_project_name("New Name")
    assert viewmodel.project_name == "New Name"


def test_on_set_model_description(viewmodel):
    viewmodel._current_project = MagicMock()
    viewmodel.on_set_model_description("New Description")
    assert viewmodel.project_description == "New Description"


def test_on_choose_separator(viewmodel):
    viewmodel._column_data.columns = []
    viewmodel._model_communicator.update_column_data_structure = MagicMock()

    _ = viewmodel.matrix

    assert "matrix" in viewmodel.__dict__

    viewmodel.on_choose_separator(";")

    viewmodel._model_communicator.update_column_data_structure.assert_called_once_with(separator=";")

    assert "matrix" not in viewmodel.__dict__


# TODO: Tests for properties
