import logging
from types import SimpleNamespace

from src.models.automation.analysis import ModelHealthChecker, OptimizationMetric
from src.models.automation.automatic_estimator import SimpleEstimator
from src.models.automation.estimator_utilities import get_model_metric
from src.models.data.result.model_result import ModelResult
from src.models.data.result.result import Result

FAVORABLE_META = {
    "Estimation diagnosis": "Relative function convergence (favorable)",
    "Optimisation diagnosis": "Unknown (no Hessian calculated)",
}


def build_estimator() -> SimpleEstimator:
    """Builds a SimpleEstimator without its heavy dependencies (calculator, project, settings)."""
    estimator = SimpleEstimator.__new__(SimpleEstimator)
    estimator.logger = logging.getLogger("SimpleEstimatorTest")
    estimator._health = ModelHealthChecker(logger=estimator.logger)
    estimator._metric = OptimizationMetric(reader=get_model_metric, name="BIC")
    return estimator


def build_model(meta_data: dict[str, str], tables: list[Result], name: str = "TST_V1_I1_M1"):
    """
    Builds a lightweight model stub. The health gate (``_assess_model``) and the covariance check only
    access ``model_result``, so a full ChoiceModel is not needed here.
    """
    return SimpleNamespace(
        name=name,
        description="b_X",
        model_result=ModelResult(estimates=tables, overview=[], likelihood_ratio=None, meta_data=meta_data),
    )


def test_singular_covariance_detected_when_all_se_and_t_ratios_are_na():
    # Apollo reports a singular BHHH matrix with favorable convergence and valid estimates,
    # but every s.e./t-ratio is NA. The OutputReader drops the NaNs, so the tables arrive empty.
    estimator = build_estimator()
    model = build_model(
        meta_data=dict(FAVORABLE_META),
        tables=[Result(title="Estimate", values={"b_X": 4.41, "asc_1": 1.0})],
    )
    assert ModelHealthChecker.is_singular_covariance(model.model_result) is True
    # the general health gate does NOT reject it: sweep candidates are estimated without any
    # covariance, so missing s.e./t-ratios may not disqualify a model there. The singularity check
    # is applied separately, only to Hessian runs (winner refinement, final pruning).
    healthy, _ = estimator._assess_model(model, baseline=None)
    assert healthy is True


def test_singular_covariance_detected_when_se_table_only_contains_na():
    model = build_model(
        meta_data=dict(FAVORABLE_META),
        tables=[
            Result(title="Estimate", values={"b_X": 4.41}),
            Result(title="s.e.", values={}),  # all NA -> dropped by the OutputReader
        ],
    )
    assert ModelHealthChecker.is_singular_covariance(model.model_result) is True


def test_sweep_run_without_hessian_but_with_bhhh_se_is_accepted():
    # a regular sweep run does not compute a Hessian ("no Hessian calculated" in the metadata)
    # but still has BHHH-based standard errors: it must NOT be flagged as singular
    estimator = build_estimator()
    model = build_model(
        meta_data=dict(FAVORABLE_META),
        tables=[
            Result(title="Estimate", values={"b_X": 0.5}),
            Result(title="s.e.", values={"b_X": 0.1}),
        ],
    )
    assert ModelHealthChecker.is_singular_covariance(model.model_result) is False
    healthy, _ = estimator._assess_model(model, baseline=None)
    assert healthy is True


def test_hessian_run_with_finite_robust_t_ratios_is_accepted():
    estimator = build_estimator()
    model = build_model(
        meta_data={
            "Estimation diagnosis": "Relative function convergence",
            "Optimisation diagnosis": "Maximum found",
        },
        tables=[
            Result(title="Estimate", values={"b_X": 0.5}),
            Result(title="Rob.t-ratio(0)", values={"b_X": 5.0}),
        ],
    )
    assert ModelHealthChecker.is_singular_covariance(model.model_result) is False
    healthy, _ = estimator._assess_model(model, baseline=None)
    assert healthy is True


def test_model_without_estimates_table_is_not_reported_as_singular():
    # a missing Estimate table is not a covariance problem; the other health gate rules handle it
    model = build_model(meta_data=dict(FAVORABLE_META), tables=[])
    assert ModelHealthChecker.is_singular_covariance(model.model_result) is False


def test_find_best_model_accepts_sweep_candidate_without_se():
    # sweep runs do not compute a Hessian/covariance: a candidate without s.e./t-ratio tables
    # must still be able to win on its metric (singularity can only be judged on Hessian runs)
    estimator = build_estimator()
    healthy_model = build_model(
        meta_data={"BIC": "100.0"},
        tables=[
            Result(title="Estimate", values={"b_X": 0.5}),
            Result(title="s.e.", values={"b_X": 0.1}),
        ],
        name="TST_V1_I0_M0",
    )
    sweep_candidate = build_model(
        meta_data={"BIC": "90.0", "Optimisation diagnosis": "Unknown (no Hessian calculated)"},
        tables=[Result(title="Estimate", values={"b_X": 0.7})],
        name="TST_V1_I1_M1",
    )
    best_model = estimator._find_best_model(models=[sweep_candidate], previous_best_model=healthy_model)
    assert best_model is sweep_candidate


def test_usable_accepts_sweep_candidate_without_se():
    estimator = build_estimator()
    sweep_candidate = build_model(
        meta_data=dict(FAVORABLE_META),
        tables=[Result(title="Estimate", values={"b_X": 0.7})],
    )
    assert estimator._is_usable(model=sweep_candidate, baseline=None) is True
