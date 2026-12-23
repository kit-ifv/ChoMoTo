from pathlib import Path

from src.models.configuration.settings import Settings
from src.models.project.project import Project
from src.models.project.project_saving import ProjectMapper, ProjectModel
from src.views.Notifier import Notifier
from src.models.configuration.version_compatibility import is_compatible


class ApplicationState:
    def __init__(self, settings: Settings, loaded_project: Project | None, recent_projects: dict[str, Path]):
        self.settings = settings
        self.loaded_project = loaded_project
        self.recent_projects = recent_projects

    def load_project(self, path: Path) -> bool:
        """
        This method is used to load a project from the given path.
        A notification is shown if the project was saved with a different app version.
        :param path: The path were the project is stored.
        :return: Whether the project was loaded successfully.
        """
        try:
            project_config_path = path / "project_data.json"
            project_model = ProjectModel.model_validate_json(project_config_path.read_text(encoding="utf-8"))
            project_model.path = path

            current_version = Settings.get_instance().APP_VERSION
            project_version = project_model.app_version or "unknown"
            if not is_compatible(project_version, current_version):
                Notifier.error(
                    f"The project was saved with app version {project_version}, "
                    f"which is not compatible with the current app version {current_version}."
                )
                return False

            self.loaded_project = ProjectMapper.from_model(project_model)
        except (ValueError, OSError) as e:
            Notifier.error(f"Failed to load the project from the given path: {e}")
            return False
        return True

    def create_new_project(self, name: str, survey_data_path: Path) -> bool:
        """
        This method is used to create a new project.
        :param name: The name of the new project.
        :param survey_data_path: The path to the survey data file.
        :return: Whether the project was created successfully.
        """
        project = Project.create(name=name, path=survey_data_path)
        if project is None:
            return False
        self.recent_projects[name] = project.survey_data_path
        self.loaded_project = project
        return True

    def save_project(self) -> bool:
        """
        This method is used to save the current project.
        :return: Whether the project was saved successfully.
        """
        self.settings.save()
        project = self.loaded_project
        if project is None:
            return False
        return project.save_as()
