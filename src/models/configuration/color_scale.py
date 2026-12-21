from typing import Final

from pydantic import BaseModel, field_validator

from .color import Color


class ColorScale(BaseModel):
    """
    This class represents a color scale of results.
    Every color scale will be assigned to one ResultType in the Settings class.
    :var threshold_color_scale: The threshold value for the color.

    """

    _DEFAULT_COLOR: Final = "000000"
    threshold_color_scale: list[Color] = [Color(color_code=_DEFAULT_COLOR, threshold=float("-inf"))]

    @field_validator("threshold_color_scale")
    @classmethod
    def sort_thresholds(cls, v: list[Color]) -> list[Color]:
        return sorted(v, key=lambda x: x.threshold)

    def add_threshold(self, threshold: float, color: str) -> None:
        """This method adds the given color and its threshold to the current list with colors.
        If the threshold already exists, it will be overwritten.

        :arg threshold: The threshold value for the color.
        :arg color: The color code of the color.
        """
        self.remove_threshold(threshold)  # in case the threshold is already used, it gets overwritten
        self.threshold_color_scale.append(Color(threshold=threshold, color_code=color))
        self.threshold_color_scale.sort(key=lambda x: x.threshold)

    def remove_threshold(self, threshold: float) -> None:
        """This method removes a color from the current list based on the given threshold.

        :arg threshold: The threshold value for the color, that should be removed.
        """
        for color_scale in self.threshold_color_scale:
            if color_scale.threshold == threshold:
                self.threshold_color_scale.remove(color_scale)
