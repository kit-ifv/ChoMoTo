import os
from tkinter import Tk, filedialog

from nicegui import ui

from src.viewmodels.pages.start_view_model import StartViewModel
from src.views.pages.plain_page import PlainPage


class StartPage(PlainPage):  #
    """
    The start page of the application, serving as the central hub for project management.

    This page provides the following functionalities:
    * New Project Creation: Allows users to initialize a new project by defining a project title and uploading a
        data source (CSV or Excel file).
    * Open Existing Project: Enables users to resume work by selecting a project directory from their local file system.
    * Recent Projects: Displays a list of recently accessed projects for quick one-click access.
    * Navigation: Provides an entry point to the application's global settings.
    """

    _APP_VERSION = "v1.0.0"

    _SHORT_APPLICATION_NAME = "ChoMoTo"
    _FULL_APPLICATION_NAME = "Choice Modelling Tool"
    _SETTINGS_BUTTON = "Settings"
    _CREATE_PROJECT = "New Project"
    _OPEN_PROJECT = "Open Project"
    _RECENT_PROJECTS = "Recently opened"
    _RECENT_PROJECT_NAME = "Name"
    _RECENT_PROJECT_PATH = "Project path"
    _RECENT_PROJECT_MODIFIED = "Last modified"
    _PROJECT_NAME = "Project name"
    _DIALOG_CREATE_PROJECT = "Create New Project"
    _DIALOG_PROJECT_NAME = "Project name"
    _DIALOG_FILE_SELECT = "Select input file"
    _FILE_INPUT_PROMPT = "Choose a csv or excel input file"
    _SUPPORTED_FILES_NAME = "Supported files"
    _SUPPORTED_FILES_FORMATS = "*.csv *.xlsx *.xls"
    _FOLDER_INPUT_PROMPT = "Select Project Folder"
    _NAME_WARNING = "Please enter a project name."
    _INVALID_NAME_WARNING = "Project name contains invalid characters. Only [A-Z, a-z, 0-9] allowed."
    _NO_RECENT_PROJECTS = "No recent projects found"
    _CONFIRM_DELETE_TITLE = "Are you sure you want to permanently delete the project '{name}'?"
    _CONFIRM_CREATION_TITLE = (
        "A project with the name '{name}' already exists. Are you sure you want to continue and overwrite the project?"
    )
    _CONFIRM_DELETE = "Confirm"
    _CANCEL_DELETE = "Cancel"
    _BUTTON_LOAD_MORE = "Load more"
    _GRID_COLUMNS = "grid-template-columns: 2fr 3fr 1fr 40px;"
    _START_DISPLAY_LIMIT = 7

    def __init__(self, view_model: StartViewModel):
        self.view_model: StartViewModel = view_model
        super().__init__()
        self.display_limit = self._START_DISPLAY_LIMIT
        self.project_dialog = self._setup_new_project_dialog()
        self.create_ui()

    def create_ui(self):
        with ui.column().classes("start-screen"):
            with ui.column().classes("gap-0"):
                ui.label(self._SHORT_APPLICATION_NAME).classes("app-name")
                ui.label(self._FULL_APPLICATION_NAME).classes("app-full-name text-gray-400 text-xl")
            with ui.row().classes("gap-20 mt-16"):
                ui.button(self._CREATE_PROJECT, icon="add", on_click=self.project_dialog.open).classes("button-base")
                ui.button(self._OPEN_PROJECT, icon="o_folder", on_click=self._handle_open_project).classes(
                    "button-base"
                )

            self._render_recent_projects()

            ui.button(self._SETTINGS_BUTTON, icon="o_settings", on_click=self.view_model.on_settings).classes(
                "button-base mt-auto"
            )

        # Fixed position keeps the label out of the layout flow, so it can't affect section spacing.
        ui.label(self._APP_VERSION).classes("app-version fixed bottom-4 right-6 text-gray-400 text-sm")

    @ui.refreshable
    def _render_recent_projects(self):
        ui.label(self._RECENT_PROJECTS).classes("text-app-secondary mt-16 text-lg")
        with ui.column().classes("w-full gap-0"):
            recent_projects = self.view_model.recent_projects
            if recent_projects:
                with ui.row().classes("grid-layout text-app-secondary w-full px-4").style(self._GRID_COLUMNS):
                    ui.label(self._RECENT_PROJECT_NAME).classes("grid-layout-header")
                    ui.label(self._RECENT_PROJECT_PATH).classes("grid-layout-header")
                    ui.label(self._RECENT_PROJECT_MODIFIED).classes("grid-layout-header")
                    ui.label("").classes("grid-layout-header")

                displayed_projects = recent_projects[: self.display_limit]

                for project in displayed_projects:
                    with ui.row().classes(
                        "start-page-grid-row grid-layout text-app-secondary w-full items-center py-2"
                    ).style(self._GRID_COLUMNS) as row:
                        row.on("click", lambda _, p=project: self.view_model.on_recent_project(p))
                        ui.label(project["name"]).classes("truncate")
                        with ui.row().classes("items-center gap-2 overflow-hidden w-full flex-nowrap"):
                            ui.label(project["path"]).classes("truncate")
                            ui.button(icon="o_folder_open").classes("button-base").on(
                                "click.stop", lambda _, p=project: self.view_model.on_open_specific_project_folder(p)
                            )
                        ui.label(project["date"]).classes("truncate")

                        def confirm_delete(p):
                            with ui.dialog() as dialog, ui.card().classes("dialog"):
                                ui.label(self._CONFIRM_DELETE_TITLE.format(name=p["name"])).classes(
                                    "text-xl font-bold mb-2"
                                )
                                with ui.row().classes("w-full justify-end gap-4 mt-4"):
                                    ui.button(
                                        self._CONFIRM_DELETE,
                                        on_click=lambda: (
                                            self.view_model.on_delete_project(p),
                                            dialog.close(),
                                            self._render_recent_projects.refresh(),
                                        ),
                                    ).classes("button-base button-secondary text-button-remove")
                                    ui.button(self._CANCEL_DELETE, on_click=dialog.close).classes(
                                        "button-base button-primary"
                                    )
                            dialog.open()

                        ui.button(icon="o_delete").classes("button-base button-remove-secondary mr-4").on(
                            "click.stop", lambda _, p=project: confirm_delete(p)
                        )

                if len(recent_projects) > self.display_limit:

                    def load_more():
                        self.display_limit += self._START_DISPLAY_LIMIT
                        self._render_recent_projects.refresh()

                    with ui.row().classes("w-full justify-end mt-4"):
                        ui.button(self._BUTTON_LOAD_MORE, on_click=load_more).classes(
                            "button-base bg-transparent border border-gray-400"
                            "text-gray-400 hover:text-white hover:border-white"
                        )
            else:
                ui.label(self._NO_RECENT_PROJECTS).classes("text-app-secondary mt-4")

    def _show_confirm_creation_dialog(self, name: str):
        with ui.dialog() as dialog, ui.card().classes("dialog"):
            ui.label(self._CONFIRM_CREATION_TITLE.format(name=name)).classes("text-xl font-bold mb-2")
            with ui.row().classes("w-full justify-end gap-4 mt-4"):
                ui.button(
                    self._CONFIRM_DELETE,
                    on_click=lambda: (dialog.close(), ui.timer(0.1, lambda: self._finalize_creation(name), once=True)),
                ).classes("button-base button-secondary text-button-remove")

                ui.button(self._CANCEL_DELETE, on_click=dialog.close).classes("button-base button-primary")
        dialog.open()

    def _setup_new_project_dialog(self):
        with ui.dialog() as dialog, ui.card().classes("dialog"):
            ui.label(self._DIALOG_CREATE_PROJECT).classes("text-xl font-bold mb-4")

            with ui.row().classes("w-full gap-4"):
                self.name_input = (
                    ui.input(
                        label=self._DIALOG_PROJECT_NAME,
                        on_change=lambda e: setattr(self.view_model, "project_name", e.value),
                    )
                    .classes("input-base input-label")
                    .props("no-error-icon hide-bottom-space")
                )
                self.name_input.validation = {
                    self._NAME_WARNING: lambda value: bool(value and value.strip()),
                    self._INVALID_NAME_WARNING: lambda value: self.view_model.check_name(value),
                }
                with self.name_input.add_slot("prepend"):
                    ui.icon("o_edit")

            ui.button(self._DIALOG_FILE_SELECT, icon="file_open", on_click=lambda: self._quick_create()).classes(
                "w-full button-base button-primary mt-5"
            ).bind_enabled_from(self.name_input, "value", backward=self.view_model.check_name)

        return dialog

    def _quick_create(self):
        name = self.name_input.value
        if self.view_model.check_name(name):
            if self.view_model.check_new_project(name):
                self._finalize_creation(name)
            else:
                self._show_confirm_creation_dialog(name)
        else:
            ui.notify(self._INVALID_NAME_WARNING, type="warning", group="warning")

    def _finalize_creation(self, name: str):
        path = self._open_file_dialog()
        if path:
            self.view_model.on_new_project(survey_data_path=path, name=name)
            self.project_dialog.close()

    @staticmethod
    def _get_path(func, **kwargs) -> str:
        root = Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        result = func(**kwargs)
        root.destroy()
        return result

    def _open_file_dialog(self) -> str:
        # If we are testing, don't open the Tkinter window!
        if os.environ.get("CHOMOTO_TEST_MODE") == "True":
            return "tests/system/test_file.csv"

        return self._get_path(
            filedialog.askopenfilename,
            title=self._FILE_INPUT_PROMPT,
            filetypes=[(self._SUPPORTED_FILES_NAME, self._SUPPORTED_FILES_FORMATS)],
        )

    def _handle_open_project(self):
        path = self._get_path(filedialog.askdirectory, title=self._FOLDER_INPUT_PROMPT)
        if path:
            self.view_model.on_open_project(path)
