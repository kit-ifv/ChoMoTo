from enum import Enum


class ResultType(Enum):
    """Defines the types of results that can be obtained"""

    ESTIMATE = "estimate"
    STANDARD_ERROR = "standard_error"
    P_RATIO_AGAINST_ZERO = "p_ratio_against_zero"
    T_RATIO_AGAINST_ZERO = "t_ratio_against_zero"
    ROBUST_STANDARD_ERROR = "robust_standard_error"
    ROBUST_T_RATIO_AGAINST_ZERO = "robust_t_ratio_against_zero"
