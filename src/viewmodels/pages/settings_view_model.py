from pathlib import Path

from src.models.configuration.settings import Settings
from src.models.data.alias import Alias
from src.viewmodels.model_communicator import ModelCommunicator
from src.viewmodels.model_object_finder import ModelObjectFinder
from src.viewmodels.navigable_view_model import NavigableViewModel
from src.viewmodels.navigation_manager import NavigationManager


class SettingsViewModel(NavigableViewModel):

    VIEW_MODEL_NAME = "Settings"
    VIEW_MODEL_ROUTE_PATH = "settings"
    LABEL_DICT_NAME = "name"
    LABEL_DICT_REGEX = "regex"
    ALIAS_DICT_NAME = "name"
    NEW_LABEL_NAME = ""
    NEW_ALIAS_NAME = ""
    NEW_LABEL_REGEX = ""
    DEFAULT_LABEL_NAME = "basic_label"
    DEFAULT_COLOR_CODE = "#000000"

    def __init__(self, *, navigation_manager: NavigationManager, model_communicator: ModelCommunicator):
        """
        Initializes the view model of the settings page.

        :param model_communicator: The communicator used to access required column services.
        :param navigation_manager: The manager responsible for navigation between pages.
        """
        super().__init__(navigation_manager=navigation_manager, model_communicator=model_communicator)
        self.name = self.NEW_ALIAS_NAME
        self.labels: list[dict[str, str]] = []
        self.aliases: list[dict[str, str]] = []
        self.separator = ""
        self.project_path = ""
        # Now stores list of items: {"original_threshold": float, "threshold": float, "color": str}
        self.color_scale: dict[str, list[dict]] = {}
        self.correlation_threshold: float = 0
        self.cores_count: int = 0
        self.availability_regex = ""
        self.selected_result = ""
        self._application_state = self._model_communicator.application_state
        self._current_project = self._application_state.loaded_project
        self.update()

    def update(self):
        self._current_project = self._application_state.loaded_project

        self.labels.clear()
        for label in Settings.get_instance().labels:
            if label.name != self.DEFAULT_LABEL_NAME:
                self.labels.append({self.LABEL_DICT_NAME: label.name, self.LABEL_DICT_REGEX: label.regex})

        self.aliases.clear()
        for alias in Settings.get_instance().aliases:
            self.aliases.append({self.ALIAS_DICT_NAME: alias.name})

        self.separator = Settings.get_instance().basic_separator
        self.project_path = str(Settings.get_instance().project_path)

        self.color_scale.clear()
        for result_title, scale in Settings.get_instance().result_color_scales.items():
            self.color_scale[result_title] = []
            for color_obj in scale.threshold_color_scale:
                self.color_scale[result_title].append(
                    {
                        "original_threshold": color_obj.threshold,
                        "threshold": color_obj.threshold,
                        "color": color_obj.color_code,
                    }
                )

        if not self.selected_result and self.color_scale:
            self.selected_result = list(self.color_scale.keys())[0]

        self.availability_regex = Settings.get_instance().availability_regex
        self.correlation_threshold = Settings.get_instance().correlation_threshold
        self.cores_count = Settings.get_instance().used_cores

    def validate_navigation(self):
        return None

    def on_set_label_regex(self, *, label: str, new_regex: str) -> bool:
        """
        This method updates the regex of an existing label.
        :param label: the name of the label
        :param new_regex: the new regex
        :return: True if the regex is updated, False otherwise.
        """
        if Settings.get_instance().update_label_regex(label_name=label, new_regex=new_regex):
            for label_dict in self.labels:
                if label_dict[self.LABEL_DICT_NAME] == label:
                    label_dict[self.LABEL_DICT_REGEX] = new_regex
            return True
        return False

    def on_set_correlation_threshold(self, correlation_threshold: float):
        if Settings.get_instance().update_correlation_threshold(correlation_threshold=correlation_threshold):
            self.correlation_threshold = correlation_threshold

    def on_set_cores_count(self, cores_count: int):
        if Settings.get_instance().update_cores_count(cores_count=cores_count):
            self.cores_count = cores_count

    def on_set_label_name(self, *, label: str, new_name: str) -> bool:
        """
        This method updates the name of an existing label.
        :param label: The name of the label
        :param new_name: The new name to be assigned
        :return:
        """
        if Settings.get_instance().update_label_name(old_name=label, new_name=new_name):
            for label_dict in self.labels:
                if label_dict[self.LABEL_DICT_NAME] == label:
                    label_dict[self.LABEL_DICT_NAME] = new_name
            return True
        return False

    def on_add_label(self):
        """
        This method adds a new label with initially no name and regex to the view.
        :return: Whether the label was added.
        """
        if Settings.get_instance().add_label(name=self.NEW_LABEL_NAME, regex=self.NEW_LABEL_REGEX):
            self.labels.append({self.LABEL_DICT_NAME: self.NEW_LABEL_NAME, self.LABEL_DICT_REGEX: self.NEW_LABEL_REGEX})
            return True
        return False

    def on_remove_label(self, *, label: dict):
        """
        This method removes the label with the given name.
        :param label: the name of the label
        :return: Whether the label was removed.
        """
        name_to_remove = label[self.LABEL_DICT_NAME]
        if Settings.get_instance().remove_label(label=name_to_remove):
            self.labels.remove(label)
            return True
        return False

    def on_update_alias(self, *, alias: str, new_alias: str):
        """
        This method updates the alias of an existing alias.
        :param alias: the name of the alias to be updated
        :param new_alias: the new name to be assigned
        :return: Whether the alias was updated.
        """
        old_alias = ModelObjectFinder.find_alias_by_name(alias)
        if Settings.get_instance().update_alias(old_alias=old_alias, new_alias=new_alias):
            for alias_dict in self.aliases:
                if alias_dict[self.ALIAS_DICT_NAME] == alias:
                    alias_dict[self.ALIAS_DICT_NAME] = new_alias
            return True
        return False

    def on_add_alias(self):
        """
        This method adds a new alias initialized with no name.
        :return: Whether the alias was added.
        """
        if Settings.get_instance().add_alias(alias=Alias(name=self.NEW_ALIAS_NAME)):
            self.aliases.append({self.ALIAS_DICT_NAME: self.NEW_ALIAS_NAME})
            return True
        return False

    def on_remove_alias(self, alias: dict):
        """
        This method removes the alias with the given name from the existing aliases.
        :param alias: The name of the alias to be removed
        :return: Whether the alias was removed.
        """
        name_to_remove = alias[self.ALIAS_DICT_NAME]
        if Settings.get_instance().remove_alias(alias=Alias(name=name_to_remove)):
            self.aliases.remove(alias)
            return True
        return False

    def on_update_separator(self, separator: str):
        """
        This method updates the separator for the csv file.
        :param separator: the new separator
        :return: None
        """
        if len(separator) == 1:
            Settings.get_instance().basic_separator = separator

    def on_set_availability_regex(self, regex: str):
        """
        This method updates the regex for the availability column.
        :param regex: the new regex
        :return: None
        """
        Settings.get_instance().availability_regex = regex  # todo format prüfen?

    def on_update_project_path(self, project_path: str):
        """
        This method updates the path to the project folder.
        :param project_path: the new path
        :return: None
        """
        Settings.get_instance().project_path = Path(
            project_path
        )  # todo prüfen wir das irgendwie/ wie wird das umgesetzt?

    def on_change_column(self, result_title: str):
        self.selected_result = result_title

    def on_update_color_item_threshold(self, column: str, item: dict):
        if column not in self.color_scale:
            return
        old_threshold = item.get("original_threshold")
        new_threshold = item.get("threshold")

        if old_threshold == new_threshold:
            return

        color_code = item.get("color")
        settings = Settings.get_instance()
        if column in settings.result_color_scales:
            settings.result_color_scales[column].remove_threshold(old_threshold)
            settings.result_color_scales[column].add_threshold(new_threshold, color_code)

        item["original_threshold"] = new_threshold

    def on_update_color_item_color(self, column: str, item: dict, new_color: str):
        if column not in self.color_scale:
            return
        item["color"] = new_color
        settings = Settings.get_instance()
        if column in settings.result_color_scales:
            settings.result_color_scales[column].add_threshold(item["threshold"], new_color)

    def on_add_color(self, column: str):
        max_threshold = 0.0
        if column in self.color_scale and self.color_scale[column]:
            numeric_thresholds = [t["threshold"] for t in self.color_scale[column] if t["threshold"] != float("-inf")]
            if numeric_thresholds:
                max_threshold = max(numeric_thresholds) + 1.0

        Settings.get_instance().add_color_of_result(
            result_title=column, threshold=max_threshold, color_code=self.DEFAULT_COLOR_CODE
        )
        if column not in self.color_scale:
            self.color_scale[column] = []
        self.color_scale[column].append(
            {"original_threshold": max_threshold, "threshold": max_threshold, "color": self.DEFAULT_COLOR_CODE}
        )

    def on_remove_color_item(self, column: str, item: dict):
        threshold = item["original_threshold"]
        if column in Settings.get_instance().result_color_scales:
            Settings.get_instance().result_color_scales[column].remove_threshold(threshold)
        if column in self.color_scale:
            try:
                self.color_scale[column].remove(item)
            except ValueError:
                pass

    def on_reset_settings(self):
        Settings.get_instance().reset_settings()
        self.update()
        self._navigation_manager.reload_settings()

    def on_previous_page(self):
        Settings.get_instance().save()
        self._navigation_manager.exit_settings()

    def on_save_settings(self) -> bool:
        """This method handles the event of saving the project.
        :return: True, if the project was saved successfully, False otherwise."""
        return Settings.get_instance().save()
