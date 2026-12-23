import json
from pathlib import Path
from typing import Final

_COMPATIBILITY_FILE: Final[Path] = Path(__file__).with_name("version_compatibility.json")


def is_compatible(project_version: str, app_version: str) -> bool:
    """
    Checks whether a project saved with project_version can be opened with app_version.
    :param project_version: The app version the project was saved with.
    :param app_version: The version of the running app.
    :return: Whether the versions are compatible.
    """
    if project_version == app_version:
        return True
    compatibility = json.loads(_COMPATIBILITY_FILE.read_text(encoding="utf-8"))
    return project_version in compatibility.get(app_version, [])