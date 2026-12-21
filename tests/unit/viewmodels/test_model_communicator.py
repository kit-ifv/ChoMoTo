from unittest.mock import MagicMock

import pytest

from src.viewmodels.model_communicator import ModelCommunicator


@pytest.fixture
def mock_app_state():
    state = MagicMock()
    project = MagicMock()
    model = MagicMock()
    project.latest_model = model
    state.loaded_project = project
    return state


@pytest.fixture
def mock_service():
    service = MagicMock()
    return service


class TestModelCommunicator:

    def test_init_with_project(self, mock_app_state, mock_service):
        communicator = ModelCommunicator(application_state=mock_app_state, column_service=mock_service)
        assert communicator._current_model == mock_app_state.loaded_project.latest_model

    def test_init_without_project(self, mock_service):
        state = MagicMock()
        state.loaded_project = None
        communicator = ModelCommunicator(application_state=state, column_service=mock_service)
        assert not hasattr(communicator, "_current_model")

    def test_reload_with_project(self, mock_app_state, mock_service):
        communicator = ModelCommunicator(application_state=mock_app_state, column_service=mock_service)

        new_service = MagicMock()
        communicator.reload(new_service)

        assert communicator.column_service == new_service
        assert communicator._current_model == mock_app_state.loaded_project.latest_model

    def test_reload_without_project(self, mock_service):
        state = MagicMock()
        state.loaded_project = None
        communicator = ModelCommunicator(application_state=state, column_service=mock_service)

        new_service = MagicMock()
        communicator.reload(new_service)
        assert communicator.column_service == new_service

    def test_properties(self, mock_app_state, mock_service):
        communicator = ModelCommunicator(application_state=mock_app_state, column_service=mock_service)

        assert communicator.application_state == mock_app_state
        assert communicator.column_service == mock_service
        assert communicator.automatic_column_assigner == mock_service.automatic_column_assigner
        assert communicator.column_assigner == mock_service.column_assigner
        assert communicator.column_type_handler == mock_service.type_handler
        assert communicator.beta_parameter_manager == mock_service.beta_parameter_proxy
        assert communicator.column_data == mock_service.column_data
        assert communicator.model_result == mock_app_state.loaded_project.latest_model.model_result

    def test_update_column_data_structure(self, mock_app_state, mock_service):
        communicator = ModelCommunicator(application_state=mock_app_state, column_service=mock_service)
        model = mock_app_state.loaded_project.latest_model
        model.survey_data_path = "/path/to/data.csv"

        communicator.update_column_data_structure(";")

        model.update_column_data_structure.assert_called_with(separator=";", path="/path/to/data.csv")
