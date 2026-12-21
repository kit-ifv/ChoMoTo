from nicegui import ui

from src.viewmodels.pages.label_view_model import LabelViewModel
from src.views.pages.navigable_page import NavigablePage


class LabelPage(NavigablePage):
    """
    The field labeling and field assignment page.

    This page allows users to define custom labels and map them to specific data columns. It features a two-step
    assignment workflow:
    * Regex Definition: Users can define patterns to identify data fields.
    * Visual Mapping: An interactive 'Assignment Mode' where users can directly pick columns from alternative-specific
        groups to link them to a selected label.
    * State Management: Handles an overlay system to intercept clicks during assignment mode, ensuring a focused
        user interaction.
    """

    _PAGE_NAME = "Label"
    _PAGE_DESCRIPTION = "Name the labels and assign the corresponding fields."
    _PAGE_HELP = (
        "Define custom labels and map them to your data columns.\n\n"
        "1. Add a label with the 'Add label' button and give it a unique name.\n"
        "2. Optionally enter a regex pattern (format: ^rgx$) to identify the matching fields.\n"
        "3. Click the link button of a label to start the assignment mode, then pick a column from the "
        "alternative cards below. Click 'Cancel' to abort.\n"
        "4. Assigned columns show their label and can be unassigned with the minus button.\n\n"
        "Note that labels are only visual simplifier in the next steps and they have no effect on the resulting script."
    )
    _SECTION_TITLE = "Label Configuration"
    _SUBSECTION_LABELS = "Standard Labels"

    _INFO_TITLE = "About labels"
    _INFO_TEXT = (
        "Labels are only visual for the user and have no impact on the generated script itself. "
        "Their only purpose is to group similar parameters together to manage them easier later, "
        "which simplifies the process of creating a DCM."
    )

    _HEADERS = ["Label", "Name", "Regex", "", "Assign Field", ""]

    _PLACEHOLDER_NAME = "Label Name"
    _PLACEHOLDER_REGEX = "Regex Pattern"
    _APPLY_REGEX_BUTTON = "Apply Regex"

    _NOTIFY_PICK_FIELD = "Pick a field for label {}"
    _NOTIFY_ASSIGN_SUCCESS = "Assigned {} to {}"
    _NOTIFY_UNASSIGN_SUCCESS = "Removed assignment from {}"
    _CANCEL_MESSAGE = "Assignment cancelled."
    _LABEL_NO_COLUMNS = "No columns"
    _BUTTON_ADD_LABEL = "Add label"
    _EMPTY_LABEL_NAME_WARNING = "Label name cannot be empty."
    _LABEL_NAME_WARNING = "A label with this name already exists."

    def __init__(self, view_model: LabelViewModel):
        self.view_model: LabelViewModel = view_model
        self.active_label = None
        self._old_label_name = ""
        super().__init__()

    def create_ui(self):
        self._render_info_box()

        with ui.row().classes("w-full items-center justify-between mt-4"):
            ui.label(self._SECTION_TITLE).classes("text-lg font-bold")
            ui.button(icon="add", on_click=self._add_label).classes("button-base")

        self._render_label_section()
        self._render_assigned_columns_grid()

        self._render_assignment_footer()

    def _render_info_box(self):
        with ui.card().classes("w-full mt-4 bg-emerald-50 border-l-4 border-emerald-400"):
            with ui.row().classes("w-full items-center no-wrap gap-4"):
                ui.icon("priority_high").classes(
                    "text-emerald-600 text-2xl rounded-full border border-emerald-500 p-1 flex-none"
                )

                with ui.column().classes("gap-1"):
                    ui.label(self._INFO_TITLE).classes("text-md font-semibold text-emerald-900")
                    ui.label(self._INFO_TEXT).classes("whitespace-pre-wrap text-sm text-emerald-800")

    @ui.refreshable
    def _render_label_section(self):
        with ui.card().classes("settings-card"):
            ui.label(self._SUBSECTION_LABELS).classes("text-l")
            with ui.column().classes("w-full gap-0"):
                with ui.row().classes("grid-layout-labels grid-layout-6-col"):
                    for header in self._HEADERS:
                        ui.label(header).classes("grid-header")

                for index, label in enumerate(self.view_model.label_to_regex):
                    is_active = self.active_label == label["name"]
                    with ui.row().classes("grid-layout-labels grid-layout-6-col"):
                        ui.label(str(index + 1)).classes("text-app-secondary-grey")

                        ui.input(placeholder=self._PLACEHOLDER_NAME, value=label["name"]).on(
                            "blur",
                            lambda e, label_name=label: self._handle_rename_label(label_name["name"], e.sender.value),
                        ).on("keydown.enter", lambda e: e.sender.run_method("blur")).classes("input-base").props(
                            "hide-bottom-space"
                        ).validation = {
                            self._EMPTY_LABEL_NAME_WARNING: lambda value: bool(value and value.strip()),
                            self._LABEL_NAME_WARNING: lambda value, current_val=label["name"]: value == current_val
                            or value not in [label_dict["name"] for label_dict in self.view_model.label_to_regex],
                        }

                        with ui.input(placeholder=self._PLACEHOLDER_REGEX).bind_value(label, "regex").on(
                            "blur",
                            lambda _, label_name=label: self.view_model.on_set_label_regex(
                                label=label_name["name"], regex=label_name["regex"]
                            ),
                        ).classes("input-base") as regex_input:
                            with regex_input.add_slot("append"):
                                ui.icon("o_info", color="grey").tooltip("Format: ^rgx$")

                        ui.button(self._APPLY_REGEX_BUTTON).classes(
                            "button-base button-secondary h-8 leading-none"
                        ).disable()

                        with ui.element("div").classes("justify-center"):
                            ui.button(
                                icon="add_link",
                                on_click=lambda _, label_name=label["name"]: self._start_assignment(label_name),
                            ).classes("button-base " + ("button-add-active" if is_active else "button-add"))

                        ui.button(
                            icon="close",
                            on_click=lambda label_dict=label: [self._remove_label(label_name=label_dict["name"])],
                        ).classes("button-base button-remove")

            ui.button(
                self._BUTTON_ADD_LABEL,
                on_click=lambda: [self.view_model.on_add_label(), self._render_label_section.refresh()],
            ).classes("button-base button-primary mt-2")

    @ui.refreshable
    def _render_assigned_columns_grid(self):
        in_assignment_mode = self.active_label is not None

        column_to_label_map = {}
        for label_name, assigned_cols in self.view_model.label_to_assigned_column.items():
            for col in assigned_cols:
                column_to_label_map[str(col)] = label_name

        with ui.row().classes("w-full gap-4 items-start mt-8"):
            for alt_name, cols in self.view_model.alternative_to_assigned_column.items():
                single_col_grid = "grid-template-columns: 1fr;"

                card_classes = "table-card z-60"
                if in_assignment_mode:
                    card_classes += " outline outline-app-primary-green shadow-lg"

                with ui.card().classes(card_classes).style("width: 18rem; flex: 0 0 auto;"):
                    with ui.element("div").style(single_col_grid).classes("grid-row"):
                        ui.label(alt_name).classes("table-cell table-cell-header font-bold truncate")

                    with ui.column().classes("w-full gap-0"):
                        if not cols:
                            with ui.element("div").style(single_col_grid).classes("grid-row"):
                                ui.label(self._LABEL_NO_COLUMNS).classes("table-cell opacity-50 italic text-xs")
                        else:
                            for col_name in cols:
                                assigned_label_name = column_to_label_map.get(str(col_name))

                                with ui.element("div").style(single_col_grid).classes("grid-row"):
                                    with ui.row().classes(
                                        "table-cell w-full items-center justify-between no-wrap gap-2"
                                    ):

                                        with ui.row().classes("items-start flex-grow overflow-hidden"):
                                            if in_assignment_mode and not assigned_label_name:
                                                with ui.element("div").classes("cursor-pointer flex-grow").on(
                                                    "click", lambda _, cn=col_name: self._complete_assignment(cn)
                                                ):
                                                    ui.label(str(col_name)).classes("truncate w-full")
                                            else:
                                                with ui.column().classes("gap-0 flex-grow overflow-hidden"):
                                                    ui.label(str(col_name)).classes("truncate w-full")
                                                    if assigned_label_name:
                                                        ui.label(str(assigned_label_name)).classes("label-label")
                                        with ui.element("div").classes("flex-none ml-auto"):
                                            if in_assignment_mode and not assigned_label_name:
                                                ui.button(
                                                    icon="add",
                                                    on_click=lambda _, cn=col_name: self._complete_assignment(cn),
                                                ).classes("button-base button-add")

                                            if assigned_label_name:
                                                ui.button(
                                                    icon="remove",
                                                    on_click=lambda _, cn=col_name: self._handle_remove_assignment(cn),
                                                ).classes("button-base button-remove")

    @ui.refreshable
    def _render_assignment_footer(self):
        if self.active_label:
            with ui.element("div").classes("assignment-footer"):
                ui.icon("info").classes("text-xl")
                ui.label(f"Pick a field for: {self.active_label}")

                ui.button("Cancel", on_click=self._cancel_assignment).classes("button-base")

    def _start_assignment(self, label_name):
        self.active_label = label_name
        self._refresh_ui()

    def _cancel_assignment(self):
        if self.active_label:
            self.active_label = None
            self._refresh_ui()

    def _complete_assignment(self, column_name):
        if self.active_label:
            col_id = self.view_model.columns_to_column_ids.get(column_name)
            self.view_model.on_assign_field(self.active_label, col_id)
            self._refresh_ui()

    def _handle_remove_assignment(self, column_name: str):
        self.view_model.on_remove_assignment(column_name)

        self._refresh_ui()

    def _refresh_ui(self):
        self._render_label_section.refresh()
        self._render_assigned_columns_grid.refresh()
        self._render_assignment_footer.refresh()

    def _set_old_label_name(self, name: str):
        self._old_label_name = name

    def _add_label(self):
        self.view_model.on_add_label()
        self._refresh_ui()

    def _remove_label(self, label_name: str):
        self.view_model.on_remove_label(label_name)
        self._cancel_assignment()
        self._refresh_ui()

    def _handle_rename_label(self, old_name, new_name):

        if not new_name or not new_name.strip():
            return

        existing_names = [
            label_dict["name"] for label_dict in self.view_model.label_to_regex if label_dict["name"] != old_name
        ]
        if new_name in existing_names:
            return

        if old_name != new_name:
            self.view_model.on_set_label_name(label=old_name, new_name=new_name)
            if self.active_label == old_name:
                self.active_label = new_name
            self._refresh_ui()
