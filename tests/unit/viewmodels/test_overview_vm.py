from unittest.mock import MagicMock, patch

import pytest

from src.viewmodels.pages.overview_view_model import OverviewViewModel


@pytest.fixture
def mock_context():
    nav_manager = MagicMock()
    model_comm = MagicMock()

    mock_project = MagicMock()
    mock_services = MagicMock()

    model_comm.application_state.loaded_project = mock_project
    mock_project.latest_model.column_services = mock_services

    model_comm.column_data = MagicMock()
    model_comm.column_type_handler = MagicMock()

    vm = OverviewViewModel(navigation_manager=nav_manager, model_communicator=model_comm)

    return vm, model_comm, mock_services


@pytest.mark.skip("obsolete")  # TODO: new test for validate_navigation
def test_allow_next_page(mock_context):
    vm, _, _ = mock_context
    assert vm.allow_next_page() is True


def test_label_to_beta_parameters_logic(mock_context):
    vm, model_comm, _ = mock_context

    mock_label = MagicMock()
    mock_label.name = "Price_Label"

    model_comm.column_assigner.labels = [mock_label]

    mock_param1 = MagicMock()
    mock_param1.column_name = "beta_price_1"
    mock_param2 = MagicMock()
    mock_param2.column_name = "beta_price_2"

    vm._column_type_handler.beta_parameter_manager.single_beta_parameters = {mock_label: [mock_param1, mock_param2]}

    vm._clear_cache(vm._PROP_LABEL_TO_PARAMETER)

    result = vm.label_to_beta_parameters

    assert "Price_Label" in result
    assert result["Price_Label"] == ["beta_price_1", "beta_price_2"]


def test_constants_visibility(mock_context):
    vm, _, _ = mock_context
    assert vm.VIEW_MODEL_NAME == "Verification"
    assert vm.VIEW_MODEL_ROUTE_PATH == "overview"
