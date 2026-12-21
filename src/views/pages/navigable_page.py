from abc import ABC, abstractmethod

from nicegui import ui

from src.viewmodels.navigable_view_model import NavigableViewModel
from src.views.components.main_navbar import MainNavbar
from src.views.pages.page import Page


class NavigablePage(Page, ABC):
    _PREVIOUS_PAGE = "Back"
    _NEXT_PAGE = "Next"

    # Muss von jeder Unterklasse überschrieben werden
    _PAGE_NAME: str = ""
    _PAGE_DESCRIPTION: str = ""
    _PAGE_HELP: str = ""  # ausführliche Seitenerklärung (Tooltip)

    view_model: "NavigableViewModel"
    navbar: MainNavbar
    show_previous: bool
    show_next: bool

    def __init__(self, show_previous=True, show_next=True):
        super().__init__()
        self.show_previous = show_previous
        self.show_next = show_next
        with ui.row().classes("w-screen h-screen gap-2"):
            MainNavbar(self.view_model)

            with ui.column().classes("page-container"):
                self.render_header()
                self.create_ui()
                self.render_footer()

    @abstractmethod
    def create_ui(self):
        pass

    def render_header(self):
        """
        Renders the standardized page header: name, short description and a help icon.

        Hovering over the help icon shows the detailed page explanation (_PAGE_HELP).
        Subclasses can add controls on the right side by overriding `create_header_actions`.
        """
        with ui.element("div").classes("w-full flex flex-row justify-between items-center"):
            with ui.element("div").classes("flex flex-col items-start"):
                with ui.element("div").classes("flex flex-row items-center gap-2"):
                    ui.label(self._PAGE_NAME).classes("text-xl font-bold")
                    if self._PAGE_HELP:
                        with ui.icon("o_help_outline", color="grey").classes("cursor-pointer text-xl"):
                            with ui.tooltip().classes("bg-app-secondary-grey text-sm max-w-md"):
                                ui.label(self._PAGE_HELP).classes("whitespace-pre-line")
                ui.label(self._PAGE_DESCRIPTION).classes("text-sm text-app-primary-grey")

            with ui.element("div").classes("flex flex-row items-center gap-4"):
                self.create_header_actions()

    def create_header_actions(self):
        """Optional hook: widgets shown on the right side of the header."""
        pass

    def render_footer(self):
        """
        Renders the standardized navigation footer at the bottom of the page.

        This method generates a row containing the "Back" and "Next" buttons based on the visibility flags set during
        the initialization. The buttons are automatically linked to the view model's navigation logic to handle state
        transitions between different stages of the application.

        The visibility of each button can be toggled via:
        - self.show_previous: Controls the "Back" button.
        - self.show_next: Controls the "Next" button.
        """

        with ui.row().classes("page-footer"):
            with ui.element("div").classes("flex justify-start gap-4"):
                self.create_footer()
            with ui.element("div").classes("flex justify-end gap-4"):
                if self.show_previous:
                    ui.button(self._PREVIOUS_PAGE, on_click=self._on_previous_page).classes(
                        "button-base button-primary"
                    ).bind_enabled_from(self.view_model, "is_navigation_allowed")
                    with ui.tooltip().bind_visibility_from(
                        self.view_model, "is_navigation_allowed", backward=lambda x: not x
                    ):
                        ui.label().bind_text_from(self.view_model, "navigation_message")
                if self.show_next:
                    ui.button(self._NEXT_PAGE, on_click=self._on_next_page).classes("button-base button-primary")

    def create_footer(self):  #
        pass

    def _on_previous_page(self):
        _error_message = self.view_model.on_previous_page()

        if _error_message:
            ui.notify(_error_message, type="negative")

    def _on_next_page(self):
        _error_message = self.view_model.on_next_page()

        if _error_message is not None:
            print("Error")
            ui.notify(_error_message, type="negative")
