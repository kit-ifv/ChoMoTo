from nicegui import ui

from src.views.components.navbar import Navbar


class MainNavbar(Navbar):
    """
    Specific navbar implementation for all navigable pages.

    This class builds upon the base navbar to provide dynamic navigation links based on the application pipeline.
    It visualizes the current progress through the application's stages and provides a persistent link to the global
    settings.

    The navigation buttons are dynamically generated from the NavigationManager's pipeline, with visual highlighting
    for the currently active page.
    """

    _SAVE_PROJECT_BUTTON = "Save project"
    _NAVIGATION_TITLE = "Navigation"
    _SETTINGS_BUTTON = "Settings"
    _AUTOMATIC_MODEL_BUTTON = "Auto-DCM"

    _SAVE_SUCCESS = "Project was saved successfully."
    _SAVE_FAIL = "Project could not be saved."

    def __init__(self, view_model):
        """
        Initializes the main navbar with navigation management logic.

        Extracts the navigation manager from the provided view model to access the application's pipeline structure
        before calling the base initialization.
        :param view_model: The view model associated with the current page, providing access to the navigation manager
            and routing actions.
        """

        self.navigation_manager = view_model._navigation_manager
        super().__init__(view_model)

    def create_buttons(self):
        ui.button(self._SAVE_PROJECT_BUTTON, icon="o_save", on_click=self._on_save_project).classes(
            "button-base button-navbar button-navbar-highlighted mt-6"
        )
        ui.button(self._CLOSE_PROJECT_BUTTON, icon="close", on_click=self.view_model.on_close_project).classes(
            "button-base button-navbar button-navbar-highlighted"
        )

        ui.label(self._NAVIGATION_TITLE).classes("pt-6")

        for index, view_model in enumerate(self.navigation_manager.pipeline):
            if index == 0:
                continue
            is_active = view_model.VIEW_MODEL_ROUTE_PATH == self.view_model.VIEW_MODEL_ROUTE_PATH

            button_classes = "button-base button-navbar"
            if is_active:
                button_classes += " button-navbar-active"

            button_text = f"{index}. {view_model.VIEW_MODEL_NAME}"
            ui.button(button_text, on_click=lambda i=index: self._on_to_page(i)).classes(button_classes)

        ui.button(self._AUTOMATIC_MODEL_BUTTON, icon="o_model_training", on_click=self._on_auto_dcm).classes(
            "button-base button-navbar mt-6"
        )

        ui.space()

        ui.button(self._SETTINGS_BUTTON, icon="o_settings", on_click=self.view_model.on_settings).classes(
            "button-base button-navbar"
        )

    def _on_auto_dcm(self):
        _error_message = self.view_model.on_auto_dcm()

        if _error_message:
            ui.notify(_error_message, type="negative")

    def _on_to_page(self, page_index):
        _error_message = self.view_model.on_to_page(page_index)

        if _error_message:
            ui.notify(_error_message, type="negative")

    def _on_save_project(self):
        if self.view_model.on_save_project():
            ui.notify(self._SAVE_SUCCESS, type="positive")
        else:
            ui.notify(self._SAVE_FAIL, type="negative")
