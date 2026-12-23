import pytest

from src.models.data.betaparameters.single_beta_parameter import SingleBetaParameter
from src.models.data.betaparameters.beta_parameter_type import BetaParameterType
from src.models.data.betaparameters.characteristic import Characteristic
from src.models.data.label import Label


class DummyAlias:
    def __init__(self, name: str):
        self.name = name

    @property
    def save_name(self):
        return self.name


class DummyAlternative:
    def __init__(self, name: str, is_reference: bool = False):
        self._name = name
        self.is_reference = is_reference
        self.alias = DummyAlias(name)

    @property
    def name(self) -> str:
        return self._name

    def __eq__(self, other):
        return isinstance(other, DummyAlternative) and self._name == other._name


@pytest.fixture
def alternative() -> DummyAlternative:
    return DummyAlternative(name="car", is_reference=False)


@pytest.fixture
def single_beta(alternative) -> SingleBetaParameter:
    return SingleBetaParameter(
        column_name="influence",
        is_shared=False,
        specific_alternative=alternative.name,
        label=Label(name="test", regex="tst"),
    )


# ===============functionality ===============
def test_generate_name_shared_beta(alternative):
    beta = SingleBetaParameter(
        column_name="influence", is_shared=True, specific_alternative=None, label=Label(name="test", regex="tst")
    )
    result = beta.generate_name(alternative)
    assert result == "b_influence"


def test_generate_name_not_shared_beta(single_beta, alternative):
    result = single_beta.generate_name(alternative)
    assert result == "b_influence_car"


def test_get_type_single(single_beta):
    assert single_beta.get_type() == BetaParameterType.SINGLE


def test_reference_alternative_is_not_allowed():
    alt = DummyAlternative("ref", is_reference=True)
    beta = Characteristic(
        name="test",
        column_name="influence",
        is_shared=True,
        specific_alternative=None,
        label=Label(name="test", regex="tst"),
        is_reference=True,
    )
    assert beta.is_allowed_alternative(alt) is False


def test_shared_beta_allows_any_non_reference():
    alt1 = DummyAlternative("car")
    alt2 = DummyAlternative("bus")
    beta = SingleBetaParameter(
        column_name="influence",
        is_shared=True,
        specific_alternative=None,
        label=Label(name="test", regex="tst"),
    )
    assert beta.is_allowed_alternative(alt1) is True
    assert beta.is_allowed_alternative(alt2) is True
