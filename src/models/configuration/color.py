from typing import Annotated, Any, Union

from pydantic import BaseModel, BeforeValidator, PlainSerializer


def validate_threshold(v: Any) -> float:
    if isinstance(v, str) and v.lower() == "-infinity":
        return float("-inf")
    try:
        return float(v)
    except (ValueError, TypeError):
        return v


Threshold = Annotated[
    float,
    BeforeValidator(validate_threshold),
    PlainSerializer(lambda v: "-Infinity" if v == float("-inf") else v, return_type=Union[float, str]),
]


class Color(BaseModel):
    """This class represents a color, that is paired with its threshold.

    :var color_code (str): The hexadecimal color code of the color.
    :var threshold (float): The threshold value for the color.
    """

    color_code: str
    threshold: Threshold
