import re

from nicegui import ui

from src.viewmodels.pages.overview_view_model import OverviewViewModel
from src.views.pages.navigable_page import NavigablePage


class OverviewPage(NavigablePage):
    """
    The model verification and beta parameter review page.

    This page provides a final overview of all configured beta parameters:
    * Parameter Validation: Displays a list of all configured beta parameters for review.
    * Final Assessment: Serves as the last quality gate to ensure all influence factors are correctly mapped.
    """

    _PAGE_NAME = "Verification"
    _PAGE_DESCRIPTION = "Check if all beta-parameters were configured correctly."
    _PAGE_HELP = (
        "Final review of your model configuration before execution.\n\n"
        "All chosen beta parameters and interaction effects are listed below. Check that every influence "
        "factor is mapped as intended. The syntax of the parameter names is explained in the legend.\n\n"
        "You can also control the utility function of every alternative below.\n"
        "If something is wrong, go back to the corresponding page and adjust it."
    )
    _EMPTY_ERROR = "No beta parameters configured."
    _UTILITY_TITLE = "Utility functions per alternative:"
    _UTILITY_HINT = "Each alternative's utility function. Check that every beta parameter is used as intended."

    _R_TOKEN = re.compile(
        r"""(?P<skip>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`[^`]*`|\#[^\n]*|\d+(?:\.\d*)?[eE][+-]?\d+)"""
        r"""|[ \t]*(?P<op><<-|->>|<-|->|<=|>=|==|!=|&&|\|\||\|>|%[^%\n]*%|[+\-*/&|<>=~,])[ \t]*"""
    )

    _LEGEND_TEXT = """
Legend:
Examples the Column named "TestColumn"

Normal non-shared parameter                             : b_TestColumn_alt_1 , b_TestColumn_alt_2 , b_TestColumn_alt_3
Normal shared parameter                                 : b_TestColumn
Categorical non-shared parameter with values {1,2,3}    : b_TestColumn_1_alt_1 , b_TestColumn_2_alt_3
Categorical shared parameter with values {1,2,3}        : b_TestColumn_1 , b_TestColumn_2 , b_TestColumn_3

Labels just simplify selection. The resulting Parameters fit in the categories from above
"""

    def __init__(self, view_model: OverviewViewModel):
        self.view_model: OverviewViewModel = view_model
        super().__init__()

    def create_ui(self):
        self._create_legend()
        self._render_parameters()

    def refresh(self) -> None:
        """Re-render the parameter lists from the current view model state.

        Call this whenever the page is shown or the underlying data changed.
        """
        self._render_parameters.refresh()

    @staticmethod
    def _create_legend_card(text: str) -> None:
        with ui.card().classes("w-full mt-4 bg-emerald-50 border-l-4 border-emerald-400"):
            with ui.row().classes("w-full items-center justify-between"):
                with ui.column().classes("gap-1"):
                    ui.label("Syntax explanation").classes("text-md font-semibold text-emerald-900")
                    ui.label(text).classes("whitespace-pre-wrap font-mono text-sm text-emerald-800")

                ui.icon("priority_high").classes("text-emerald-600 text-2xl rounded-full border border-emerald-500 p-1")

    def _create_legend(self) -> None:
        self._create_legend_card(self._LEGEND_TEXT)

    @ui.refreshable
    def _render_parameters(self) -> None:
        beta_parameter = self.view_model.beta_parameter
        interaction_effects = self.view_model.interaction_effects
        utility_functions = self.view_model.utility_functions

        if not beta_parameter and not interaction_effects and not utility_functions:
            ui.label(self._EMPTY_ERROR).classes("mt-6 text-app-secondary-grey")
            return

        self._render_section("Chosen beta parameters:", beta_parameter)
        self._render_section("Chosen interaction effects:", interaction_effects)
        self._render_utility_functions(utility_functions)

    @staticmethod
    def _render_section(title: str, params) -> None:
        if not params:
            return

        ui.label(title).classes("text-lg font-semibold mt-6")
        with ui.row().classes("w-full gap-4 mt-2 items-start flex-wrap"):
            for param_name in params:
                with ui.card().classes("table-card").style("width: 400px;"):
                    with ui.element("div").classes("grid-row"):
                        ui.label(str(param_name)).classes("table-cell")

    @classmethod
    def _render_utility_functions(cls, utility_functions: dict[str, str]) -> None:
        if not utility_functions:
            return

        ui.add_css("""
            .utility-code pre,
            .utility-code code {
                white-space: pre-wrap !important;
                word-break: normal !important;
                overflow-wrap: normal !important;
            }
        """)

        ui.label(cls._UTILITY_TITLE).classes("text-lg font-semibold mt-6")
        ui.label(cls._UTILITY_HINT).classes("text-sm text-app-secondary-grey")

        with ui.column().classes("w-full gap-3 mt-2"):
            for alternative, r_code in utility_functions.items():
                cls._render_utility_card(alternative, r_code)

    @classmethod
    def _render_utility_card(cls, alternative: str, r_code: str) -> None:
        with ui.card().classes("w-full p-0 gap-0 overflow-hidden"):
            with ui.row().classes("w-full items-center gap-2 px-4 py-2 bg-slate-100 border-b"):
                ui.icon("functions").classes("text-slate-600")
                ui.label(str(alternative)).classes("font-semibold text-slate-800")
                ui.badge("R").props("color=blue-grey-6 outline").classes("ml-auto")

            ui.code(cls._add_break_points(r_code), language="r").classes(
                "utility-code w-full min-w-0 font-mono text-sm m-0"
            )

    @classmethod
    def _add_break_points(cls, code: str) -> str:
        def repl(m: re.Match) -> str:
            if m["skip"]:
                return m["skip"]
            op = m["op"]
            before = code[:m.start()].rstrip()
            if op == ",":
                return ", "

            if op in ("+", "-") and (not before or before[-1] in "(,[{=+-*/^<>&|~"):
                return m.group(0)[: m.group(0).index(op)] + op
            return f" {op} "

        return cls._R_TOKEN.sub(repl, code)
