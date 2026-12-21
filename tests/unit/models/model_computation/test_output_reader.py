from pathlib import Path

import pytest

from src.models.data.result.model_result import ModelResult
from src.models.data.result.result import Result
from src.models.model_computation.output_reader import ROutputReader


@pytest.fixture
def models_directory():
    return Path(__file__).parent / "simulation_directories/reader"


def test_read_result_1(models_directory):
    model_name = "MNL_KA_Uebung_V1"
    reader = ROutputReader(models_directory)
    result = reader.read_result(model_name)

    expected_estimates = [
        Result(
            title="Estimate",
            values={
                "asc_ped": -0.0446798069210075,
                "asc_bike": -0.303201019945712,
                "asc_car": 0.0,
                "asc_put": -1.14031108148182,
            },
        ),
        Result(
            title="Std.err.",
            values={"asc_ped": 0.0278432799016891, "asc_bike": 0.0287251502423947, "asc_put": 0.0354928927522763},
        ),
        Result(
            title="t-ratio(0)",
            values={"asc_ped": -1.60468906963425, "asc_bike": -10.5552457476176, "asc_put": -32.1278710484563},
        ),
        Result(title="p(1-sided)", values={"asc_ped": 0.0542811242932466, "asc_bike": 0.0, "asc_put": 0.0}),
        Result(
            title="Rob.std.err.",
            values={"asc_ped": 0.0416651057732157, "asc_bike": 0.0441575542009378, "asc_put": 0.0501839934856024},
        ),
        Result(
            title="Rob.t-ratio(0)",
            values={"asc_ped": -1.07235553808986, "asc_bike": -6.86634541772862, "asc_put": -22.7226054022379},
        ),
        Result(
            title="Rob.p-val(0)",
            values={"asc_ped": 0.283560370240108, "asc_bike": 6.5867311604961295e-12, "asc_put": 0.0},
        ),
    ]

    expected_overview = [
        Result(title="Times available", values={"ped": 10187.0, "bike": 10563.0, "car": 7197.0, "put": 10430.0}),
        Result(title="Times chosen", values={"ped": 3767.0, "bike": 3068.0, "car": 2459.0, "put": 1314.0}),
        Result(title="Percentage chosen overall", values={"ped": 35.51, "bike": 28.92, "car": 23.18, "put": 12.39}),
        Result(
            title="Percentage chosen when available", values={"ped": 36.98, "bike": 29.04, "car": 34.17, "put": 12.6}
        ),
    ]

    expected_metadata = {
        "Model name": "MNL_KA_Uebung_V1",
        "Model description": "Simple MNL model on mode choice RP data from Karlsruhe",
        "Model run at": "2026-02-12 11:38:59.873459",
        "Estimation method": "bgw",
        "Estimation diagnosis": "Relative function convergence",
        "Optimisation diagnosis": "Maximum found",
        "hessian properties": "Negative definite",
        "maximum eigenvalue": "-504.210528",
        "reciprocal of condition number": "0.150515",
        "Number of individuals": "3715",
        "Number of rows in database": "10608",
        "Number of modelled outcomes": "10608",
        "Number of cores used": "1",
        "LL(start)": "-13513.47",
        "LL at equal shares, LL(0)": "-13513.47",
        "LL at observed shares, LL(C)": "-12700.23",
        "LL(final)": "-12700.23",
        "Rho-squared vs equal shares": "0.0602",
        "Adj.Rho-squared vs equal shares": "0.06",
        "Rho-squared vs observed shares": "0",
        "Adj.Rho-squared vs observed shares": "0",
        "AIC": "25406.47",
        "BIC": "25428.28",
        "Estimated parameters": "3",
        "Time taken (hh:mm:ss)": "00:00:0.84",
        "pre-estimation": "00:00:0.36",
        "estimation": "00:00:0.14",
        "post-estimation": "00:00:0.34",
        "Iterations": "7",
    }

    expected_result = ModelResult(
        estimates=expected_estimates, overview=expected_overview, likelihood_ratio=None, meta_data=expected_metadata
    )

    assert result == expected_result


