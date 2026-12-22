from typing import Protocol, cast

from nicegui import ui

from src.viewmodels.pages.reference_view_model import ReferenceViewModel
from src.views.pages.navigable_page import NavigablePage


class RefreshableRow(Protocol):
    """Protocol for a callable NiceGUI refreshable row."""

    def __call__(self) -> None: ...
    def refresh(self) -> None: ...


class ReferencePage(NavigablePage):
    """
    The reference selection page.

    This page enables the definition of reference categories:
    * Categorical Overview: Displays all identified categorical influence
      factors within the current project.
    * Reference Selection: Provides a dropdown menu for each categorical
      factor to select exactly one category as reference.
    """

    _PAGE_NAME = "Reference"
    _PAGE_DESCRIPTION = "Choose a reference for every category."
    _PAGE_HELP = (
        "Choose one reference category for every categorical influence factor.\n\n"
        "The reference category serves as the baseline; the model estimates the effect of all other "
        "categories relative to it.\n"
        "- Dropdown: select the reference value for each factor. The number of unique values is shown "
        "below the dropdown.\n"
        "- Easy Select: automatically chooses the most frequently occurring value in the dataset "
        "as the reference-value for each category.\n"
        "- Eye icon: ignores a factor so it is excluded from further processing.\n\n"
        "To go further: choose a reference value for every categorical influence factor."
    )
    _EMPTY_ERROR = "No columns were selected as categorical datatype."
    _EASY_SELECT_DESC = ("Automatically chooses the most frequently occurring value in the dataset "
                         "as the reference-value for each category.")

    def __init__(self, view_model: ReferenceViewModel):
        self.view_model: ReferenceViewModel = view_model
        self._row_refreshers: dict[str, RefreshableRow] = {}
        super().__init__()

    def create_ui(self):
        self._build_dropdowns()

        with ui.row().classes("w-full justify-center mt-12"):
            ui.button(
                "Easy Select",
                on_click=self._on_easy_select,
            ).tooltip(
                self._EASY_SELECT_DESC
            ).classes("btn-base button-primary")

    @ui.refreshable
    def _build_dropdowns(self):
        self._row_refreshers.clear()

        if not self.view_model.columns_to_categories:
            ui.label(self._EMPTY_ERROR).classes("mt-6 text-app-secondary-grey")
            return

        with ui.row().classes("w-full gap-6 mt-6 items-start"):
            for col_name, categories in self.view_model.columns_to_categories.items():
                col_id = self.view_model.columns_to_ids.get(col_name)
                self._create_row(col_name, col_id, categories)

    def _create_row(
        self,
        col_name: str,
        col_id: int,
        categories: list[str],
    ):
        """Creates a dropdown row with its own independent refreshable target."""

        @ui.refreshable
        def row():
            current_reference = self.view_model.columns_to_references.get(col_name)

            with ui.column().classes("gap-1 items-start p-3 border rounded-lg"):
                with ui.row().classes("w-full items-center gap-2 no-wrap"):
                    ui.select(
                        options=categories,
                        value=current_reference,
                        on_change=lambda e: self._on_set_reference(col_id, col_name, e.value),
                        label=col_name,
                    ).props(
                        "stack-label " "dropdown-icon='keyboard_arrow_down' " "popup-content-class='select-menu-base'"
                    ).classes(
                        "select-base select-reference cursor-pointer"
                    )

                    ui.button(
                        icon="visibility_off",
                        on_click=lambda: self._on_ignore_factor(col_id),
                    ).props(
                        "flat round dense color=grey"
                    ).tooltip("Ignore this factor")

                ui.label(f"Number of unique values: {len(categories)}").classes("text-app-secondary-grey text-sm")

        row()
        self._row_refreshers[col_name] = cast(
            RefreshableRow,
            cast(object, row),
        )

    def _on_set_reference(
        self,
        column_id: int,
        col_name: str,
        value: str,
    ):
        self.view_model.on_set_reference(column_id, value)

        refresher = self._row_refreshers.get(col_name)
        if refresher is not None:
            refresher.refresh()

    def _on_easy_select(self):
        self.view_model.on_easy_select()
        self._build_dropdowns.refresh()

    def _on_ignore_factor(self, column_id: int):
        self.view_model.on_ignore_factor(column_id)
        self._build_dropdowns.refresh()
