from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.viewmodels.navigation_manager import NavigationManager
from .model_communicator import ModelCommunicator


class NavigableViewModel(ABC):
    """This abstract class represents a view model for a blank page with a navigation overlay.

    _navigation_manager: "NavigationManager"
    All page's view models except for settings and start page will be inheriting from this class.
    This class implement the event handlers for all buttons of the navigation overlay.
    """

    def __init__(self, *, navigation_manager: NavigationManager, model_communicator: ModelCommunicator):
        """This method initializes a view model of a blank page.

        :param model_communicator: the model communicator, used to get access to the needed column services.
        """
        self._navigation_manager = navigation_manager
        self._model_communicator = model_communicator
        self._application_state = model_communicator.application_state

    @abstractmethod
    def update(self):
        """This method updates the data needed for data-binding with the frontend."""

    def _clear_cache(self, *properties: str) -> None:
        for attr in properties:
            if hasattr(self, attr):
                delattr(self, attr)

    @abstractmethod
    def validate_navigation(self) -> str | None:
        """This method returns if the page is reachable at this point of user interaction or not.

        :return: None, if the page is reachable at this point of user interaction and an error message as
        string otherwise.
        """

    @property
    def is_navigation_allowed(self) -> bool:
        """
        This property returns if the page is reachable at this point of user interaction or not.

        :return: True, if the page is reachable, False otherwise.
        """
        return self.validate_navigation() is None

    @property
    def navigation_message(self) -> str:
        """
        This property returns an error message if the navigation is not allowed.

        :return: The error message.
        """
        return self.validate_navigation() or ""

    def on_next_page(self) -> str | None:
        """
        This method handles the event of moving to the next page of the user interaction.
        :return: None, if the navigation was successful, an error message as string otherwise.
        """
        return self._navigation_manager.next_page()

    def on_previous_page(self) -> str | None:
        """
        This method handles the event of moving back to the previous page of the user interaction.
        :return: None, if the navigation was successful, an error message as string otherwise.
        """
        return self._navigation_manager.previous_page()

    def on_to_page(self, page_index: int) -> str | None:
        """This method handles the event of jumping to the user-chosen page of the user interaction.

        :param page_index: the index of the page to jump to.
        :return: None, if the navigation was successful, an error message as string otherwise.
        """
        return self._navigation_manager.to_page(page_index=page_index)

    def on_settings(self):
        """This method handles the event of moving to the settings page."""
        self._navigation_manager.to_settings()

    def on_save_project(self) -> bool:
        """
        This method handles the event of saving the project.

        :return: True, if the project was saved successfully, False otherwise.
        """
        return self._application_state.save_project()

    def on_auto_dcm(self) -> str | None:
        return self._navigation_manager.to_auto_dcm()

    def on_close_project(self):
        """This method handles the event of closing the project."""
        self._application_state.save_project()
        self._application_state.loaded_project = None
        self._navigation_manager.to_page(0)