def test_read_result_2(models_directory):
    model_name = "MNL_RP_2"
    reader = ROutputReader(models_directory)
    result = reader.read_result(model_name)

    expected_estimates = [
        Result(
            title="Estimate",
            values={
                "asc_car": 0.0,
                "asc_bus": 0.364898113944652,
                "asc_air": 1.53032707933528,
                "asc_rail": 0.858948330641544,
                "b_tt_car": -0.0036864264780717,
                "b_tt_bus": -0.008813283980054,
                "b_tt_air": -0.020476235324565,
                "b_tt_rail": -0.0113349929760902,
                "b_access": -0.0114045709872321,
                "b_cost": -0.0338975196825335,
                "b_female_bus": 0.171968938860677,
                "b_female_air": 0.138629611729488,
                "b_female_rail": 0.172553430313655,
            },
        ),
        Result(
            title="Std.err.",
            values={
                "asc_bus": 1.02717295544294,
                "asc_air": 0.836605688015134,
                "asc_rail": 0.807756700906004,
                "b_tt_car": 0.0015556826208643,
                "b_tt_bus": 0.0026239059974971,
                "b_tt_air": 0.0066030012970467,
                "b_tt_rail": 0.0043899089375784,
                "b_access": 0.0064345970193835,
                "b_cost": 0.0032962386240114,
                "b_female_bus": 0.222211362465109,
                "b_female_air": 0.199531650225778,
                "b_female_rail": 0.173275482101631,
            },
        ),
        Result(
            title="t-ratio(0)",
            values={
                "asc_bus": 0.355245055870168,
                "asc_air": 1.82920950844359,
                "asc_rail": 1.06337506043357,
                "b_tt_car": -2.36965202839605,
                "b_tt_bus": -3.35884135653518,
                "b_tt_air": -3.1010497201815,
                "b_tt_rail": -2.58205651581071,
                "b_access": -1.77238309607846,
                "b_cost": -10.2836971315144,
                "b_female_bus": 0.773898044424617,
                "b_female_air": 0.694775047330201,
                "b_female_rail": 0.995832925817211,
            },
        ),
        Result(
            title="Rob.std.err.",
            values={
                "asc_bus": 1.01032516954754,
                "asc_air": 0.828601237901088,
                "asc_rail": 0.800931290528306,
                "b_tt_car": 0.0015691160546313,
                "b_tt_bus": 0.0026192841174339,
                "b_tt_air": 0.0064375243149458,
                "b_tt_rail": 0.0044710650021567,
                "b_access": 0.0062990539922201,
                "b_cost": 0.003178074860818,
                "b_female_bus": 0.21948713031007,
                "b_female_air": 0.201629932437872,
                "b_female_rail": 0.179140348653848,
            },
        ),
        Result(
            title="Rob.t-ratio(0)",
            values={
                "asc_bus": 0.361168982960274,
                "asc_air": 1.8468800302685,
                "asc_rail": 1.0724369753053,
                "b_tt_car": -2.34936508819151,
                "b_tt_bus": -3.36476822861364,
                "b_tt_air": -3.18076240535914,
                "b_tt_rail": -2.53518858943504,
                "b_access": -1.81052123085748,
                "b_cost": -10.6660545037658,
                "b_female_bus": 0.783503518487558,
                "b_female_air": 0.687544800781023,
                "b_female_rail": 0.963230403481459,
            },
        ),
    ]

    expected_overview = [
        Result(title="Times available", values={"car": 778.0, "bus": 902.0, "air": 752.0, "rail": 874.0}),
        Result(title="Times chosen", values={"car": 332.0, "bus": 126.0, "air": 215.0, "rail": 327.0}),
        Result(title="Percentage chosen overall", values={"car": 33.2, "bus": 12.6, "air": 21.5, "rail": 32.7}),
        Result(
            title="Percentage chosen when available", values={"car": 42.67, "bus": 13.97, "air": 28.59, "rail": 37.41}
        ),
    ]

    expected_metadata = {
        "Model name": "MNL_RP_2",
        "Model description": "Simple MNL model on mode choice RP data",
        "Model run at": "2026-02-04 09:43:26.301601",
        "Estimation method": "bgw",
        "Estimation diagnosis": "Relative function convergence",
        "Optimisation diagnosis": "Maximum found",
        "hessian properties": "Negative definite",
        "maximum eigenvalue": "-0.778255",
        "reciprocal of condition number": "3.85012e-08",
        "Number of individuals": "500",
        "Number of rows in database": "1000",
        "Number of modelled outcomes": "1000",
        "Number of cores used": "1",
        "LL(start)": "-1170.86",
        "LL at equal shares, LL(0)": "-1170.86",
        "LL at observed shares, LL(C)": "-1085.14",
        "LL(final)": "-1025.16",
        "Rho-squared vs equal shares": "0.1244",
        "Adj.Rho-squared vs equal shares": "0.1142",
        "Rho-squared vs observed shares": "0.0553",
        "Adj.Rho-squared vs observed shares": "0.047",
        "AIC": "2074.32",
        "BIC": "2133.21",
        "Estimated parameters": "12",
        "Time taken (hh:mm:ss)": "00:00:1.07",
        "pre-estimation": "00:00:0.26",
        "estimation": "00:00:0.07",
        "post-estimation": "00:00:0.74",
        "Iterations": "8",
    }

    expected_likelihood_ratio = [
        Result(title="MNL_RP", values={"LL": -1025.76, "par": 9.0}),
        Result(title="MNL_RP_2", values={"LL": -1025.16, "par": 12.0}),
        Result(title="Difference", values={"LL": 0.6, "par": 3.0}),
        Result(title="Likelihood ratio test-value", values={"value": 1.2}),
        Result(title="Degrees of freedom", values={"value": 3}),
        Result(title="Likelihood ratio test p-value", values={"value": 0.753}),
    ]

    expected_result = ModelResult(
        estimates=expected_estimates,
        overview=expected_overview,
        likelihood_ratio=expected_likelihood_ratio,
        meta_data=expected_metadata,
    )

    assert result == expected_result
