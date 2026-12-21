import pytest

from src.models.data.betaparameters.beta_parameter_manager import BetaParameterManager
from src.models.data.label import Label


class DummyAlternative:
    def __init__(self, name: str):
        self.name = name
        self.parameters: list[DummyBetaParameter] = list()

    def add_beta_parameter(self, param):
        if param not in self.parameters:
            self.parameters.append(param)
            return True
        return False

    def remove_beta_parameter(self, param):
        if param in self.parameters:
            self.parameters.remove(param)
            return True
        return False

    def __eq__(self, other):
        return isinstance(other, DummyAlternative) and self.name == other.name

    def __hash__(self):
        return hash(self.name)


class DummyBetaParameter:
    def __init__(self, allowed_alternatives, specific_alternative=None):
        self._allowed = allowed_alternatives
        self.specific_alternative = specific_alternative

    def is_allowed_alternative(self, alternative):
        return alternative in self._allowed

    def __hash__(self):
        return id(self)


@pytest.fixture
def alternative():
    return DummyAlternative("car")


@pytest.fixture
def label():
    return Label(name="test", regex="test")


@pytest.fixture
def manager(real_column_data):
    return BetaParameterManager(
        real_column_data,
    )


def test_update_parameter_allowed(manager):
    alternative = DummyAlternative("car")
    beta = DummyBetaParameter({alternative})
    result = manager.update_parameter(parameter=beta, alternative=alternative, activated=False)

    assert result is True
    assert beta in alternative.parameters


def test_update_active_parameter(manager, alternative):
    beta = DummyBetaParameter({alternative})
    alternative.add_beta_parameter(beta)
    result = manager.update_parameter(parameter=beta, alternative=alternative, activated=True)

    assert result is True
    assert beta not in alternative.parameters


def test_update_parameter_not_allowed(manager, alternative):
    beta = DummyBetaParameter(set())
    result = manager.update_parameter(parameter=beta, alternative=alternative, activated=False)

    assert result is False
    assert beta not in alternative.parameters


def test_update_parameter_by_label_adds(manager, label, alternative):
    beta = DummyBetaParameter({alternative}, specific_alternative=alternative)
    manager.single_beta_parameters.setdefault(label, set()).add(beta)
    result = manager.update_parameter_by_label(label=label, alternative=alternative, activated=False)

    assert result is True
    assert beta in alternative.parameters


def test_update_active_parameter_by_label(manager, label, alternative):
    beta = DummyBetaParameter({alternative}, specific_alternative=alternative)
    manager.single_beta_parameters.setdefault(label, set()).add(beta)
    alternative.add_beta_parameter(beta)
    result = manager.update_parameter_by_label(label, alternative, activated=True)

    assert result is True
    assert beta not in alternative.parameters


def test_update_parameter_by_label_not_found(manager, label, alternative):
    result = manager.update_parameter_by_label(label, alternative, activated=False)

    assert result is False


def test_update_parameter_by_label_not_allowed(manager, label, alternative):
    beta = DummyBetaParameter(set(), specific_alternative=alternative)
    manager.single_beta_parameters.setdefault(label, set()).add(beta)
    result = manager.update_parameter_by_label(label, alternative, activated=False)

    assert result is False


def test_add_parameter_success(manager, label):
    beta = DummyBetaParameter(set())

    result = manager.add_parameter(label, beta)

    assert result is True
    assert beta in manager.single_beta_parameters[label]


def test_add_parameter_duplicate(manager, label):
    beta = DummyBetaParameter(set())
    manager.single_beta_parameters.setdefault(label, set()).add(beta)
    result = manager.add_parameter(label, beta)

    assert result is False


def test_remove_parameter_success(manager, label):
    beta = DummyBetaParameter(set())
    manager.single_beta_parameters.setdefault(label, set()).add(beta)
    result = manager.remove_parameter(beta)

    assert result is True
    assert beta not in manager.single_beta_parameters[label]


def test_remove_parameter_not_found(manager):
    beta = DummyBetaParameter(set())
    result = manager.remove_parameter(beta)

    assert result is False
