import re
from functools import cached_property
from pathlib import Path

from src.viewmodels.model_communicator import ModelCommunicator
from src.viewmodels.navigable_view_model import NavigableViewModel
from src.viewmodels.navigation_manager import NavigationManager
from src.views.Notifier import Notifier


class StartViewModel(NavigableViewModel):
    """This class represents a view model for the data load page."""

    VIEW_MODEL_NAME = "Start"
    """The name of the view model for the navigation."""

    VIEW_MODEL_ROUTE_PATH = "start"
    """The route path of the view model for the nice-gui sub-page identification."""

    _PROP_RECENT_PROJECTS = "recent_projects"
    _PROJECT_NAME_TAG = "name"
    _PROJECT_PATH_TAG = "path"
    _PROJECT_DATE_TAG = "date"
    _PROJECT_MTIME_TAG = "mtime"
    _PROJECT_DATA_FILE = "project_data.json"
    _DATE_FORMAT = "%A %d.%m.%Y, %H:%M"

    _OS_WINDOWS = "Windows"
    _OS_DARWIN = "Darwin"
    _CMD_EXPLORER = "explorer"
    _CMD_OPEN = "open"
    _CMD_XDG_OPEN = "xdg-open"

    _PROJECT_NAME_NOT_VALID_ERROR = "Project name is not valid - only letters and numbers are allowed."
    _ALLOWED_PROJECT_NAMES_REGEX = r"[A-Za-z0-9_ ]+"

    _ERROR_INVALID_PROJECT = "This folder is not a valid project folder."

    def __init__(self, *, navigation_manager: NavigationManager, model_communicator: ModelCommunicator):
        """
        Initializes the view model of the start page.

        :param model_communicator: The communicator used to access required column services.
        :param navigation_manager: The manager responsible for navigation between pages.
        """
        super().__init__(navigation_manager=navigation_manager, model_communicator=model_communicator)
        self._application_state = model_communicator.application_state
        self._current_project = self._model_communicator.application_state.loaded_project

    def update(self):
        self._clear_cache(self._PROP_RECENT_PROJECTS)
        self._current_project = self._model_communicator.application_state.loaded_project

    def on_new_project(self, name: str, survey_data_path: str):
        """This method handles an event of creating a new project."""
        if self._application_state.create_new_project(name=name, survey_data_path=Path(survey_data_path)):
            self._navigation_manager.next_page()
            self._clear_cache(self._PROP_RECENT_PROJECTS)

    def check_name(self, name: str):
        return re.fullmatch(self._ALLOWED_PROJECT_NAMES_REGEX, name)

    def check_new_project(self, name: str):
        return not any(project[self._PROJECT_NAME_TAG] == name for project in self.recent_projects)

    def validate_navigation(self):
        return None

    def on_open_project(self, project_path: str):
        """This method handles an event of opening an existing project from the given path.

        :param project_path: the project path of the project to be opened.
        """
        project_file = Path(project_path) / self._PROJECT_DATA_FILE
        if project_file.exists():
            if self._application_state.load_project(path=Path(project_path)):
                self._navigation_manager.next_page()
            self._clear_cache(self._PROP_RECENT_PROJECTS)
        else:
            Notifier.error(self._ERROR_INVALID_PROJECT)

    def on_recent_project(self, project: dict):
        """This method handles an event of opening a project from the recent project list.

        :param project: the project dictionary to be opened.
        """
        if self._application_state.load_project(Path(project[self._PROJECT_PATH_TAG])):
            self._navigation_manager.next_page()
        self._clear_cache(self._PROP_RECENT_PROJECTS)

    def on_delete_project(self, project: dict):
        """This method handles deleting a project from the file system.

        :param project: the project dictionary to be deleted.
        """
        import shutil

        project_path = Path(project[self._PROJECT_PATH_TAG])
        if project_path.exists() and project_path.is_dir():
            try:
                shutil.rmtree(project_path)
                self._clear_cache(self._PROP_RECENT_PROJECTS)
            except Exception as e:
                print(f"Failed to delete project: {e}")

    def on_open_specific_project_folder(self, project: dict):
        """Opens the specific project folder in the operating system's file explorer."""
        import platform
        import subprocess

        project_path = Path(project[self._PROJECT_PATH_TAG])
        if project_path.exists() and project_path.is_dir():
            try:
                if platform.system() == self._OS_WINDOWS:
                    subprocess.Popen([self._CMD_EXPLORER, str(project_path)])
                elif platform.system() == self._OS_DARWIN:
                    subprocess.Popen([self._CMD_OPEN, str(project_path)])
                else:
                    subprocess.Popen([self._CMD_XDG_OPEN, str(project_path)])
            except Exception as e:
                print(f"Failed to open project folder: {e}")

    @cached_property
    def recent_projects(self) -> list[dict[str, str]]:
        """
        Scans the project path for projects (folders with project_data.json) and returns them
        sorted by modification date.

        :return: A list of dictionaries containing project details.
        """
        import datetime

        from src.models.configuration.settings import Settings

        settings = Settings.get_instance()
        base_path = settings.project_path

        projects = []
        if base_path.exists() and base_path.is_dir():
            for folder in base_path.iterdir():
                if folder.is_dir():
                    project_file = folder / self._PROJECT_DATA_FILE
                    if project_file.exists():
                        mtime = project_file.stat().st_mtime
                        date_str = datetime.datetime.fromtimestamp(mtime).strftime(self._DATE_FORMAT)
                        projects.append(
                            {
                                self._PROJECT_NAME_TAG: folder.name,
                                self._PROJECT_PATH_TAG: str(folder),
                                self._PROJECT_DATE_TAG: date_str,
                                self._PROJECT_MTIME_TAG: mtime,
                            }
                        )

        projects.sort(key=lambda x: x[self._PROJECT_MTIME_TAG], reverse=True)
        return projects
