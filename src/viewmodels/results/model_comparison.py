from dataclasses import dataclass
from typing import Any

NO_VALUE = "-"


@dataclass(eq=False)
class ModelComparison:
    """The key figures of one model, used to compare models with each other."""

    name: str
    parameters: Any = NO_VALUE
    ll: Any = NO_VALUE
    r2: Any = NO_VALUE
    adj_r2: Any = NO_VALUE
    aic: Any = NO_VALUE
    bic: Any = NO_VALUE
    lr_test: Any = NO_VALUE
    lr_p_value: Any = NO_VALUE
    value_of_time: Any = NO_VALUE

    @classmethod
    def from_result(cls, name: str, result, likelihood_ratio: dict) -> "ModelComparison":
        """
        Creates the comparison entry of an estimated model.

        :param name: The displayed name of the model.
        :param result: The result of the model.
        :param likelihood_ratio: The likelihood ratio values as {title: {parameter: value}}.
        """
        meta = result.meta_data
        return cls(
            name=name,
            parameters=meta.get("Estimated parameters", NO_VALUE),
            ll=meta.get("LL(final)", NO_VALUE),
            r2=meta.get("Rho-squared vs equal shares", NO_VALUE),
            adj_r2=meta.get("Adj.Rho-squared vs equal shares", NO_VALUE),
            aic=meta.get("AIC", NO_VALUE),
            bic=meta.get("BIC", NO_VALUE),
            lr_test=likelihood_ratio.get("Likelihood ratio test-value", {}).get("value", NO_VALUE),
            lr_p_value=likelihood_ratio.get("Likelihood ratio test p-value", {}).get("value", NO_VALUE),
        )
