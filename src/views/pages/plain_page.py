from abc import ABC, abstractmethod

from src.views.pages.page import Page


class PlainPage(Page, ABC):
    """
    A minimalist page blueprint for layouts without standard navigation elements.

    This class serves as a base for pages that do not require the global sidebar or the standardized navigation footer
    (e.g., start screen, settings page). It provides a clean slate while maintaining consistency with the application's
    page lifecycle.
    """

    def __init__(self):
        """
        Initializes the plain page instance and triggers the base initialization.
        """

        super().__init__()

    @abstractmethod
    def create_ui(self):
        pass
