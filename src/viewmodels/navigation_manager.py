from nicegui import ui


class NavigationManager:
    """This class represents a navigation manager, a tool used to protect the
    order of the pages in the application and move between the pages safely.
    """

    _SETTINGS_INDEX = -1
    _AUTO_DCM_INDEX = -2

    _ERROR_INVALID_PAGE_INDEX = "This page is not a valid page."

    def __init__(self):
        """This method initializes a navigation manager object."""

        self.pipeline = []
        self.start_view_model = None
        self.settings_vm = None
        self.auto_dcm_vm = None
        self.current_index = 0
        self.last_page_index = 0

    def set_pipeline(self, view_models: list, settings_view_model, auto_dcm_vm):
        """This method sets the pipeline for the order of the navigation."""
        self.pipeline = view_models
        self.settings_vm = settings_view_model
        self.auto_dcm_vm = auto_dcm_vm

    def next_page(self) -> str | None:
        """This method moves to the next page in the order.

        :return: None, if moving was successful, an error message as string if moving to the next page isn't possible.
        """
        return self.to_page(self.current_index + 1)

    def previous_page(self) -> str | None:
        """This method moves to the previous page in the order.

        :return: None, if moving was successful, an error message as string if moving to the previous page isn't
        possible.
        """
        return self.to_page(self.current_index - 1)

    def to_page(self, page_index: int) -> str | None:
        """This method jumping to the chosen page in the order.

        :return: true, if jumping was successful, false if jumping to the given page isn't possible.
        """
        if 0 <= page_index < len(self.pipeline):
            target_vm = self.pipeline[page_index]
            target_vm.update()
            _reachable = target_vm.validate_navigation()
            if _reachable is None:
                self.current_index = page_index
                ui.navigate.to(target_vm.VIEW_MODEL_ROUTE_PATH)
                return None
            else:
                return _reachable
        return self._ERROR_INVALID_PAGE_INDEX

    def to_current_page(self):
        self.to_page(self.current_index)

    def to_settings(self):
        """This method moves to the settings page.

        :return: true, if moving was successful, false if moving to the settings isn't possible.
        """
        self.last_page_index = self.current_index
        self.current_index = self._SETTINGS_INDEX
        ui.navigate.to(self.settings_vm.VIEW_MODEL_ROUTE_PATH)
        self.settings_vm.update()

    def to_auto_dcm(self):
        self.last_page_index = self.current_index
        self.current_index = self._AUTO_DCM_INDEX
        ui.navigate.to(self.auto_dcm_vm.VIEW_MODEL_ROUTE_PATH)
        self.auto_dcm_vm.update()

    def exit_settings(self):
        """This method exits the settings page, and going back to last edited page."""
        if self.last_page_index >= 1:
            self.to_page(self.last_page_index)
        if self.last_page_index == self._AUTO_DCM_INDEX:
            ui.navigate.to(self.auto_dcm_vm.VIEW_MODEL_ROUTE_PATH)
        else:
            self.to_page(0)

    def reload_settings(self):
        ui.navigate.to(self.settings_vm.VIEW_MODEL_ROUTE_PATH)
        self.settings_vm.update()
