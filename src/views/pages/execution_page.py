from nicegui import ui

from src.viewmodels.pages.execution_view_model import ExecutionViewModel
from src.views.pages.navigable_page import NavigablePage


class ExecutionPage(NavigablePage):
    """
    The model execution and processing page.

    This page is for triggering the calculation process:
    * Process Control: Provides an interface to initiate the model's computational execution.
    * Progress Monitoring: Displays elapsed time.
    * Results Navigation: Once the calculation is complete, enables access to the detailed result visualization.
    """

    _PAGE_NAME = "Execution"
    _PAGE_DESCRIPTION = "All beta-parameters were configured successfully. Ready for execution."
    _PAGE_HELP = (
        "Runs the calculation of your configured model.\n\n"
        "1. Start the execution with the button below. The elapsed time is shown at the top right and the "
        "live output of the calculation appears in the log.\n"
        "2. When the calculation has finished, open the results via 'Show results'.\n"
        "3. If you want to make changes in the model, go back via 'Adjust parameters' and run the execution again."
    )
    _TIME_LABEL = "Elapsed time"
    _CALCULATION_PROGRESS = "Calculation in progress..."
    _CALCULATION_FINISHED = "Calculation finished!"
    _ADJUST_PARAMETERS_BUTTON = "Adjust parameters"
    _SHOW_RESULTS_BUTTON = "Show results"
    _EXECUTION_ERROR = "Error, execution terminated with code {}. Check log for details."

    def __init__(self, view_model: ExecutionViewModel):
        self.log_view = None
        self.view_model: ExecutionViewModel = view_model
        super().__init__(False, False)

    def create_ui(self):
        self._render_control_buttons()

        with ui.element("div").classes("absolute top-8 right-8"):
            with ui.column().classes("items-end gap-0 p-4 card-base"):
                ui.label(self._TIME_LABEL).classes("text-app-primary-grey")
                time_label = ui.label(self.view_model.formatted_time).classes("text-4xl")

        self.log_view = ui.log().classes("w-full h-full font-mono text-xs")

        def update_log():
            if self.view_model.terminal_log:
                self.log_view.push(self.view_model.terminal_log)
                self.view_model.terminal_log = ""

        ui.timer(0.2, update_log)

        ui.timer(1.0, lambda: time_label.set_text(self.view_model.formatted_time))

    @ui.refreshable
    def _render_control_buttons(self):
        with ui.row().classes("mt-8 gap-4"):
            ui.button(self.view_model.button_text, on_click=self._handle_start).bind_enabled_from(
                self.view_model, "is_running", backward=lambda x: not x
            ).classes("button-base button-primary")

            if self.view_model.has_result:
                ui.button(self._SHOW_RESULTS_BUTTON, on_click=self.view_model.on_show_results).classes(
                    "button-base button-primary"
                )

                ui.button(self._ADJUST_PARAMETERS_BUTTON, on_click=self.view_model.on_adjust_parameters).classes(
                    "button-base button-primary"
                )

    async def _handle_start(self):
        self.log_view.clear()
        notification = ui.notification(self._CALCULATION_PROGRESS, spinner=True, timeout=0, position="bottom")
        await self.view_model.on_start_execution()
        notification.dismiss()
        if self.view_model.execution_error:
            ui.notify(self._EXECUTION_ERROR.format(self.view_model.execution_error), type="negative")
        else:
            ui.notify(self._CALCULATION_FINISHED, type="positive")
        await self._render_control_buttons.refresh()
