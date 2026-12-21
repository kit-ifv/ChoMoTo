from abc import ABC, abstractmethod

from nicegui import ui


class Navbar(ABC):
    """
    Abstract base class for the application's sidebar navigation.

    This class defines the global layout and standard actions for the sidebar, such as project management controls
    (Save/Close), and ensures a consistent look and feel across different navigation contexts.
    """

    _NAVBAR_TITLE = "Chomoto"
    _SAVE_PROJECT_BUTTON = "Save project"
    _CLOSE_PROJECT_BUTTON = "Close project"

    def __init__(self, view_model):
        """
        Initializes the navbar and renders the common top-level elements.

        Sets up the vertical layout container and adds the application title alongside the project management buttons.

        :param view_model: The view model handling project-level actions and navigation state.
        """

        self.view_model = view_model
        with ui.column().classes("navbar"):
            ui.label(self._NAVBAR_TITLE).classes("font-bold text-xl")
            self.create_buttons()

    @abstractmethod
    def create_buttons(self):
        """
        Abstract method to be implemented by subclasses to add specific navigation links.

        This is where page-specific or context-specific buttons should be defined using NiceGUI components.
        """

        pass
