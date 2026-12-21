from abc import ABC, abstractmethod


class Page(ABC):
    """
    The fundamental abstract base class for all pages in the application.

    This class defines the essential contract for any UI page. It ensures a consistent initialization pattern and
    enforces the implementation of the core UI rendering logic through the mandatory create_ui method.

    Inheritance Hierarchy:
    - Page (Root)
        - PlainPage (For simple, non-navigable layouts)
        - NavigablePage (For workflow-based layouts with sidebar and navigation)
    """

    def __init__(self):
        """
        Initializes the page instance.
        """

        pass

    @abstractmethod
    def create_ui(self):
        """
        Abstract method to define the user interface components.

        Subclasses must override this method to build the specific
        layout and widgets for the page using NiceGUI elements.
        """
        pass
