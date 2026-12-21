from nicegui import ui

from src.viewmodels.pages.interaction_effects_view_model import InteractionEffectsViewModel
from src.views.components.cascading_select import CascadingMenuSelect
from src.views.pages.navigable_page import NavigablePage


class InteractionEffectsPage(NavigablePage):
    _PAGE_NAME = "Interaction Effects"
    _PAGE_DESCRIPTION = "Define interaction effects between influence factors of your discrete choice model."

    _PAGE_HELP = (
        "This module creates a linear interaction effect between two given factors. "
        "Interactions are commutative: A x B is equivalent to B x A.\n\n"
        "1. Choose Factor A and Factor B.\n"
        "2. Select the alternatives the interaction should apply to. Alternatives that already use this "
        "combination of factors are blocked.\n"
        "3. Click 'Create Interaction'. Created effects are listed below and can be deleted again."
    )

    def __init__(self, view_model: InteractionEffectsViewModel):
        self.view_model: InteractionEffectsViewModel = view_model
        self._param1: str | None = None
        self._param2: str | None = None
        self._select_a = None
        self._select_b = None
        self._selected_alternatives: dict[str, bool] = {}
        super().__init__(True, True)

    def create_ui(self):
        with ui.column().classes("items-center w-full gap-2 mt-12 p-6 border border-black rounded-md"):
            with ui.row().classes("items-start justify-center gap-6 w-full"):
                with ui.column().classes("gap-1 items-start p-3 rounded-lg"):
                    with ui.column().classes("gap-1 items-start p-3 rounded-lg"):
                        self._select_a = CascadingMenuSelect(
                            self.view_model.parameters, label="Factor A", on_change=self._set_param1
                        )
                        ui.label(f"Number of parameters available: {len(self.view_model.parameters)}").classes(
                            "text-app-secondary-grey text-sm"
                        )

                with ui.column().classes("items-center gap-0 mt-3"):
                    ui.icon("close").classes("text-2xl text-gray-500")
                    ui.label("interacts with").classes("text-xs text-gray-500")

                with ui.column().classes("gap-1 items-start p-3 rounded-lg"):
                    with ui.column().classes("gap-1 items-start p-3 rounded-lg"):
                        self._select_b = CascadingMenuSelect(
                            self.view_model.parameters, label="Factor B", on_change=self._set_param2
                        )
                        ui.label(f"Number of parameters available: {len(self.view_model.parameters)}").classes(
                            "text-app-secondary-grey text-sm"
                        )

            self._render_alternatives()

            ui.button(
                "Create Interaction",
                on_click=self._on_create_effect,
            ).classes("mt-4 bg-black text-white")

        with ui.row().classes("items-center mt-6"):
            ui.label("Chosen interaction effects:").classes("text-lg font-semibold mt-6")

        self._render_crossed_parameters()

    @ui.refreshable
    def _render_alternatives(self):
        self._selected_alternatives = {}  # reset on every refresh
        with ui.column().classes("items-start gap-1 w-full mt-4"):
            ui.label("Apply to alternatives:").classes("font-semibold text-sm")
            with ui.row().classes("items-center gap-4 flex-wrap"):
                blocked = set(self.view_model.blocked_alternatives(self._param1, self._param2))
                for alternative_name in self.view_model.alternatives:
                    is_blocked = alternative_name in blocked
                    checkbox = ui.checkbox(
                        alternative_name,
                        value=False,
                        on_change=lambda e, name=alternative_name: self._set_alternative_selected(name, e.value),
                    )
                    if is_blocked:
                        checkbox.props("unchecked-icon=block checked-icon=block color=red-5")
                        checkbox.disable()
                        checkbox.classes("opacity-60")
                        checkbox.tooltip("Already used for this combination of factors")
                    else:
                        self._selected_alternatives[alternative_name] = False

    @ui.refreshable
    def _render_crossed_parameters(self):
        crossed_parameters = self.view_model.interaction_effects
        if not crossed_parameters:
            ui.label("No crossed parameter created yet.").classes("text-gray-500")
            return

        with ui.row().classes("w-full gap-4 mt-2 items-start flex-wrap"):
            for crossed in crossed_parameters:
                with ui.card().classes("table-card").style("width: 400px;"):
                    with ui.row().classes("w-full items-center justify-between no-wrap gap-2 pr-3"):
                        ui.label(str(crossed)).classes("table-cell flex-grow")
                        ui.button(
                            icon="close",
                            on_click=lambda c=crossed: self._on_delete_interaction_effect(c),
                        ).props("flat round dense size=md").classes(
                            "text-gray-500 hover:text-red-600 hover:bg-red-50 transition-colors mr-2"
                        ).tooltip(
                            "Delete interaction effect"
                        )

    def _on_delete_interaction_effect(self, effect):
        self.view_model.on_delete_interaction_effect(effect)
        self._render_crossed_parameters.refresh()

    def _on_create_effect(self):
        if not self._param1 or not self._param2:
            ui.notify("Please choose both Factor A and Factor B.", type="warning")
            return

        selected_alternatives = [name for name, checked in self._selected_alternatives.items() if checked]
        if not selected_alternatives:
            ui.notify("Please choose at least one alternative.", type="warning")
            return

        self.view_model.on_create_effect(self._param1, self._param2, selected_alternatives)

        self._render_crossed_parameters.refresh()

    def _set_param1(self, value: str):
        self._param1 = value
        self._render_alternatives.refresh()

    def _set_param2(self, value: str):
        self._param2 = value
        self._render_alternatives.refresh()

    def _set_alternative_selected(self, alternative_name: str, is_checked: bool):
        self._selected_alternatives[alternative_name] = is_checked
