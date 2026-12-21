from pydantic import BaseModel


class Range(BaseModel):
    """Range represents the range of values of a numeric influence factor.

    :var min: The minimum value of the range.
    :var max: The maximum value of the range.
    """

    min: float
    max: float
