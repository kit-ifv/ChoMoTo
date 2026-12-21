from nicegui import ui

from src.viewmodels.pages.result_view_model import ResultViewModel
from src.views.components.metric_chart import MetricChart
from src.views.components.nest_structure_graph import NestStructureGraph
from src.views.pages.navigable_page import NavigablePage
from views.components.color_scale_editor import ColorScaleEditor


class ResultPage(NavigablePage):
    """
    The results visualization page for model estimation outputs.

    This page provides a comprehensive overview of the estimation results, organized into three main sections:
    * Parameter Estimates: A detailed view of Alternative Specific Constants (ASCs) with a dropdown selector to switch
        between different columns.
    * Model Comparison: A tabular overview comparing key metrics (LL, R², AIC, BIC) across multiple estimated models.
    * Diagnostics & Availability: A responsive grid layout displaying technical estimation diagnostics and descriptive
    statistics of the alternatives.
    """

    _PAGE_NAME = "Results"
    _PAGE_DESCRIPTION = "Review the estimation results and compare your choice models."
    _PAGE_HELP = (
        "Overview of the estimation results.\n\n"
        "- Comparison / Single Model: switch the view at the top right. 'Comparison' shows the estimates of "
        "all models side by side, 'Single Model' shows the detailed tables of one selected model.\n"
        "- Estimates: choose the category (estimates.csv / output.txt) and the metric to display.\n"
        "- 'Edit colors' changes the color scales used to highlight values. "
        "You can define your own thresholds, to easily compare different models.\n"
        "- Model comparison: key metrics (LL, R², AIC, BIC, ...) of all estimated models. 'Undo' reverts to "
        "a model and discards every model after it.\n"
        "- 'New choice model' starts a new iteration.\n"
        "- Nest structure (Single Model view): the nest structure that was used for the selected model.\n"
        "- Graphs (Comparison view): AIC, BIC and absolute LL per model, lowest value highlighted. "
        "Hover a point to see the model's statistics.\n"
        "- Diagnostics: technical estimation diagnostics and how often each alternative is available."
    )
    _ASC_TITLE = "Alternative specific constants"
    _DIAGNOSTICS_TITLE = "Estimation diagnostics"
    _TIMES_AVAILABLE_TITLE = "Times available"
    _HEADER_PARAMETER = "Parameter"

    _MODEL_HEADERS = [
        "Model",
        "Parameters",
        "LL",
        "R²",
        "Adj. R²",
        "AIC",
        "BIC",
        "LR-Test",
        "LR p-value",
        "Value of Time",
        "Undo",
    ]

    _DIAG_CONVERGENCE = "Relative function convergence"
    _DIAG_AIC = "AIC"
    _DIAG_BIC = "BIC"
    _DIAG_TIME = "Time taken"

    _NEW_ITERATION_BUTTON = "New choice model"

    def __init__(self, view_model: ResultViewModel):
        self.view_model: ResultViewModel = view_model
        super().__init__(True, False)

    def create_header_actions(self):
        self._render_view_toggle()

    def create_ui(self):
        self._render_page_content()

    @ui.refreshable
    def _render_view_toggle(self):
        # Modern Toggle Switch
        with ui.row().classes("bg-gray-200 p-1 rounded-lg gap-1 inline-flex shadow-inner border border-gray-300"):

            def get_btn_classes(mode):
                base = "px-4 py-1.5 rounded-md font-medium transition-all duration-200 text-sm "
                if self.view_model.selected_view_mode == mode:
                    return base + "bg-black text-white shadow-md"
                return base + "bg-white text-black hover:bg-gray-100"

            ui.button(
                "Comparison",
                on_click=lambda: (
                    self.view_model.on_view_mode_change("Comparison"),
                    self._render_view_toggle.refresh(),
                    self._render_page_content.refresh(),
                ),
            ).classes(get_btn_classes("Comparison")).props("unelevated no-caps")

            ui.button(
                "Single Model",
                on_click=lambda: (
                    self.view_model.on_view_mode_change("Single Model"),
                    self._render_view_toggle.refresh(),
                    self._render_page_content.refresh(),
                ),
            ).classes(get_btn_classes("Single Model")).props("unelevated no-caps")

    @ui.refreshable
    def _render_page_content(self):
        with ui.column().classes("w-full gap-4"):
            self._render_table_controls()
            self._render_asc_section()
            self._render_model_comparison_section()
            self._render_metric_charts_section()
            self._render_diagnostics_section()

    @ui.refreshable
    def _render_table_controls(self):
        with ui.row().classes("w-full items-center gap-4 mt-2"):
            if self.view_model.selected_view_mode == "Single Model":
                if self.view_model.available_models:
                    ui.select(
                        options=self.view_model.available_models,
                        value=self.view_model.selected_model,
                        on_change=lambda e: (
                            self.view_model.on_selected_model_change(e.value),
                            self._render_asc_section.refresh(),
                            self._render_model_comparison_section.refresh(),
                            self._render_diagnostics_section.refresh(),
                        ),
                    ).props("dropdown-icon='keyboard_arrow_down' popup-content-class='select-menu-base'").classes(
                        "select-base w-48"
                    ).tooltip(
                        "Select the choicemodel you want to see the results for"
                    )

                    ui.button("Edit colors", icon="palette", on_click=self._open_color_edit_dialog).classes(
                        "button-base button-secondary h-8 leading-none"
                    )
            else:
                if self.view_model.categories:
                    ui.select(
                        options=self.view_model.categories,
                        value=self.view_model.selected_category,
                        on_change=lambda e: (
                            self.view_model.on_category_change(e.value),
                            self._render_table_controls.refresh(),
                            self._render_asc_section.refresh(),
                        ),
                    ).props("dropdown-icon='keyboard_arrow_down' popup-content-class='select-menu-base'").classes(
                        "select-base w-48"
                    ).tooltip(
                        "Switch between the results in \n estimates.csv and output.txt "
                    )

                if self.view_model.parameter_types:
                    ui.select(
                        options=self.view_model.parameter_types,
                        value=self.view_model.selected_parameter_type,
                        on_change=lambda e: (
                            self.view_model.on_parameter_type_change(e.value),
                            self._render_asc_section.refresh(),
                        ),
                    ).props("dropdown-icon='keyboard_arrow_down' popup-content-class='select-menu-base'").classes(
                        "select-base w-48"
                    ).tooltip(
                        "Choose the metric"
                    )

                    ui.button("Edit colors", icon="palette", on_click=self._open_color_edit_dialog).classes(
                        "button-base button-secondary h-8 leading-none"
                    )

    @ui.refreshable
    def _render_asc_section(self):
        if self.view_model.selected_view_mode == "Single Model":
            for table_data in self.view_model.single_model_tables:
                ui.label(table_data["title"]).classes("text-lg font-semibold mt-4 mb-2")
                column_count = len(table_data["headers"])
                grid_style = f"display: grid; grid-template-columns: repeat({column_count}, minmax(max-content, 1fr));"

                with ui.card().classes("table-card"):
                    with ui.column().classes("table-body overflow-auto w-full"):
                        with ui.element("div").style(grid_style).classes("w-full"):
                            for header in table_data["headers"]:
                                ui.label(header).classes("table-cell table-cell-header")

                            for row in table_data["rows"]:
                                ui.label(row["name"]).classes("table-cell")
                                for val_obj in row["values"]:
                                    ui.label(val_obj["val"]).classes("table-cell").style(f"color: {val_obj['color']}")
        else:
            column_count = len(self.view_model.estimates_headers)
            if column_count == 0:
                return

            grid_style = f"display: grid; grid-template-columns: repeat({column_count}, minmax(max-content, 1fr));"

            with ui.card().classes("table-card"):
                with ui.column().classes("table-body overflow-auto w-full"):
                    with ui.element("div").style(grid_style).classes("w-full"):
                        for header in self.view_model.estimates_headers:
                            ui.label(header).classes("table-cell table-cell-header")

                        for row in self.view_model.estimates_rows:
                            ui.label(row["name"]).classes("table-cell")
                            for val_obj in row["values"]:
                                ui.label(val_obj["val"]).classes("table-cell").style(f"color: {val_obj['color']}")

    @ui.refreshable
    def _render_model_comparison_section(self):
        column_count = len(self._MODEL_HEADERS)
        grid_style = f"display: grid; grid-template-columns: repeat({column_count}, minmax(max-content, 1fr));"
        with ui.card().classes("table-card mt-4"):
            with ui.column().classes("table-body overflow-auto w-full"):
                with ui.element("div").style(grid_style).classes("w-full"):
                    for header in self._MODEL_HEADERS:
                        ui.label(header).classes("table-cell table-cell-header")

                    for model in self.view_model.display_model_comparisons:
                        values = [
                            model.name,
                            model.parameters,
                            model.ll,
                            model.r2,
                            model.adj_r2,
                            model.aic,
                            model.bic,
                            model.lr_test,
                            model.lr_p_value,
                            model.value_of_time,
                        ]
                        for v in values:
                            ui.label(str(v)).classes("table-cell")
                        with ui.element("div").classes("table-cell justify-center items-center"):
                            ui.button(
                                text="Undo",
                                icon="history",
                                on_click=lambda _, m=model.name: (
                                    self.view_model.on_undo(m),
                                    self._render_page_content.refresh(),
                                ),
                            ).classes("button-base button-secondary py-2").tooltip(
                                "Revert to this model and discard every model after it. PROCEED WITH CAUTION!"
                            )
        ui.button(self._NEW_ITERATION_BUTTON, on_click=self.view_model.new_iteration).classes(
            "button-base button-primary mt-4"
        )

    @ui.refreshable
    def _render_metric_charts_section(self):
        if self.view_model.selected_view_mode != "Comparison":
            return
        with ui.row().classes("w-full items-stretch gap-4 mt-4"):
            for series in self.view_model.metric_series:
                MetricChart(series).render()

    @ui.refreshable
    def _render_diagnostics_section(self):
        nest_layout = self.view_model.nest_graph
        show_graph = self.view_model.selected_view_mode == "Single Model" and nest_layout is not None
        # With the graph, all cards sit in one row, so the two table cards may shrink to make room for it.
        card_width = "min-w-0" if show_graph else "min-w-140"
        row_layout = " !flex-row !flex-nowrap !justify-between items-start" if show_graph else ""
        with ui.row().classes("column-layout mt-4 w-full" + row_layout):
            with ui.card().classes(f"settings-card {'!w-auto flex-initial' if show_graph else 'flex-1'} {card_width}"):
                ui.label(self._DIAGNOSTICS_TITLE).classes("text-l")
                with ui.element("div").classes("w-full grid gap-y-2 gap-x-8 mt-4").style(
                    "display: grid; grid-template-columns: max-content auto;"
                ):
                    self._diagnostic_grid_row(self._DIAG_CONVERGENCE, self.view_model.relative_convergence)
                    self._diagnostic_grid_row(self._DIAG_AIC, self.view_model.aic)
                    self._diagnostic_grid_row(self._DIAG_BIC, self.view_model.bic)
                    self._diagnostic_grid_row(self._DIAG_TIME, self.view_model.time_taken)
            with ui.card().classes(f"settings-card {'!w-auto flex-initial' if show_graph else 'flex-1'} {card_width}"):
                ui.label(self._TIMES_AVAILABLE_TITLE).classes("text-l")
                with ui.element("div").classes("w-full grid gap-y-2 gap-x-8 mt-4").style(
                    "display: grid; grid-template-columns: max-content auto;"
                ):
                    for name, value in self.view_model.times_available.items():
                        self._diagnostic_grid_row(name, value)
            if show_graph:
                NestStructureGraph(nest_layout).render()

    @staticmethod
    def _diagnostic_grid_row(label: str, value):
        ui.label(label).classes("text-app-primary-grey")
        ui.label(str(value)).classes("whitespace-nowrap")

    def _open_color_edit_dialog(self):
        with ui.dialog() as dialog, ui.card().classes("dialog p-8"):
            with ui.row().classes("w-full justify-between items-center"):
                ui.label("Edit Color Scales").classes("text-xl font-bold")

            ColorScaleEditor(self.view_model._navigation_manager.settings_vm)

            with ui.row().classes("w-full justify-end mt-6"):
                ui.button(
                    "Close",
                    on_click=lambda: [
                        self.view_model._navigation_manager.settings_vm.on_save_settings(),
                        dialog.close(),
                        self.view_model.update(),
                        self._render_page_content.refresh(),
                    ],
                ).classes("button-base button-primary")

        dialog.open()
