from nicegui import ui

from src.viewmodels.pages.data_load_view_model import DataLoadViewModel
from src.views.pages.navigable_page import NavigablePage


class DataLoadPage(NavigablePage):
    """
    The data validation page.

    This page allows users to:
    * Preview Data: Displays the imported table to verify that the file was read correctly.
    * Inspect Structure: Provides a visual check for column alignment and data integrity before further processing.
    * Configure Parser: Allows real-time adjustment of the CSV separator to fix parsing errors.
    """

    _PAGE_NAME = "Project created successfully"
    _PAGE_DESCRIPTION = "Check the table and continue to the next page for configuration if the parsing was correct."
    _PAGE_HELP = (
        "Your data was imported and is shown here as a preview.\n\n"
        "Check that the columns are aligned and the values look correct. If everything is in one column or "
        "the values are split wrongly, adjust the separator in the table header; the table updates immediately.\n\n"
        "The header shows the number of columns and rows. If the parsing is correct, continue with 'Next'."
    )
    _COLUMN_COUNT = "{} columns"
    _ROW_COUNT = "{} rows"
    _SEPARATOR_LABEL = "Separator"

    def __init__(self, view_model: DataLoadViewModel):
        self.view_model: DataLoadViewModel = view_model
        super().__init__(False, True)

    def create_ui(self):
        self._render_table_section()

    @ui.refreshable
    def _render_table_section(self):
        column_names = list(self.view_model.matrix.keys())
        column_count = self.view_model.column_count
        row_count = self.view_model.row_count

        grid_style = (
            f"display: grid; grid-template-columns: repeat({column_count}, minmax(180px, 1fr));"
            f"width: max-content; min-width: 100%;"
        )

        with ui.card().classes("table-card"):
            with ui.row().classes("table-overview"):
                ui.label(self.view_model.project_name).classes("text-app-secondary")
                with ui.row().classes("items-center gap-4 flex-nowrap"):
                    ui.label(self._COLUMN_COUNT.format(column_count)).classes("table-overview-label")
                    ui.label(self._ROW_COUNT.format(row_count)).classes("table-overview-label")
                    if self.view_model.is_separator_changeable():
                        ui.input(label=self._SEPARATOR_LABEL, value=self.view_model.separator).on(
                            "change", lambda e: self._handle_separator_change(e.args)
                        ).classes("input-base input-label w-48").props("prepend-inner-icon=o_view_column")

            with ui.column().classes("table-body overflow-auto w-full"):
                with ui.element("div").style(grid_style).classes("w-full"):
                    for col_name in column_names:
                        ui.label(str(col_name)).classes("table-cell table-cell-header")

                    actual_rows = len(next(iter(self.view_model.matrix.values()), []))
                    rows_to_show = min(actual_rows, self.view_model.NUMBER_ROWS_SHOWN_IN_THE_MATRIX)

                    for row_index in range(rows_to_show):
                        for col_name in column_names:
                            cell_content = self.view_model.matrix[col_name][row_index]
                            ui.label(str(cell_content)).classes("table-cell")

    def _handle_separator_change(self, new_separator: str):
        self.view_model.on_choose_separator(new_separator)
        self._render_table_section.refresh()
