import tkinter as tk
from tkinter import filedialog

from nicegui import ui

from src.viewmodels.pages.settings_view_model import SettingsViewModel
from src.views.components.settings_navbar import SettingsNavbar
from src.views.pages.plain_page import PlainPage


class SettingsPage(PlainPage):
    """
    The configuration page for application-wide settings and parameters.

    This page provides a comprehensive interface to customize standard parameters of the application:
    * Label Management: Define and edit standardized labels and their associated regex patterns for data identification.
    * Alias Configuration: Define standard aliases for better data readability.
    * System Configurations: Adjust global parameters such as file separators and project paths.
    * Visual Customization: Configure dynamic color scales and thresholds for data visualization across different data
        columns.

    The page uses a multi-column layout with refreshable UI sections to ensure a smooth editing experience without
    full-page reloads.
    """

    _PAGE_NAME = "Settings"
    _PAGE_DESCRIPTION = "Adjust the standard parameters and defaults of the application."
    _PAGE_HELP = (
        "Application-wide settings that are used as defaults in all projects.\n\n"
        "Hover on the question mark right to chosen setting, to see longer explanation\n\n"
        "Use 'Reset settings' to restore the defaults and 'Exit and save' to store your changes and leave."
    )
    _RESET_BUTTON = "Reset settings"
    _PREVIOUS_PAGE = "Exit and save"

    _LABEL_CARD = "Standard Labels"
    _LABEL_CARD_LABEL_OVERVIEW = "Label"
    _LABEL_CARD_LABEL_NAME = "Name"
    _LABEL_CARD_LABEL_REGEX = "Regex"
    _LABEL_CARD_DELETE_LABEL = ""
    _LABEL_CARD_NAME_INPUT = "Label Name"
    _LABEL_CARD_REGEX_INPUT = "Regex Pattern"
    _ADD_LABEL_BUTTON = "Add label"

    _ALIAS_CARD = "Standard Aliases"
    _ALIAS_HEADER_ALIAS = "Alias"
    _ALIAS_HEADER_NAME = "Name"
    _ALIAS_HEADER_DELETE = ""
    _ALIAS_INPUT_PLACEHOLDER = "Alias Name"
    _ADD_ALIAS_BUTTON = "Add alias"

    _CONFIG_SEPARATOR_TITLE = "Standard separator"
    _CONFIG_REGEX_TITLE = "Standard availability regex"
    _CONFIG_PROJECT_PATH_TITLE = "Project path"
    _CONFIG_CORRELATION_THRESHOLD_TITLE = "Correlation threshold"
    _CONFIG_CORES_COUNT_TITLE = "CPU cores"

    _COLOR_SCALE_TITLE = "Color scale"
    _COLOR_SCALE_NO_COLUMN = "No column selected"
    _COLOR_SCALE_SELECT_PLACEHOLDER = "Choose result"
    _COLOR_SCALE_ADD_BUTTON = "Add Color"
    _COLOR_SCALE_BASE_LABEL = "Base color"
    _COLOR_SCALE_THRESHOLD_PREFIX = "Threshold"

    _LABEL_CARD_HELP = (
        "Standard labels are predefined labels with a regex pattern (format: ^rgx$).\n"
        "They are used as defaults in new projects to automatically identify and group data fields "
        "that belong together."
    )
    _ALIAS_CARD_HELP = (
        "Standard aliases are descriptive names for your alternatives.\n"
        "They can be assigned to alternatives on the Alternatives page and are then used consistently "
        "throughout the project."
    )
    _CONFIG_SEPARATOR_HELP = (
        "The default CSV separator (e.g. ',' or ';') used when importing data files.\n"
        "It can still be changed per project on the data preview page."
    )
    _CONFIG_REGEX_HELP = (
        "Default regex (format: ^rgx$) used to automatically find the availability columns of the alternatives."
    )
    _CONFIG_PROJECT_PATH_HELP = (
        "The folder in which your projects are stored. Use the button inside the field to pick a folder."
    )
    _CONFIG_CORRELATION_THRESHOLD_HELP = (
        "Maximum allowed correlation (0 to 1) between influence factors in the automatic model search.\n"
        "Factors whose correlation exceeds this value are not combined in the same model."
    )
    _CONFIG_CORES_COUNT_HELP = (
        "Number of CPU cores used for the automatic model estimation calculations.\n"
        "More cores speed up the automatic model search but make the computer busier."
    )
    _COLOR_SCALE_HELP = (
        "Defines how values in the results tables are colored.\n"
        "Choose a result column, set the base color and add thresholds with their own colors. "
        "Values above a threshold are shown in that threshold's color."
    )

    _EMPTY_NAME_WARNING = "Name cannot be empty."
    _DUPLICATE_LABEL_WARNING = "Label name already exists."
    _DUPLICATE_ALIAS_WARNING = "Alias name already exists."

    def __init__(self, view_model: SettingsViewModel):
        self.view_model: SettingsViewModel = view_model
        super().__init__()
        self._old_label_name = ""
        self._old_alias_name = ""
        self.create_ui()

    def create_ui(self):
        with ui.row().classes("w-screen h-screen gap-2"):
            SettingsNavbar(self.view_model)
            with ui.column().classes("page-container"):
                self._render_header()
                with ui.row().classes("column-layout"):
                    with ui.column().classes("settings-column-item mt-4"):
                        self._render_label_section()
                        self._render_alias_section()

                    with ui.column().classes("settings-column-item mt-4"):
                        self._render_config_cards()
                        self._render_color_scale_section()

                with ui.row().classes("page-footer settings-footer"):
                    ui.button(self._RESET_BUTTON, on_click=lambda: self.view_model.on_reset_settings()).classes(
                        "button-base button-primary"
                    )
                    ui.button(self._PREVIOUS_PAGE, on_click=self.view_model.on_previous_page).classes(
                        "button-base button-primary"
                    )

    @staticmethod
    def _render_setting_title(title: str, help_text: str):
        """Renders a setting title with a help icon that shows an explanation on hover."""
        with ui.element("div").classes("flex flex-row items-center gap-2"):
            ui.label(title).classes("text-l")
            with ui.icon("o_help_outline", color="grey").classes("cursor-pointer text-base"):
                with ui.tooltip().classes("bg-app-secondary-grey text-sm max-w-md"):
                    ui.label(help_text).classes("whitespace-pre-line")

    def _render_header(self):
        """Renders the page header (name, description and help icon) in the same look as NavigablePage."""
        with ui.element("div").classes("w-full flex flex-row justify-between items-center"):
            with ui.element("div").classes("flex flex-col items-start"):
                with ui.element("div").classes("flex flex-row items-center gap-2"):
                    ui.label(self._PAGE_NAME).classes("text-xl font-bold")
                    with ui.icon("o_help_outline", color="grey").classes("cursor-pointer text-xl"):
                        with ui.tooltip().classes("bg-app-secondary-grey text-sm max-w-md"):
                            ui.label(self._PAGE_HELP).classes("whitespace-pre-line")
                ui.label(self._PAGE_DESCRIPTION).classes("text-sm text-app-primary-grey")

    def _render_label_section(self):
        @ui.refreshable
        def label_editor():
            with ui.card().classes("settings-card"):
                self._render_setting_title(self._LABEL_CARD, self._LABEL_CARD_HELP)
                with ui.column().classes("w-full gap-0"):
                    with ui.row().classes("grid-layout grid-layout-4-col"):
                        for header in [
                            self._LABEL_CARD_LABEL_OVERVIEW,
                            self._LABEL_CARD_LABEL_NAME,
                            self._LABEL_CARD_LABEL_REGEX,
                            self._LABEL_CARD_DELETE_LABEL,
                        ]:
                            ui.label(header).classes("grid-header")

                    for index, label in enumerate(self.view_model.labels):
                        with ui.row().classes("grid-layout grid-layout-4-col"):
                            ui.label(str(index + 1)).classes("text-app-secondary-grey")
                            ui.input(placeholder=self._LABEL_CARD_NAME_INPUT, value=label["name"]).on(
                                "blur",
                                lambda e, label_dict=label: self._handle_label_rename(label_dict, e.sender.value),
                            ).on("focus", lambda e, label_dict=label: self._set_old_label_name(label_dict["name"])).on(
                                "keydown.enter", lambda e: e.sender.run_method("blur")
                            ).classes(
                                "input-base"
                            ).props(
                                "hide-bottom-space"
                            ).validation = {
                                self._EMPTY_NAME_WARNING: lambda v: bool(v and v.strip()),
                                self._DUPLICATE_LABEL_WARNING: lambda v, original_name=label["name"]: v == original_name
                                or v not in [other["name"] for other in self.view_model.labels],
                            }

                            with ui.input(placeholder=self._LABEL_CARD_REGEX_INPUT).bind_value(label, "regex").on(
                                "blur",
                                lambda: self.view_model.on_set_label_regex(
                                    label=label["name"], new_regex=label["regex"]
                                ),
                            ).on("keydown.enter", lambda e: e.sender.run_method("blur")).classes(
                                "input-base"
                            ) as regex_input:
                                with regex_input.add_slot("append"):
                                    ui.icon("o_info", color="grey").tooltip("Format: ^rgx$")

                            ui.button(
                                icon="close",
                                on_click=lambda label_dict=label: [
                                    self.view_model.on_remove_label(label=label_dict),
                                    label_editor.refresh(),
                                ],
                            ).classes("button-base button-remove")

                ui.button(
                    self._ADD_LABEL_BUTTON, on_click=lambda: [self.view_model.on_add_label(), label_editor.refresh()]
                ).classes("button-base button-primary mt-2")

        self.label_editor = label_editor
        self.label_editor()

    def _render_alias_section(self):
        @ui.refreshable
        def alias_editor():
            with ui.card().classes("settings-card"):
                self._render_setting_title(self._ALIAS_CARD, self._ALIAS_CARD_HELP)
                with ui.column().classes("w-full gap-0"):
                    with ui.row().classes("grid-layout grid-layout-3-col"):
                        for header in [self._ALIAS_HEADER_ALIAS, self._ALIAS_HEADER_NAME, self._ALIAS_HEADER_DELETE]:
                            ui.label(header).classes("grid-header")

                    for index, alias in enumerate(self.view_model.aliases):
                        frozen_original_name = str(alias["name"])

                        with ui.row().classes("grid-layout grid-layout-3-col"):
                            ui.label(str(index + 1)).classes("text-app-secondary-grey")

                            ui.input(placeholder=self._ALIAS_INPUT_PLACEHOLDER, value=frozen_original_name).on(
                                "blur",
                                lambda e, a=alias, old=frozen_original_name: self._handle_alias_rename(
                                    a, e.sender.value, old
                                ),
                            ).on("keydown.enter", lambda e: e.sender.run_method("blur")).classes("input-base").props(
                                "hide-bottom-space"
                            )

                            ui.button(
                                icon="close",
                                on_click=lambda alias_dict=alias: [
                                    self.view_model.on_remove_alias(alias=alias_dict),
                                    alias_editor.refresh(),
                                ],
                            ).classes("button-base button-remove")

                ui.button(
                    self._ADD_ALIAS_BUTTON, on_click=lambda: [self.view_model.on_add_alias(), alias_editor.refresh()]
                ).classes("button-base button-primary mt-2")

        self.alias_editor = alias_editor
        self.alias_editor()

    def _render_config_cards(self):
        configs = [
            (
                self._CONFIG_SEPARATOR_TITLE,
                self._CONFIG_SEPARATOR_HELP,
                "separator",
                "o_view_column",
                self.view_model.on_update_separator,
            ),
            (
                self._CONFIG_REGEX_TITLE,
                self._CONFIG_REGEX_HELP,
                "availability_regex",
                "data_array",
                self.view_model.on_set_availability_regex,
            ),
            (
                self._CONFIG_PROJECT_PATH_TITLE,
                self._CONFIG_PROJECT_PATH_HELP,
                "project_path",
                "account_tree",
                self.view_model.on_update_project_path,
            ),
        ]

        with ui.row().classes("grid-layout grid-layout-2-col border-none"):
            for title, help_text, binding, icon_name, callback in configs:
                with ui.card().classes("settings-card card-half"):
                    self._render_setting_title(title, help_text)
                    with ui.input(placeholder=title).bind_value(self.view_model, binding).classes(
                        "input-base relative"
                    ) as config_input:
                        config_input.on(
                            "blur", lambda config_key=binding, cb=callback: cb(getattr(self.view_model, config_key))
                        )
                        with config_input.add_slot("prepend"):
                            ui.icon(icon_name)
                        if title == self._CONFIG_PROJECT_PATH_TITLE:
                            config_input.props('readonly input-style="padding-right: 24px"')
                            with config_input.add_slot("append"):
                                ui.button(on_click=lambda: self._handle_folder_picker(config_input, callback)).props(
                                    "icon=open_in_new"
                                ).style(
                                    "position: absolute; top: -4px; right: -4px; height: 24px; min-height: 24px;"
                                ).classes(
                                    "button-base button-add"
                                )
                        if title == self._CONFIG_REGEX_TITLE:
                            with config_input.add_slot("append"):
                                ui.icon("o_info", color="grey").tooltip("Format: ^rgx$")

            with ui.card().classes("settings-card card-half"):
                self._render_setting_title(
                    self._CONFIG_CORRELATION_THRESHOLD_TITLE, self._CONFIG_CORRELATION_THRESHOLD_HELP
                )
                with ui.number(
                    placeholder=self._CONFIG_CORRELATION_THRESHOLD_TITLE,
                    value=self.view_model.correlation_threshold,
                    format="%.2f",
                    min=0,
                    max=1,
                    step=0.1,
                ).classes("input-base relative") as threshold_input:
                    threshold_input.on(
                        "blur",
                        lambda: (
                            self.view_model.on_set_correlation_threshold(threshold_input.value)
                            if threshold_input.value is not None
                            else None
                        ),
                    )
                    with threshold_input.add_slot("prepend"):
                        ui.icon("o_percent")

            with ui.card().classes("settings-card card-half"):
                self._render_setting_title(self._CONFIG_CORES_COUNT_TITLE, self._CONFIG_CORES_COUNT_HELP)
                with ui.number(
                    placeholder=self._CONFIG_CORES_COUNT_TITLE,
                    value=self.view_model.cores_count,
                    min=1,
                    step=1,
                    precision=0,
                ).classes("input-base relative") as cores_input:
                    cores_input.on(
                        "blur",
                        lambda: (
                            self.view_model.on_set_cores_count(int(cores_input.value))
                            if cores_input.value is not None
                            else None
                        ),
                    )
                    with cores_input.add_slot("prepend"):
                        ui.icon("memory")

    def _render_color_scale_section(self):
        with ui.card().classes("settings-card mt-4"):
            self._render_setting_title(self._COLOR_SCALE_TITLE, self._COLOR_SCALE_HELP)

            @ui.refreshable
            def color_scale_dropdown():
                options = list(self.view_model.color_scale.keys())
                if not self.view_model.selected_result and options:
                    self.view_model.selected_result = options[0]

                ui.select(
                    options=options,
                    value=self.view_model.selected_result,
                    on_change=lambda e: [self.view_model.on_change_column(e.value), color_scale_editor.refresh()],
                ).props(
                    f"placeholder='{self._COLOR_SCALE_SELECT_PLACEHOLDER}' "
                    "dropdown-icon='keyboard_arrow_down' popup-content-class='select-menu-base'"
                ).classes(
                    "select-base mb-8 w-full"
                )

            @ui.refreshable
            def color_scale_editor():
                column_key = self.view_model.selected_result
                if not column_key or column_key not in self.view_model.color_scale:
                    ui.label(self._COLOR_SCALE_NO_COLUMN).classes("text-app-secondary-grey")
                    return

                items = self.view_model.color_scale[column_key]
                items.sort(key=lambda x: x["threshold"])

                with ui.row().classes("w-full grid-layout grid-layout-2-col gap-12 border-none"):
                    for index, item in enumerate(items):
                        self.render_color_item(item, index, column_key, color_scale_editor)
                ui.button(
                    self._COLOR_SCALE_ADD_BUTTON, on_click=lambda: self._handle_add_color(color_scale_editor)
                ).classes("button-base button-primary mt-4")

            color_scale_dropdown()
            color_scale_editor()

    def render_color_item(self, item, index, column_key, refresh_function):
        is_basis = item["original_threshold"] == float("-inf")

        with ui.column():
            if is_basis:
                ui.label(self._COLOR_SCALE_BASE_LABEL).classes("text-sm text-app-secondary-grey h-5 mt-2 mb-3")
            else:
                with ui.row().classes("items-center gap-2 no-wrap"):
                    ui.label(f"{self._COLOR_SCALE_THRESHOLD_PREFIX} {index}:").classes("text-sm")
                    ui.number(
                        value=item["threshold"],
                        step=0.1,
                        format="%.1f",
                    ).bind_value(item, "threshold").classes(
                        "input-base w-20 text-center"
                    ).on("blur", lambda _e, it=item: self.view_model.on_update_color_item_threshold(column_key, it))
                    ui.button(
                        icon="close",
                        on_click=lambda it=item: self._handle_remove_color(column_key, it, refresh_function),
                    ).classes("button-base button-remove")

            with ui.row().classes("color-picker-frame") as frame:
                swatch = ui.element("div").classes("color-swatch").style(f"background-color: {item['color']}")
                ui.icon("expand_more").classes("color-picker-icon")

                color_picker = ui.color_picker(
                    on_pick=lambda event, it=item: [
                        swatch.style(f"background-color: {event.color}"),
                        self.view_model.on_update_color_item_color(column=column_key, item=it, new_color=event.color),
                    ]
                )
                frame.on("click", color_picker.open)

    def _handle_add_color(self, refresh_function):
        self.view_model.on_add_color(self.view_model.selected_result)
        refresh_function.refresh()

    def _handle_remove_color(self, column_key, item, refresh_function):
        self.view_model.on_remove_color_item(column=column_key, item=item)
        refresh_function.refresh()

    def _set_old_label_name(self, name):
        self._old_label_name = name

    def _set_old_alias_name(self, name):
        self._old_alias_name = name

    @staticmethod
    def _open_native_directory_picker(initial_dir=None):
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        directory = filedialog.askdirectory(initialdir=initial_dir)
        root.destroy()
        return directory

    def _handle_folder_picker(self, input_element, callback):
        current_path = input_element.value if input_element.value else None

        path = self._open_native_directory_picker(initial_dir=current_path)
        if path:
            input_element.value = path
            callback(path)

    def _handle_label_rename(self, label_dict, new_name):
        new_name = new_name.strip()
        if new_name == self._old_label_name:
            return

        if not new_name or new_name in [
            label_dict["name"] for label_dict in self.view_model.labels if label_dict["name"] != self._old_label_name
        ]:
            return

        self.view_model.on_set_label_name(label=self._old_label_name, new_name=new_name)

        self.label_editor.refresh()

    def _handle_alias_rename(self, alias_dict, new_name, old_name):
        new_name = new_name.strip()

        if new_name == old_name:
            self.alias_editor.refresh()
            return

        if not new_name:
            ui.notify(self._EMPTY_NAME_WARNING, type="warning")
            self.alias_editor.refresh()
            return

        existing = [a["name"] for a in self.view_model.aliases if a["name"] != old_name]
        if new_name in existing:
            ui.notify(self._DUPLICATE_ALIAS_WARNING, type="warning")
            self.alias_editor.refresh()
            return

        alias_dict["name"] = new_name
        self.view_model.on_update_alias(alias=old_name, new_alias=new_name)

        self.alias_editor.refresh()
