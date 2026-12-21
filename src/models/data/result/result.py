from pydantic import BaseModel


class Result(BaseModel):
    """This class represents the result of the estimation results.

    :var title: The type of the result.
    :var values: The dictionary of the calculated values and their names.
    """

    title: str
    values: dict[str, float]
