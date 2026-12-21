from pydantic import BaseModel

from src.models.data.result.result import Result


class ModelResult(BaseModel):
    """This class represents the result of the model estimation results.

    :var estimates: The list of the estimation results.
    :var overview: The list of the overview results.
    :var likelihood_ratio: The list of the likelihood ratio results. This can be None
    :var meta_data: The metadata of the model estimation results.

    """

    estimates: list[Result]
    overview: list[Result]
    likelihood_ratio: list[Result] | None
    meta_data: dict[str, str]
