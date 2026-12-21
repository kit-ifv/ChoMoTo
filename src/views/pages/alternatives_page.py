from nicegui import ui

from src.viewmodels.pages.alternatives_view_model import AlternativesViewModel
from src.views.pages.navigable_page import NavigablePage


class AlternativesPage(NavigablePage):
    """
    The alternative configuration and column assignment page.

    This page enables the mapping of alternatives to data columns:
    * Alias Mapping: Allows assigning a descriptive alias to each alternative for consistent naming throughout the
        project.
    * Availability Definition: Enables the selection of an availability columns for each alternative
    * Reference Selection: Enables to assign exactly one alternative as the baseline or 'Reference' for further
        analysis.
    * Dynamic Column Assignment: Features an interactive mode to link one or multiple data columns to a specific
        alternative,
        with a visual grid displaying current associations.
    """

    _PAGE_NAME = "Alternatives"
    _PAGE_DESCRIPTION = (
        "Assign each alternative its availability column and assign the other columns to the according alternatives."
    )
    _PAGE_HELP = (
        "Here you configure how each alternative is mapped to your data.\n\n"
        "1. Alias: choose a descriptive alias (managed in settings) for each alternative.\n"
        "2. Availability columns: select the availability column per alternative, or assign them automatically "
        "via the regex at the top right.\n"
        "3. Reference: mark exactly one alternative as the baseline for further analysis.\n"
        "4. Alternative-specific columns: click the link button of an alternative, then pick one or more data columns "
        "from the header grid. Current assignments are shown in the cards below and can be removed again."
        "Not chosen columns will be alternative-independent and assignable for every alternative later.\n\n"
        "To go further: choose a reference alternative."
    )
    _HEADER_ALTERNATIVE = "Alternative"
    _HEADER_ALIAS = "Alias"
    _HEADER_AVAILABILITY = "Availability"
    _HEADER_REFERENCE = "Reference"
    _HEADER_ASSIGN = "Assign Column"
    _START_MESSAGE = "Pick a column to assign to {}"
    _CANCEL_MESSAGE = "Assignment cancelled."
    _COMPLETE_MESSAGE = "Assigned {} to {}"
    _REMOVE_MESSAGE = "Removed {} from {}"
    _PLACEHOLDER_REGEX = "Availability Regex"
    _APPLY_REGEX_BUTTON = "Apply Regex"

    def __init__(self, view_model: AlternativesViewModel):
        self.view_model: AlternativesViewModel = view_model
        self.active_alternative = None
        super().__init__()

    def create_header_actions(self):
        regex_input = ui.input(placeholder=self._PLACEHOLDER_REGEX).classes("input-base w-90")

        ui.button(
            self._APPLY_REGEX_BUTTON,
            on_click=lambda: [self.view_model.on_set_avail_regex(regex_input.value), self._refresh_ui()],
        ).classes("button-base button-secondary h-8 leading-none")

    def create_ui(self):
        with ui.element("div").classes("flex-shrink-0 w-full"):
            self._render_alternatives_table()

        with ui.element("div").classes("flex-shrink-0 w-full"):
            self._render_header_assignment_section()

            with ui.row().classes("w-full justify-between items-center pt-2"):
                ui.label(
                    "Note: Parameters not selected for an alternative remain global "
                    "and can be used in the configuration."
                ).classes("text-xs text-app-secondary-grey")

                ui.label("Tip: Hold SHIFT to scroll sideways.").classes("text-xs text-app-secondary-grey")

        self._render_assigned_columns_grid()

        self._render_assignment_footer()

    def _render_header_assignment_section(self):
        in_assignment_mode = self.active_alternative is not None
        with ui.card().classes(
            "table-card mt-8 outline outline-app-primary-green z-20" if in_assignment_mode else "table-card mt-8 z-20"
        ):
            with ui.element("div").classes("w-full overflow-auto"):
                self._render_header_grid_content()

    @ui.refreshable
    def _render_header_grid_content(self):
        in_assignment_mode = self.active_alternative is not None

        headers = self.view_model.column_headers

        grid_style = f"grid-template-columns: repeat({len(headers)}, minmax(max-content, 1fr));"

        with ui.element("div").style(grid_style).classes("grid-row bg-table-header"):
            for col_name, col_id in headers.items():
                cell = ui.element("div").classes("table-cell table-cell-header justify-between transition-colors")

                if in_assignment_mode:
                    cell.classes("cursor-pointer")
                    cell.on("click", lambda _, cid=col_id, cn=col_name: self._complete_assignment(cid, cn))

                with cell:
                    ui.label(str(col_name))

                    add_button = ui.button(
                        icon="add",
                        on_click=lambda _, cid=col_id, cn=col_name: self._complete_assignment(cid, cn),
                    ).classes("button-base button-add")

                    if not in_assignment_mode:
                        add_button.classes("opacity-0 pointer-events-none")
                    else:
                        add_button.classes("opacity-100")

    @ui.refreshable
    def _render_alternatives_table(self):
        grid_style = "grid-template-columns: 3fr 3fr 3fr 1fr 1fr;"

        with ui.card().classes("table-card"):
            with ui.element("div").style(grid_style).classes("grid-row"):

                def header_with_info(text, tooltip, tooltip_text="", extra_classes=""):
                    with ui.element("div").classes(
                        f"table-cell table-cell-header {extra_classes} flex justify-between items-center w-full"
                    ):
                        ui.label(text)

                        if tooltip:
                            with ui.icon("o_info", color="grey").classes("cursor-pointer ml-2"):
                                with ui.tooltip().classes("bg-app-secondary-grey text-center"):
                                    ui.label(tooltip_text).classes("whitespace-pre-line")

                header_with_info(self._HEADER_ALTERNATIVE, False)
                header_with_info(
                    self._HEADER_ALIAS, True, "Add/Rename aliases in settings and assign them to an alternative"
                )
                header_with_info(
                    self._HEADER_AVAILABILITY, True, "Availability Column \n automatic assignment via regex top right"
                )
                header_with_info(self._HEADER_REFERENCE, True, "Choose reference-alternative", "justify-center w-full")
                header_with_info(
                    self._HEADER_ASSIGN,
                    True,
                    "You can assign columns as specific \n for the corresponding alternative",
                    "justify-center w-full",
                )

            aliases_map = self.view_model.alternative_to_alias

            for alternative_name in self.view_model.alternatives:
                is_active = self.active_alternative == alternative_name
                is_reference = False
                if self.view_model.reference_alternative is not None:
                    is_reference = self.view_model.reference_alternative == alternative_name

                with ui.element("div").style(grid_style).classes(
                    "grid-row bg-table-secondary" if is_active else "grid-row"
                ):
                    ui.label(alternative_name).classes("table-cell")

                    with ui.element("div").classes("table-cell"):
                        alias_options = self.view_model.available_aliases.get(alternative_name, [])
                        current_alias = aliases_map.get(alternative_name)
                        initial_value = current_alias if current_alias in alias_options else None
                        if initial_value and initial_value not in alias_options:
                            alias_options.insert(0, initial_value)
                        ui.select(
                            options=alias_options,
                            value=initial_value,
                            on_change=lambda e, a=alternative_name: (
                                self.view_model.on_set_alias(a, e.value),
                                self._refresh_ui(),
                            ),
                        ).props(
                            "placeholder='Choose Alias' dropdown-icon='keyboard_arrow_down' "
                            "popup-content-class='select-menu-base'"
                        ).classes(
                            "select-base select-table-cell"
                        )

                    with ui.element("div").classes("table-cell"):
                        avail_options = list(self.view_model.availability_columns.keys())

                        current_tuple = self.view_model.alternative_to_avail_column.get(alternative_name)
                        initial_value = current_tuple[0] if current_tuple else None
                        if initial_value:
                            avail_options.insert(0, initial_value)

                        ui.select(
                            options=avail_options,
                            value=initial_value,
                            on_change=lambda e, a=alternative_name: (
                                self.view_model.on_set_availability_column(a, e.value),
                                self._refresh_ui(),
                            ),
                        ).props(
                            "placeholder='Choose' dropdown-icon='keyboard_arrow_down' "
                            "popup-content-class='select-menu-base'"
                        ).classes(
                            "select-base select-table-cell"
                        )

                    with ui.element("div").classes("table-cell justify-center"):
                        ui.checkbox(
                            value=is_reference,
                            on_change=lambda e, a=alternative_name: (
                                self.view_model.on_set_reference(a) if e.value else None,
                                self._render_alternatives_table.refresh(),
                            ),
                        ).props('size="sm" color="black"')

                    with ui.element("div").classes("table-cell justify-center z-20"):
                        ui.button(
                            icon="add_link", on_click=lambda _, a=alternative_name: self._start_assignment(a)
                        ).classes("button-base button-add" if not is_active else "button-base button-add-active")

    @ui.refreshable
    def _render_assigned_columns_grid(self):
        with ui.row().classes("w-full gap-4 items-start mt-8"):
            for alt_name, cols in self.view_model.alternative_to_columns.items():

                single_col_grid = "grid-template-columns: 1fr;"

                with ui.card().classes("table-card").style("width: 16rem; flex: 0 0 auto;"):
                    with ui.element("div").style(single_col_grid).classes("grid-row"):
                        ui.label(alt_name).classes("table-cell table-cell-header font-bold")

                    with ui.column().classes("w-full gap-0"):
                        if not cols:
                            with ui.element("div").style(single_col_grid).classes("grid-row"):
                                ui.label("No columns").classes("table-cell opacity-50 italic text-xs")
                        else:
                            for col_name in cols:
                                with ui.element("div").style(single_col_grid).classes("grid-row"):
                                    with ui.row().classes(
                                        "table-cell w-full items-center justify-between no-wrap gap-2"
                                    ):
                                        ui.label(col_name).classes("truncate flex-grow")
                                        ui.button(
                                            icon="remove",
                                            on_click=lambda _, an=alt_name, cn=col_name: self._handle_remove_assignment(
                                                an, cn
                                            ),
                                        ).classes("button-base button-remove px-4 z-20")

    @ui.refreshable
    def _render_assignment_footer(self):
        if self.active_alternative:
            with ui.element("div").classes("assignment-footer"):
                ui.icon("info").classes("text-xl")
                ui.label(f"Pick a column for: {self.active_alternative}")

                ui.button("Cancel", on_click=self._cancel_assignment).classes("button-base")

    def _start_assignment(self, alt_name):
        self.active_alternative = alt_name
        self._refresh_ui()

    def _cancel_assignment(self):
        if self.active_alternative:
            self.active_alternative = None
            self._refresh_ui()

    def _complete_assignment(self, col_id, col_name):
        if self.active_alternative:
            self.view_model.on_assign_column(self.active_alternative, col_id)
            self._refresh_ui()

    def _handle_remove_assignment(self, alternative_name: str, column_name: str):
        self.view_model.on_remove_assignment(alternative_name, column_name)
        self._refresh_ui()

    def _refresh_ui(self):
        self._render_header_grid_content.refresh()
        self._render_alternatives_table.refresh()
        self._render_assigned_columns_grid.refresh()
        self._render_assignment_footer.refresh()
