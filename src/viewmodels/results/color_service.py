from src.models.configuration.settings import Settings

DEFAULT_COLOR = "#000000"


class ResultColorService:
    """Reads and prepares the color scales of result values."""

    def __init__(self, settings_provider=None):
        """
        :param settings_provider: A callable returning the settings. Defaults to the settings singleton.
        """
        self._settings_provider = settings_provider or Settings.get_instance

    def get_color(self, title: str, value: float) -> str:
        """Returns the color hex code for a given result type and value based on settings."""
        try:
            settings = self._settings_provider()
            if title not in settings.result_color_scales:
                return DEFAULT_COLOR

            color = DEFAULT_COLOR
            # Thresholds are sorted ascending: take the color of the largest threshold <= value.
            for entry in settings.result_color_scales[title].threshold_color_scale:
                if not value >= entry.threshold:
                    break
                color = entry.color_code

            return color if color.startswith("#") else f"#{color}"
        except (KeyError, AttributeError, ValueError):
            return DEFAULT_COLOR

    def ensure_scale_exists(self, title: str) -> None:
        """Creates and saves a default color scale if there is none for the result type."""
        settings = self._settings_provider()
        if title not in settings.result_color_scales:
            settings.add_color_of_result(result_title=title, threshold=float("-inf"), color_code=DEFAULT_COLOR)
            settings.save()
