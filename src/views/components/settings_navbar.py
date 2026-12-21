from nicegui import ui

from src.views.components.navbar import Navbar


class SettingsNavbar(Navbar):
    """
    Specific navbar implementation for the page.

    Unlike the dynamic MainNavbar, this class provides a simplified navigation structure made specifically for the
    settings workspace. It retains the global project management actions inherited from the Navbar base class while
    focusing the user's attention on settings-related navigation.
    """

    _SAVE_SETTINGS_BUTTON = "Save settings"
    _NAVIGATION_TITLE = "Navigation"
    _SETTINGS_NAVIGATION = "1. Settings"

    _SAVE_SUCCESS = "Settings were saved successfully."
    _SAVE_FAIL = "Settings could not be saved."

    def __init__(self, view_model):
        """
        Initializes the settings navbar.
        :param view_model: The SettingsViewModel responsible for handling project actions and navigation logic for this
        view.
        """

        super().__init__(view_model)

    def create_buttons(self):
        ui.button(self._SAVE_SETTINGS_BUTTON, icon="o_save", on_click=self._on_save_settings).classes(
            "button-base button-navbar button-navbar-highlighted mt-6"
        )

        ui.label(self._NAVIGATION_TITLE).classes("pt-6")
        ui.button(self._SETTINGS_NAVIGATION).classes("button-base button-navbar button-navbar-active")

    def _on_save_settings(self):
        if self.view_model.on_save_settings():
            ui.notify(self._SAVE_SUCCESS, type="positive")
        else:
            ui.notify(self._SAVE_FAIL, type="negative")
