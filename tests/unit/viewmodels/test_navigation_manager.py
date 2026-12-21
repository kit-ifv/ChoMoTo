from unittest.mock import MagicMock, patch

import pytest

from src.viewmodels.navigation_manager import NavigationManager


@pytest.fixture
def nav_manager():
    return NavigationManager()


@pytest.fixture
def mock_vms():
    vm1 = MagicMock()
    vm1.VIEW_MODEL_ROUTE_PATH = "page0"
    vm1.validate_navigation.return_value = None

    vm2 = MagicMock()
    vm2.VIEW_MODEL_ROUTE_PATH = "page1"
    vm2.validate_navigation.return_value = None

    settings_vm = MagicMock()
    settings_vm.VIEW_MODEL_ROUTE_PATH = "settings"

    auto_dcm_vm = MagicMock()

    return [vm1, vm2], settings_vm, auto_dcm_vm


class TestNavigationManager:

    def test_set_pipeline(self, nav_manager, mock_vms):
        pipeline, settings, auto_dcm = mock_vms
        nav_manager.set_pipeline(pipeline, settings, auto_dcm)

        assert nav_manager.pipeline == pipeline
        assert nav_manager.settings_vm == settings
        assert nav_manager.auto_dcm_vm == auto_dcm

    @patch("nicegui.ui.navigate")
    def test_navigation_success(self, mock_ui, nav_manager, mock_vms):
        pipeline, settings, auto_dcm = mock_vms
        nav_manager.set_pipeline(pipeline, settings, auto_dcm)

        result = nav_manager.next_page()
        assert result is None
        assert nav_manager.current_index == 1
        mock_ui.to.assert_called_with("page1")
        pipeline[1].update.assert_called_once()

        result = nav_manager.previous_page()
        assert result is None
        assert nav_manager.current_index == 0
        mock_ui.to.assert_called_with("page0")

    @patch("nicegui.ui.navigate")
    def test_navigation_boundaries(self, mock_ui, nav_manager, mock_vms):
        pipeline, settings, auto_dcm = mock_vms
        nav_manager.set_pipeline(pipeline, settings, auto_dcm)

        result = nav_manager.previous_page()
        assert result == nav_manager._ERROR_INVALID_PAGE_INDEX

        nav_manager.current_index = 1
        result = nav_manager.next_page()
        assert result == nav_manager._ERROR_INVALID_PAGE_INDEX

    @patch("nicegui.ui.navigate")
    def test_navigation_blocked_by_validation(self, mock_ui, nav_manager, mock_vms):
        pipeline, settings, auto_dcm = mock_vms
        nav_manager.set_pipeline(pipeline, settings, auto_dcm)

        pipeline[1].validate_navigation.return_value = "Missing Data"

        result = nav_manager.next_page()
        assert result == "Missing Data"
        assert nav_manager.current_index == 0
        mock_ui.to.assert_not_called()

    @patch("nicegui.ui.navigate")
    def test_to_current_page(self, mock_ui, nav_manager, mock_vms):
        pipeline, settings, auto_dcm = mock_vms
        nav_manager.set_pipeline(pipeline, settings, auto_dcm)

        with patch.object(nav_manager, "to_page") as mock_to_page:
            nav_manager.to_current_page()
            mock_to_page.assert_called_with(0)
