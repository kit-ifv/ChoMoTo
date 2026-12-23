import os
from pathlib import Path
from typing import ClassVar, Dict, Final

from pydantic import BaseModel, Field, PrivateAttr

from ..data.alias import Alias
from ..data.label import Label
from .color_scale import ColorScale


class Settings(BaseModel):
    """This class represents a settings object of the application.

    Settings object will be a singleton, one for all projects of the application.
    It will always be loaded from a JSON file at the start of the application.
    This JSON file will be updated after every closing of Settings window.

    :var _instance (Settings): The singleton instance of the Settings class.
    :var _load_path (Path): The path to the JSON file, that stores the settings.
    :var result_color_scales (dict[ResultType, ColorScale]): The dict that assigns color scales to result types.
    :var labels (list[Label]): The list that stores basic label's.
    :var aliases (list[Alias]): The list of basic aliases.
    :var project_path (Path): The path to the basic project dictionary.
    :var basic_separator (str): The basic separator for the csv-files parsing.
    :var availability_regex (str): The regex that stores the basic availability regex for automatic column assignment.
    """

    _DEFAULT_SETTINGS_PATH: ClassVar[Path] = Path(__file__).parent / "default_settings.json"
    _DEFAULT_PROJECT_PATH: ClassVar[Path] = Path.home() / "Desktop" / "Chomoto"
    _CURRENT_SETTINGS_PATH: ClassVar[Path] = Path(__file__).parent / "settings.json"

    APP_VERSION: Final[str] = "v1.0.0"

    _instance: ClassVar["Settings | None"] = None
    _load_path: Path | None = PrivateAttr(default=None)

    result_color_scales: Dict[str, ColorScale] = Field(default_factory=dict)

    labels: list[Label] = Field(default_factory=list)
    aliases: list[Alias] = Field(default_factory=list)
    project_path: Path = Path.home() / "Desktop"
    basic_separator: str = ","
    availability_regex: str = "$_avail"
    correlation_threshold: float = 0.75
    used_cores: int = os.cpu_count()


    # ################## Pydantic related #######################

    @classmethod
    def load(cls, path: Path) -> "Settings":
        """
        This method loads the settings object from the given path if not already loaded.
        :param path: The path to load the settings from.
        :return: The loaded settings or the instance, if they were already loaded.
        """
        instance = cls.model_validate_json(path.read_text(encoding="utf-8"))
        instance._path = path
        if instance.project_path == Path(""):
            instance.project_path = cls._DEFAULT_PROJECT_PATH
        cls._instance = instance
        return cls._instance

    def save(self) -> bool:
        """
        This method saves the settings object as a json file.
        :return: Whether the settings were successfully saved.
        """
        try:
            (Settings._CURRENT_SETTINGS_PATH.write_text(self.model_dump_json(indent=2), encoding="utf-8"))
            return True
        except Exception:
            return False

    @classmethod
    def reset_settings(cls) -> bool:
        cls.load(cls._DEFAULT_SETTINGS_PATH)
        return cls._instance.save()

    # ################## functionality #######################

    @classmethod
    def get_instance(cls) -> "Settings":
        """
        This method returns the singleton instance of the Settings class.
        :return: The singleton instance of the Settings class.
        """
        if cls._instance is None:
            if Settings._CURRENT_SETTINGS_PATH.exists():
                cls._instance = Settings.load(Settings._CURRENT_SETTINGS_PATH)
            else:
                cls._instance = Settings.load(Settings._DEFAULT_SETTINGS_PATH)
        return cls._instance

    def add_label(self, name: str, regex: str) -> bool:
        """
        This method adds a given label to the list if a label with the same name already exists it gets overwritten.
        :param name: The name of the new label.
        :param regex: The regex of the new label.
        """
        new_label = Label(name=name, regex=regex)
        if new_label in self.labels:
            return False
        self.labels.append(new_label)
        return True

    def remove_label(self, label: str) -> bool:
        """
        This method removes an existing label based on the given name.
        :param label: The name of the label to be removed.
        :return: Whether the label was successfully removed.
        """
        for lab in self.labels:
            if lab.name == label:
                self.labels.remove(lab)
                return True
        return False

    def get_label_regex(self, label: str):
        """
        This method returns the regex assigned to the given label.
        :param label: The name of the label.
        :return: The regex assigned to the given label or None if it was not found.
        """
        for lab in self.labels:
            if lab.name == label:
                return lab.regex
        return None

    def update_correlation_threshold(self, correlation_threshold: float) -> bool:
        if 1 >= correlation_threshold >= 0:
            self.correlation_threshold = correlation_threshold
            return True
        return False

    def update_cores_count(self, cores_count: int) -> bool:
        if 0 <= cores_count <= os.cpu_count():
            self.used_cores = cores_count
            return True
        return False

    def update_label_name(self, *, old_name: str, new_name: str) -> bool:
        """
        This method updates an existing label, changing its name.
        :param old_name: The name of the current label.
        :param new_name: The new name of the label.
        :return: Whether the label was successfully updated.
        """
        for label in self.labels:
            if label.name == old_name:
                label.name = new_name
                return True
        return False

    def update_label_regex(self, *, label_name: str, new_regex: str) -> bool:
        """
        This method updates an existing label, changing its regex.
        :param label_name: The name of the current label.
        :param new_regex: The new regex for the label.
        :return: Whether the label was successfully updated.
        """
        for lab in self.labels:
            if lab.name == label_name:
                lab.regex = new_regex
                return True
        return False

    def add_alias(self, alias: Alias) -> bool:
        """
        This method adds an alias with the given name to the list. If an alias with the same name already exists
        it gets overwritten.
        :param alias: The name of the new alias.
        """
        if alias in self.aliases:
            return False
        self.aliases.append(alias)
        return True

    def remove_alias(self, alias: Alias) -> bool:
        """
        This method removes an existing alias from the list.
        :param alias: The alias to be removed.
        :return: Whether the alias was successfully removed.
        """
        if alias in self.aliases:
            self.aliases.remove(alias)
            return True
        return False

    def update_alias(self, *, old_alias: Alias, new_alias: str) -> bool:
        """
        This method updates an existing alias, changing its name.
        :param old_alias: The current alias.
        :param new_alias: The new name of the new alias.
        :return: Whether the alias was successfully updated.
        """
        if old_alias in self.aliases:
            old_alias.name = new_alias
            return True
        return False

    def get_color_of_result(self, result_title: str) -> ColorScale:
        """
        This method returns the color assigned to the given result title.
        :param result_title: The given result title.
        :return: The color assigned to the given result type.
        """
        return self.result_color_scales[result_title]

    def add_color_of_result(self, result_title: str, threshold: float, color_code: str):
        """
        This method adds a new color to the result title's color scale.
        :param result_title: The given result title.
        :param threshold: The threshold of the new color in the color scale.
        :param color_code: The color code of the new color in the color scale.
        """
        if result_title not in self.result_color_scales.keys():
            self.result_color_scales[result_title] = ColorScale()
        self.result_color_scales[result_title].add_threshold(threshold=threshold, color=color_code)
