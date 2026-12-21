from nicegui import ui

from src.viewmodels.pages.automatisation_view_model import AutomatizationViewModel
from src.views.pages.navigable_page import NavigablePage


class AutomatizationPage(NavigablePage):
    """
    The page for automatic best model search.

    This page is for controlling the automatic best discrete choice model search:
    * Process Control: The user can start automatic best discrete choice model search.
    * Progress Monitoring: The user can see in real time, which processes are done, and which are currently working.
    """

    _PAGE_NAME = "Automatization"
    _PAGE_DESCRIPTION = "Determine automatically the most optimal discrete choice model for your data."
    _PAGE_HELP = (
        "Starts the automatic search for the best discrete choice model.\n\n"
        "1. Select the metric to optimize (AIC or BIC) and start the search.\n"
        "2. Follow the progress live: elapsed time, cores working, current best-score and the winning "
        "parameter of each iteration.\n"
        "3. Optionally adjust the correlation threshold before starting.\n\n"
        "When the calculation has finished, open the results via 'Show results'."
    )
    _TIME_LABEL = "Elapsed time"
    _CALCULATION_PROGRESS = "Calculation in progress..."
    _CALCULATION_FINISHED = "Calculation finished!"
    _ADJUST_PARAMETERS_BUTTON = "Adjust parameters"
    _SHOW_RESULTS_BUTTON = "Show results"
    _EXECUTION_ERROR = "Error, execution terminated with code {}. Check log for details."

    _METRIC_LABEL = "Select metric to optimize"
    _AIC_LABEL = "AIC"
    _BIC_LABEL = "BIC"
    _CORES_LABEL = "Cores working"
    _SCORE_LABEL = "Current score"
    _WINNERS_TITLE = "Winning parameter per iteration"
    _NO_WINNER_YET = "No winning parameter yet."
    _NO_SCORE_YET = "–"
    _NO_VALUE = "–"

    _CALCULATION_DONE_TITLE = "Calculation finished successfully!"
    _CALCULATION_DONE_DETAIL = "Final score: {score} (metric: {metric})"

    def __init__(self, view_model: AutomatizationViewModel):
        self.view_model: AutomatizationViewModel = view_model
        self.view_model.subscribe(self.refresh)
        super().__init__(False, False)

    def create_ui(self):
        self._render_control_buttons()
        self._render_progress()

        with ui.element("div").classes("absolute top-8 right-8"):
            with ui.column().classes("items-end gap-0 p-4 card-base"):
                ui.label(self._TIME_LABEL).classes("text-app-primary-grey")
                time_label = ui.label(self.view_model.formatted_time).classes("text-4xl")

        ui.timer(1.0, lambda: time_label.set_text(self.view_model.formatted_time))

        self._render_completion_banner()

    def refresh(self):
        self._render_progress.refresh()
        self._render_completion_banner.refresh()
        self._render_control_buttons.refresh()

    @ui.refreshable
    def _render_completion_banner(self):
        if not self.view_model.calculation_done:
            return

        with ui.element("div").classes("absolute bottom-8 left-1/2 -translate-x-1/2"):
            with ui.column().classes("items-center gap-1 p-4 card-base border-2 border-positive"):
                with ui.row().classes("items-center gap-2"):
                    ui.icon("check_circle").classes("text-positive text-2xl")
                    ui.label(self._CALCULATION_DONE_TITLE).classes("text-lg font-semibold")
                ui.label(
                    self._CALCULATION_DONE_DETAIL.format(
                        score=f"{self.view_model.current_score:.4f}",
                        metric=self.view_model.checked_metric,
                    )
                ).classes("text-app-primary-grey")

    @ui.refreshable
    def _render_progress(self):
        with ui.column().classes("gap-4 mt-8 w-full max-w-3xl"):

            # --- 1 & 2: metric/cores on the left, score on the right ---
            with ui.row().classes("w-full items-stretch justify-between"):
                with ui.column().classes("gap-1 p-4 card-base"):
                    cores_text = self._NO_VALUE if self.view_model.used_cores == 0 else str(self.view_model.used_cores)
                    ui.label(f"{self._CORES_LABEL}: {cores_text}").classes("text-app-primary-grey mt-2")

                with ui.column().classes("items-end gap-0 p-4 card-base"):
                    ui.label(self._SCORE_LABEL).classes("text-app-primary-grey")
                    score_text = (
                        self._NO_VALUE
                        if self.view_model.current_score == float("inf")
                        else f"{self.view_model.current_score:.4f}"
                    )
                    ui.label(score_text).classes("text-4xl")

            # --- 3: winner per iteration ---
            with ui.column().classes("gap-2 w-full p-4 card-base"):
                ui.label(self._WINNERS_TITLE).classes("text-lg font-semibold")

                winners = self.view_model.winning_parameters
                if not winners:
                    ui.label(self._NO_WINNER_YET).classes("text-app-primary-grey italic")
                else:
                    with ui.column().classes("gap-1 max-h-60 overflow-auto"):
                        for index, name in enumerate(winners, start=1):
                            with ui.row().classes("items-center gap-2"):
                                ui.icon("emoji_events").classes("text-app-primary")
                                ui.label(f"Iteration {index}:").classes("font-medium")
                                ui.label(name if name is not None else self._NO_VALUE)

    def _on_metric_change(self, e):
        self.view_model.checked_metric = e.value

    @ui.refreshable
    def _render_control_buttons(self):
        if not self.view_model.checked_metric or self.view_model.checked_metric == "":
            self.view_model.checked_metric = self._AIC_LABEL

        with ui.row().classes("mt-8 gap-4"):
            ui.label(self._METRIC_LABEL).classes("text-app-primary-grey text-sm")

            ui.select(
                options=[self._AIC_LABEL, self._BIC_LABEL],
                value=self.view_model.checked_metric or self._BIC_LABEL,
                on_change=self._on_metric_change,
            ).classes("text-2xl w-36")
            ui.button(
                self.view_model.button_text,
                on_click=self._handle_start,
            ).bind_enabled_from(
                self.view_model,
                "is_running",
                backward=lambda x: not x,
            ).classes("button-base button-primary")

            ui.button(
                "Change correlation threshold",
                icon="settings",
                on_click=self.view_model.on_change_correlation,
            ).classes("button-base button-primary")

            if self.view_model.calculation_done:
                ui.button(
                    self._SHOW_RESULTS_BUTTON,
                    on_click=self.view_model.on_show_results,
                ).classes("button-base button-primary")

    async def _handle_start(self):
        notification = ui.notification(self._CALCULATION_PROGRESS, spinner=True, timeout=0, position="bottom")
        await self.view_model.on_start_search()
        notification.dismiss()
        if self.view_model.execution_error:
            try:
                ui.notify(self._EXECUTION_ERROR.format(self.view_model.execution_error), type="negative")
            except RuntimeError as e:
                print(f"[NiceGUI Notification Bypassed] Page/slot was closed or deleted during execution: {e}")
        else:
            ui.notify(self._CALCULATION_FINISHED, type="positive")
        await self._render_control_buttons.refresh()
