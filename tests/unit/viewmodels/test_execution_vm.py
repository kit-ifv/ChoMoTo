import time
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.viewmodels.pages.execution_view_model import ExecutionViewModel


@pytest.fixture
def mock_nav():
    return MagicMock()


@pytest.fixture
def mock_comm():
    comm = MagicMock()
    project = MagicMock()
    project.name = "Test Project"
    comm.application_state.loaded_project = project
    comm.column_data = MagicMock()
    return comm


@pytest.fixture
def vm(mock_nav, mock_comm):
    return ExecutionViewModel(navigation_manager=mock_nav, model_communicator=mock_comm)


class TestExecutionViewModel:

    def test_initial_state(self, vm):
        assert vm.button_text == "Restart calculation"
        assert vm.is_running is False
        assert vm.formatted_time == "00:00"

    def test_formatted_time_logic(self, vm):
        # Case 1: Running
        vm.start_time = time.time() - 65
        vm.end_time = None
        assert vm.formatted_time == "01:05"

        # Case 2: Finished
        vm.end_time = vm.start_time + 125
        assert vm.formatted_time == "02:05"

    def test_validate_navigation_success(self, vm):
        vm._column_data.get_person_id_column.return_value = MagicMock()
        vm._column_data.get_choice_column.return_value = MagicMock()
        vm._column_data.get_choice_column().reference = MagicMock()
        vm._column_data.all_references_selected.return_value = True
        assert vm.validate_navigation() is None

    def test_validate_navigation_failures(self, vm, mock_comm):
        vm._current_project = MagicMock()
        assert vm.validate_navigation() == vm._ERROR_INVALID_PROJECT

        vm._current_project = mock_comm.application_state.loaded_project
        vm._current_project.name = None
        assert vm.validate_navigation() == vm._ERROR_MISSING_NAME

        vm._current_project.name = "Valid"
        vm._column_data = None
        assert vm.validate_navigation() == vm._ERROR_MISSING_DATA

        vm._column_data = MagicMock()
        vm._column_data.get_person_id_column.return_value = None
        assert vm.validate_navigation() == vm._ERROR_NO_PERSON_ID

        vm._column_data.get_person_id_column.return_value = MagicMock()
        vm._column_data.get_choice_column.return_value = None
        assert vm.validate_navigation() == vm._ERROR_NO_CHOICE

        choice_col = MagicMock()
        choice_col.reference = None
        vm._column_data.get_choice_column.return_value = choice_col
        assert vm.validate_navigation() == vm._ERROR_NO_REFERENCE

        choice_col.reference = MagicMock()
        vm._column_data.all_references_selected.return_value = False
        assert vm.validate_navigation() == vm._ERROR_NOT_ALL_REFERENCES

    @pytest.mark.asyncio
    async def test_on_start_execution_flow(self, vm):
        # Mocking execute to simulate the calculation returning a result
        mock_result = MagicMock()
        vm._current_project.model_calculator.execute = AsyncMock(return_value=mock_result)

        await vm.on_start_execution()

        assert vm.is_running is False
        assert vm.button_text == vm._RESTART_CALCULATION_TEXT
        assert vm._current_project.latest_model.model_result == mock_result

        await vm.on_start_execution()
        assert vm._current_project.model_calculator.execute.call_count == 2  # 1 on first pass + 1 on second pass

    def test_navigation_methods(self, vm, mock_nav):
        vm.on_show_results()
        mock_nav.next_page.assert_called_once()

        vm.on_adjust_parameters()
        mock_nav.to_page.assert_called_with(vm._INFLUENCE_FACTOR_PAGE_INDEX)

    def test_update_reloads_services(self, vm, mock_comm):
        latest_model = MagicMock()
        mock_comm.application_state.loaded_project.latest_model = latest_model

        vm.update()

        mock_comm.reload.assert_called_with(column_service=latest_model.column_services)
