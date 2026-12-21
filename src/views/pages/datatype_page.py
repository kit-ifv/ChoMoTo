from nicegui import ui

from src.viewmodels.pages.datatype_view_model import DatatypeViewModel
from src.views.pages.navigable_page import NavigablePage


class DataTypePage(NavigablePage):
    """
    The column configuration and data type page.

    This page enables the definition of data structures for each column:
    * Data Type Assignment: Allows users to categorize columns as Categorical, Numeric, or Binary via
        specialized dropdowns.
    * Person ID & Choice Mapping: Supports the designation of unique 'Person ID' and 'Choice' columns.
    * Dynamic Validation: Dropdown options are filtered to show only valid data types based on the column's
        underlying data.
    * Visibility Control: Features a toggle (eye icon) to exclude specific columns from further processing,
        allowing users to ignore irrelevant data.
    """

    _PAGE_NAME = "Datatypes"
    _PAGE_DESCRIPTION = (
        """Select the correct datatypes for each column or hide them to exclude them from further processing."""
    )
    _PAGE_HELP = (
        "Define the type of each column. "
        "Only types that are valid for the column's data are offered. For numeric columns, the info icon "
        "shows the value range.\n\n"
        "Person ID & Choice: assign the unique 'Person ID' and 'Choice' columns here as well.\n"
        "Hide columns: use the eye icon to exclude irrelevant columns from further processing.\n"
        "Search: use the search field at the top right to filter the columns.\n\n"
        "To go further: choose Person ID and Choice Column"
    )
    _IGNORED_COLUMN = "Ignored"
    _CATEGORICAL_COLUMN = "Categorical"
    _NUMERIC_COLUMN = "Numeric"
    _INITIAL_VALUE_PLACEHOLDER = ""

    _CHAR_WIDTH_PX = 9
    """Approximate pixel width per character for column sizing."""

    _CELL_PADDING_PX = 24
    """Horizontal padding added to each column beyond its content width."""

    _MIN_COLUMN_WIDTH_PX = 100
    """Minimum column width in pixels."""

    _MAX_COLUMN_WIDTH_PX = 320
    """Maximum width in pixels derived from data cell content only (header, type and range are never capped)."""

    _SELECT_CHROME_PX = 36
    """Pixels taken by the select's dropdown arrow and inner padding."""

    _INFO_ICON_RESERVE_PX = 30
    """Extra pixels reserved next to the type label for the numeric range info icon."""

    _HEADER_BUTTON_RESERVE_PX = 40
    """Extra pixels reserved in header for the visibility toggle button."""

    def __init__(self, view_model: DatatypeViewModel):
        self.view_model: DatatypeViewModel = view_model
        self._header_refreshables: dict = {}
        self._select_refreshables: dict = {}
        self._data_refreshables: dict = {}
        self._search_query: str = ""
        self._table_container = None
        super().__init__()

    def create_header_actions(self):
        self._render_search_bar()

    def create_ui(self):
        self._table_container = ui.element("div").classes("w-full")
        self._rebuild_table()

    def _compute_column_width(self, column_name: str) -> int:
        """
        Estimates the pixel width needed for a column based on its header and cell contents.

        :param column_name: The name of the column.
        :return: The estimated pixel width, clamped between min and max bounds.
        """
        values = self.view_model.matrix.get(column_name, [])
        longest_content = max(
            (len(str(v)) for v in values if v is not None),
            default=0,
        )
        # Data cells may be truncated by the max width; the header and the type selector never are.
        content_width = longest_content * self._CHAR_WIDTH_PX + self._CELL_PADDING_PX
        content_width = min(content_width, self._MAX_COLUMN_WIDTH_PX)

        required_width = max(
            self._compute_header_width(column_name),
            self._compute_select_width(column_name),
        )
        return max(self._MIN_COLUMN_WIDTH_PX, content_width, required_width)

    def _compute_header_width(self, column_name: str) -> int:
        """Width needed to show the whole column name plus the visibility toggle button."""
        return len(str(column_name)) * self._CHAR_WIDTH_PX + self._HEADER_BUTTON_RESERVE_PX + self._CELL_PADDING_PX

    def _compute_select_width(self, column_name: str) -> int:
        """
        Width needed to show the whole datatype (every selectable option, so the dropdown never clips
        a label), and for numeric columns also the info icon and the whole value range.
        """
        options = list(self.view_model.columns_to_possible_conversions.get(column_name) or [])
        current_type = self.view_model.columns_to_column_type.get(column_name)
        if current_type:
            options.append(current_type)
        longest_type = max((len(str(o)) for o in options), default=len(self._IGNORED_COLUMN))
        width = longest_type * self._CHAR_WIDTH_PX + self._SELECT_CHROME_PX + self._CELL_PADDING_PX

        if self._NUMERIC_COLUMN in options:
            range_text = self.view_model.columns_to_numeric_range.get(column_name, "0 - 100")
            range_width = len(f"Range: {range_text}") * self._CHAR_WIDTH_PX + self._CELL_PADDING_PX
            width = max(width + self._INFO_ICON_RESERVE_PX, range_width)
        return width

    def _render_search_bar(self):
        with ui.input(
            placeholder="Search column...",
            on_change=lambda e: self._on_search_change(e.value),
        ).props(
            "outlined dense clearable debounce=300"
        ).classes("w-64") as search:
            with search.add_slot("prepend"):
                ui.icon("search")

    def _on_search_change(self, query: str | None):
        self._search_query = (query or "").strip().lower()
        self._rebuild_table()

    def _get_visible_column_names(self) -> list[str]:
        all_names = list(self.view_model.columns_to_column_ids.keys())
        if not self._search_query:
            return all_names
        return [name for name in all_names if self._search_query in str(name).lower()]

    def _rebuild_table(self):
        self._table_container.clear()
        self._header_refreshables.clear()
        self._select_refreshables.clear()
        self._data_refreshables.clear()
        with self._table_container:
            self._render_table_section()

    def _render_table_section(self):
        column_names = self._get_visible_column_names()
        if not column_names:
            ui.label("No columns match your search.").classes("text-sm text-app-primary-grey mt-4")
            return

        column_widths = [self._compute_column_width(name) for name in column_names]
        grid_columns = " ".join(f"{w}px" for w in column_widths)
        grid_style = f"display: grid; grid-template-columns: {grid_columns}; width: max-content; min-width: 100%;"
        with ui.card().classes("table-card overflow-auto"):
            with ui.element("div").style(grid_style).classes("w-full"):
                for column_name in column_names:
                    refreshable = ui.refreshable(lambda cn=column_name: self._render_header_cell_content(cn))
                    self._header_refreshables[column_name] = refreshable
                    refreshable()

                for column_name in column_names:
                    refreshable = ui.refreshable(lambda cn=column_name: self._render_select_cell_content(cn))
                    self._select_refreshables[column_name] = refreshable
                    refreshable()

                for row_index in range(self.view_model.NUMBER_ROWS_SHOWN_IN_THE_MATRIX):
                    for column_name in column_names:
                        refreshable = ui.refreshable(
                            lambda cn=column_name, ri=row_index: self._render_data_cell_content(cn, ri)
                        )
                        self._data_refreshables[(column_name, row_index)] = refreshable
                        refreshable()

    # @ui.refreshable
    def _render_header_cell_content(self, column_name):
        column_id = self.view_model.columns_to_column_ids.get(column_name)
        is_ignored = self.view_model.columns_to_column_type.get(column_name) == self._IGNORED_COLUMN
        header_classes = "table-cell table-cell-header justify-between sticky top-0 z-40 bg-white"
        if is_ignored:
            header_classes += " opacity-50 grayscale"
        with ui.element("div").classes(header_classes):
            ui.label(str(column_name)).classes("flex-grow")
            with ui.button(
                icon="o_visibility_off" if is_ignored else "o_visibility",
                on_click=lambda _, cid=column_id, cn=column_name, ignored=is_ignored: self._handle_hide_column(
                    cid, cn, ignored
                ),
            ).classes("button-base button-hide"):
                with ui.tooltip().props("delay=500").classes("bg-app-secondary-grey text-center"):
                    ui.label("Show column" if is_ignored else "Hide column").classes("whitespace-pre-line")

    # @ui.refreshable
    def _render_select_cell_content(self, column_name):
        col_id = self.view_model.columns_to_column_ids.get(column_name)
        is_ignored = self.view_model.columns_to_column_type.get(column_name) == self._IGNORED_COLUMN
        select_cell_classes = "table-cell sticky top-[50px] z-30 bg-white"
        if is_ignored:
            select_cell_classes += " opacity-50 grayscale"
        # options_raw = self.view_model.columns_to_possible_conversions.get(column_name, [])
        # possible_options = [opt for opt in options_raw] if options_raw else [self._IGNORED_COLUMN]

        with ui.element("div").classes(select_cell_classes):
            current_raw_value = self.view_model.columns_to_column_type.get(column_name, "")
            initial_value = current_raw_value if current_raw_value else self._INITIAL_VALUE_PLACEHOLDER

            # Start with just the current value as a placeholder option — no full fetch yet
            placeholder_options = [initial_value] if initial_value else []

            # if initial_value not in possible_options:
            #   initial_value = None
            with ui.select(
                options=placeholder_options,
                value=initial_value if initial_value else None,
                on_change=lambda e, cid=col_id, cn=column_name: self._handle_type_change(cid, cn, e.value),
            ).props(
                "placeholder='Choose' dropdown-icon='keyboard_arrow_down' popup-content-class='select-menu-base' dense"
            ).classes(
                "select-base select-table-cell ml-0 pl-0"
            ) as select:

                # ← Lazy load: only fetch options when the user actually opens the dropdown
                def load_options(cn=column_name, s=select, iv=initial_value):
                    options_raw = self.view_model.columns_to_possible_conversions.get(cn, [])
                    full_options = options_raw if options_raw else [self._IGNORED_COLUMN]
                    s.options = full_options
                    s.value = iv if iv in full_options else None
                    s.update()

                select.on("click", lambda _, fn=load_options: fn())

                range_text = self.view_model.columns_to_numeric_range.get(column_name, "0 - 100")

                ui.icon("o_info", size="xs").classes(
                    "text-app-primary absolute left-[55px] top-[15px]"
                ).bind_visibility_from(select, "value", backward=lambda v: v == self._NUMERIC_COLUMN).tooltip(
                    f"Range: {range_text}"
                )

            select.set_enabled(not is_ignored)

    # @ui.refreshable
    def _render_data_cell_content(self, column_name, row_index):
        is_ignored = self.view_model.columns_to_column_type.get(column_name) == self._IGNORED_COLUMN
        col_data = self.view_model.matrix.get(column_name, [])
        cell_content = col_data[row_index] if row_index < len(col_data) else None
        cell_classes = "table-cell border-b whitespace-nowrap"
        if is_ignored:
            cell_classes += " text-gray-400 bg-gray-50"
        ui.label(str(cell_content)).classes(cell_classes)

    def _handle_type_change(self, col_id, column_name, new_value):
        if new_value:
            self.view_model.on_change_datatype(col_id, new_value)
            self._select_refreshables[column_name].refresh()

    def _handle_hide_column(self, column_id, column_name, is_ignored):
        self.view_model.on_change_ignored(column_id, is_ignored)
        self._header_refreshables[column_name].refresh()
        self._select_refreshables[column_name].refresh()
        for i in range(self.view_model.NUMBER_ROWS_SHOWN_IN_THE_MATRIX):
            self._data_refreshables[(column_name, i)].refresh()
