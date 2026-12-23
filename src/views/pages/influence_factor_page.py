from nicegui import ui
from nicegui.functions.refreshable import refreshable

from src.viewmodels.pages.influence_factor_view_model import InfluenceFactorViewModel
from src.views.components.marquee_selection import MarqueeSelection
from src.views.pages.navigable_page import NavigablePage


class InfluenceFactorPage(NavigablePage):
    _PAGE_NAME = "Influence Factors"
    _PAGE_DESCRIPTION = "Choose the influence factors for each alternative."
    _PAGE_HELP = (
        "Define which influence factors apply to which alternative.\n\n"
        "- Checkboxes: tick a cell to enable a factor for an alternative. Blocked combinations are "
        "marked with a block icon.\n"
        "- Drag selection: press the mouse button on the table (or on the empty area around it) and drag a "
        "rectangle over several cells. Near the edge of the table the view scrolls automatically, so cells "
        "outside the visible area can be marked too. If all marked cells are already enabled they are all "
        "disabled, otherwise they are all enabled. Blocked cells are skipped.\n"
        "- Column click: clicking a column name selects all factors in that column; the double-check "
        "button in the top-left corner selects all factors.\n"
        "- Shared parameter: the link icon in a column header switches between a parameter shared across "
        "alternatives and a separate one per alternative.\n"
        "- Labels / Details: toggle between grouped labels and the individual parameters.\n"
        "- Search: filter columns by name.\n"
    )
    _ALWAYS_EXPANDED = "basic_label"
    _TRANSFORMATIONS = {"LINEAR": "Linear", "LOG": "Logarithmic", "BOXCOX": "Box-Cox"}

    def __init__(self, view_model: InfluenceFactorViewModel):
        self.view_model: InfluenceFactorViewModel = view_model
        self.show_details = False
        self._search_query: str = ""
        self._cell_refreshable: dict[tuple[str, str, str], refreshable] = {}
        self._cell_by_id: dict[int, tuple[str, str, str]] = {}
        self._id_by_cell: dict[tuple[str, str, str], int] = {}
        self._chosen_search_query: str = ""
        super().__init__()

    def create_header_actions(self):
        self._render_search_bar()

        with ui.row().classes("items-center gap-4 text-xs border border-gray-200 rounded p-2 bg-gray-50"):
            with ui.row().classes("items-center gap-1"):
                ui.icon("link", color="grey-7").props('size="xs"')
                ui.label("Shared parameter").classes("text-gray-600 font-medium")

            ui.element("div").classes("w-[1px] h-4 bg-gray-300")

            with ui.row().classes("items-center gap-1"):
                ui.icon("link_off", color="grey-7").props('size="xs"')
                ui.label("Not shared parameter").classes("text-gray-600 font-medium")

        with ui.button(on_click=self._toggle_view).classes("button-base button-secondary px-4"):
            ui.icon("tune").classes("mr-2")
            ui.label().bind_text_from(self, "show_details", backward=lambda x: "Show Labels" if x else "Show Details")

    def create_ui(self):
        MarqueeSelection.add_assets()
        with ui.card().classes("table-card overflow-auto w-full mt-4 shrink-0").style(
                "height: auto; max-height: none;"
        ):
            self._render_grid()

        with ui.card().classes("w-full mt-4 shrink-0"):
            with ui.row().classes("w-full items-center justify-between"):
                ui.label("Chosen parameters").classes("font-bold")
                self._render_chosen_search_bar()
            self._render_chosen_list()

    def _render_search_bar(self):
        with ui.input(
            placeholder="Search parameter...",
            on_change=lambda e: self._on_search_change(e.value),
        ).props(
            "outlined dense clearable debounce=300"
        ).classes("w-64") as search:
            with search.add_slot("prepend"):
                ui.icon("search")

    def _on_search_change(self, query: str | None):
        self._search_query = (query or "").strip().lower()
        self._render_grid.refresh()

    def _matches(self, name: str) -> bool:
        return not self._search_query or self._search_query in str(name).lower()

    def _get_display_columns(self, parameter_dict: dict) -> list[tuple[str, str]]:
        columns: list[tuple[str, str]] = []

        if self.show_details:
            for sub_params in parameter_dict.values():
                columns.extend((p, "parameter") for p in sub_params if self._matches(p))
            return columns

        for label, sub_params in parameter_dict.items():
            if label == self._ALWAYS_EXPANDED:
                columns.extend((p, "parameter") for p in sub_params if self._matches(p))
            elif self._matches(label) or any(self._matches(p) for p in sub_params):
                columns.append((label, "label"))
        return columns

    def _toggle_view(self):
        self.show_details = not self.show_details
        self._render_grid.refresh()

    @ui.refreshable
    def _render_grid(self):
        self._cell_refreshable.clear()
        self._cell_by_id.clear()
        self._id_by_cell.clear()

        parameter_dict = getattr(self.view_model, "parameters", {})
        alternatives = getattr(self.view_model, "alternatives", [])
        shared_status = getattr(self.view_model, "parameter_is_shared", {})

        display_columns = self._get_display_columns(parameter_dict)

        if not display_columns:
            ui.label("No parameters match your search.").classes("text-sm text-app-primary-grey p-4")
            return

        col_count = len(display_columns)
        grid_style = f"display: grid; grid-template-columns: 150px repeat({col_count}, minmax(max-content, 1fr));"

        with ui.element("div").style(grid_style).classes("w-max min-w-full") as grid:
            self._render_select_all_header()

            for name, col_type in display_columns:
                self._render_column_header(name, col_type, shared_status)

            next_id = 0
            for row_index, alt_name in enumerate(alternatives):
                row_class = "table-cell-secondary" if row_index % 2 != 0 else ""
                ui.label(str(alt_name)).classes(f"table-cell {row_class} sticky left-0 z-40 border-r")

                for name, col_type in display_columns:
                    key = (alt_name, name, col_type)
                    self._cell_by_id[next_id] = key
                    self._id_by_cell[key] = next_id
                    next_id += 1

                    cell_fn = self._make_cell_refreshable(alt_name, name, col_type, row_class)
                    self._cell_refreshable[key] = cell_fn
                    cell_fn()

        MarqueeSelection.attach(grid, self._on_cells_marked, start_from_page=True)

    def _make_cell_refreshable(self, alt_name: str, name: str, col_type: str, row_class: str):
        """
        Creates and returns a unique ui.refreshable function instance per cell.
        Calling cell_fn() renders it; calling cell_fn.refresh() re-renders only that cell.
        """

        @ui.refreshable
        def cell_fn():
            status = self._get_status(alt_name, name, col_type)
            cell_id = self._id_by_cell.get((alt_name, name, col_type))

            cell = ui.element("div").classes(f"table-cell justify-center items-center {row_class}")
            if cell_id is not None and status != self.view_model.FACTOR_BLOCKED_CODE:
                # blocked cells are not marked, so the drag selection ignores them
                cell.props(MarqueeSelection.cell_props(cell_id))

            with cell:
                if status == self.view_model.FACTOR_BLOCKED_CODE:
                    ui.icon("block", color="grey-4").props('size="xs"').classes("mx-auto")
                else:
                    ui.checkbox(
                        value=(status == self.view_model.FACTOR_ENABLED_CODE),
                        on_change=lambda e: self._handle_interaction(alt_name, name, col_type, "checkbox", e.value),
                    ).props('size="sm" color="black"').classes("mx-auto")

        return cell_fn

    def _get_status(self, alt_name: str, name: str, col_type: str):
        if col_type == "label":
            label_status = getattr(self.view_model, "alternative_label_to_checkbox", {})
            return label_status.get((alt_name, name), 0)
        param_status = getattr(self.view_model, "alternative_parameter_to_checkbox", {})
        return param_status.get((alt_name, name), 0)

    def _apply_cell_value(self, alt: str, name: str, col_type: str, value: bool):
        if col_type == "label":
            self.view_model.on_set_influence_factor_by_alternative_label(alt, name, value)
        else:
            self.view_model.on_set_influence_factor(alt, name, value)

    def _on_cells_marked(self, ids: list[int]):
        """Toggle all cells marked by the drag rectangle.

        If every marked cell is already enabled, all of them are disabled; otherwise all are enabled.
        """
        cells = [self._cell_by_id[i] for i in ids if i in self._cell_by_id]
        cells = [c for c in cells if self._get_status(*c) != self.view_model.FACTOR_BLOCKED_CODE]
        if not cells:
            return

        enabled = self.view_model.FACTOR_ENABLED_CODE
        target = not all(self._get_status(*c) == enabled for c in cells)

        for alt, name, col_type in cells:
            if (self._get_status(alt, name, col_type) == enabled) != target:
                self._apply_cell_value(alt, name, col_type, target)

        for key in cells:
            cell_fn = self._cell_refreshable.get(key)
            if cell_fn:
                cell_fn.refresh()

        self._render_chosen_list.refresh()

    def _handle_interaction(self, alt, name, col_type, action, value=None):
        match action:
            case "checkbox":
                self._apply_cell_value(alt, name, col_type, value)

                cell_fn = self._cell_refreshable.get((alt, name, col_type))
                if cell_fn:
                    cell_fn.refresh()

            case "column_click":
                if col_type == "label":
                    self.view_model.on_set_all_label_influence_factors(name)
                else:
                    self.view_model.on_set_all_parameter_influence_factors(name)

                for (a, n, t), cell_fn in self._cell_refreshable.items():
                    if n == name and t == col_type:
                        cell_fn.refresh()

            case "type_change":
                if col_type == "label":
                    self.view_model.on_set_label_type(name, value)
                else:
                    self.view_model.on_set_parameter_type(name, value)

                self._render_grid.refresh()

            case "select_all":
                self.view_model.on_set_all_influence_factors()

                for cell_fn in self._cell_refreshable.values():
                    cell_fn.refresh()

        self._render_chosen_list.refresh()

    def _render_select_all_header(self):
        with ui.button(
            icon="done_all",
            on_click=lambda: self._handle_interaction(None, None, None, "select_all"),
        ).props('flat dense size="sm"').classes(
            "table-cell table-cell-header marquee-ignore sticky top-0 left-0 z-40 border-r border-b"
        ):
            ui.tooltip("Select all influence factors. Click a column name to select all factors in a column").classes(
                "bg-app-secondary-grey"
            )

    def _render_column_header(self, name, col_type, shared_status):
        is_shared = shared_status.get(name, False)
        icon = "link" if is_shared else "link_off"

        with ui.element("div").classes(
            "table-cell table-cell-header marquee-ignore sticky top-0 z-30"
            " items-center no-wrap gap-2 border-r border-b cursor-pointer"
        ).on("click", lambda n=name, t=col_type: self._handle_interaction(None, n, t, "column_click")):
            ui.label(str(name)).classes("whitespace-nowrap font-bold")
            ui.button(
                icon=icon,
                on_click=lambda _, n=name, t=col_type, s=is_shared: self._handle_interaction(
                    None, n, t, "type_change", not s
                ),
            ).classes("button-base " + ("button-share-active" if is_shared else "button-share"))

    @ui.refreshable
    def _render_chosen_list(self):
        rows = self.view_model.chosen_parameters
        if not rows:
            ui.label("No parameters chosen yet.").classes("text-sm text-gray-500")
            return

        rows = [row for row in rows if self._chosen_search_query in row["name"].lower()]
        if not rows:
            ui.label("No parameters match your search.").classes("text-sm text-gray-500")
            return

        with ui.row().classes("w-full gap-3 flex-wrap items-stretch"):
            for row in rows:
                self._render_parameter_box(row)

    def _render_parameter_box(self, row: dict):
        name = row["name"]

        with ui.card().classes("w-60 p-3 gap-2"):
            with ui.row().classes("w-full items-center justify-between no-wrap"):
                ui.label(name).classes("font-bold truncate").tooltip(name)
                if row["transformation"] != "LINEAR":
                    ui.button(
                        icon="close",
                        on_click=lambda _, n=name: self._set_transformation(n, "LINEAR"),
                    ).props('flat dense round size="sm"').tooltip("Remove transformation")

            ui.label(", ".join(row["alternatives"])).classes("text-xs text-gray-500")

            if not row["transformable"]:
                ui.label("Categorical: no transformation").classes("w-full text-center my-auto text-sm text-gray-500")
                return

            ui.select(
                self._TRANSFORMATIONS,
                label="Transformation",
                value=row["transformation"],
                on_change=lambda e, n=name: self._set_transformation(n, e.value),
            ).props("outlined dense").classes("w-full")

    def _set_transformation(self, name: str, transformation: str):
        error = self.view_model.on_set_transformation(name, transformation)
        if error:
            ui.notify(error, type="negative")
        self._render_chosen_list.refresh()

    def _render_chosen_search_bar(self):
        with ui.input(
                placeholder="Search chosen parameter...",
                on_change=lambda e: self._on_chosen_search_change(e.value),
        ).props(
           "outlined dense clearable debounce=300"
        ).classes("w-64") as search:
            with search.add_slot("prepend"):
                ui.icon("search")

    def _on_chosen_search_change(self, query: str | None):
        self._chosen_search_query = (query or "").strip().lower()
        self._render_chosen_list.refresh()