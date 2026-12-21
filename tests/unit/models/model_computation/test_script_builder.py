from pathlib import Path
from unittest.mock import Mock

import pytest

from src.models.data.column.column import Column
from src.models.data.column.strategies.column_strategy import ColumnStrategy
from src.models.model_computation.script_builder import RScriptBuilder
from src.models.project.choice_model import ChoiceModel


class DummyBetaParameter:
    def __init__(self, name, formula):
        self.name = name
        self.formula = formula

    def generate_formula(self, alternative):
        return self.formula

    def generate_name(self, alternative):
        return self.name


class DummyAlias:
    def __init__(self, save_name):
        self.save_name = save_name


class DummyAlternative:
    def __init__(self, name, alias_name, available_col_name):
        self.name = name
        self.alias = DummyAlias(alias_name)
        self.available = Mock()
        self.available.column_strategy.name = available_col_name
        self.parameters = []

    @property
    def beta_parameters(self):
        return self.parameters

    def add_parameter(self, param):
        self.parameters.append(param)


class DummyColumnStrategy(ColumnStrategy):
    def __init__(self, name):
        self.name = name


class DummyColumn(Column):
    def __init__(self, name, type):
        self._column_strategy = DummyColumnStrategy(name)
        self._initial_column_type = type

    @property
    def column_strategy(self):
        return self._column_strategy


@pytest.fixture
def choice_model_ka_uebung():
    model = Mock(spec=ChoiceModel)
    model.name = "MNL_KA_Uebung_V1"
    model.description = "Simple MNL model on mode choice RP data from Karlsruhe"
    model.survey_data_path = Path("test_input_file.csv")
    model.previous_model_name = None
    model.separator = None

    # Mock ColumnData
    column_data = Mock()
    model.column_data = column_data

    # Person ID Column
    person_id_col = Mock()
    person_id_col.column_strategy.name = "PersID"
    column_data.get_person_id_column.return_value = person_id_col

    # Choice Column
    choice_col = Mock()
    choice_col.name = "mode_choice"
    column_data.get_choice_column.return_value = choice_col

    # Alternatives
    alt1 = DummyAlternative("1", "ped", "av_ped")
    alt2 = DummyAlternative("2", "bike", "av_bike")
    alt3 = DummyAlternative("3", "car", "av_car")
    alt4 = DummyAlternative("4", "put", "av_put")

    choice_col.alternatives = [alt1, alt2, alt3, alt4]
    choice_col.reference = alt3  # Reference is car

    # Categorical Columns
    column_data.get_columns_by_type.return_value = []

    return model


@pytest.fixture
def choice_model_rp_2():
    model = Mock(spec=ChoiceModel)
    model.name = "MNL_RP_2"
    model.description = "Simple MNL model on mode choice RP data"
    model.survey_data_path = Path("test_input_file.csv")
    model.previous_model_name = "MNL_RP"
    model.separator = None

    # Mock ColumnData
    column_data = Mock()
    model.column_data = column_data

    # Person ID Column
    person_id_col = Mock()
    person_id_col.column_strategy.name = "ID"
    column_data.get_person_id_column.return_value = person_id_col

    # Choice Column
    choice_col = Mock()
    choice_col.name = "choice"
    column_data.get_choice_column.return_value = choice_col

    # Alternatives
    alt_car = DummyAlternative("1", "car", "av_car")
    alt_bus = DummyAlternative("2", "bus", "av_bus")
    alt_air = DummyAlternative("3", "air", "av_air")
    alt_rail = DummyAlternative("4", "rail", "av_rail")

    # Parameters for car
    alt_car.add_parameter(DummyBetaParameter("b_tt_car", "b_tt_car * time_car"))
    alt_car.add_parameter(DummyBetaParameter("b_cost", "b_cost * cost_car"))

    # Parameters for bus
    alt_bus.add_parameter(DummyBetaParameter("b_tt_bus", "b_tt_bus * time_bus"))
    alt_bus.add_parameter(DummyBetaParameter("b_access", "b_access * access_bus"))
    alt_bus.add_parameter(DummyBetaParameter("b_cost", "b_cost * cost_bus"))
    alt_bus.add_parameter(DummyBetaParameter("b_female_bus", "b_female_bus * (female == 1)"))

    # Parameters for air
    alt_air.add_parameter(DummyBetaParameter("b_tt_air", "b_tt_air * time_air"))
    alt_air.add_parameter(DummyBetaParameter("b_access", "b_access * access_air"))
    alt_air.add_parameter(DummyBetaParameter("b_cost", "b_cost * cost_air"))
    alt_air.add_parameter(DummyBetaParameter("b_female_air", "b_female_air * (female == 1)"))

    # Parameters for rail
    alt_rail.add_parameter(DummyBetaParameter("b_tt_rail", "b_tt_rail * time_rail"))
    alt_rail.add_parameter(DummyBetaParameter("b_access", "b_access * access_rail"))
    alt_rail.add_parameter(DummyBetaParameter("b_cost", "b_cost * cost_rail"))
    alt_rail.add_parameter(DummyBetaParameter("b_female_rail", "b_female_rail * (female == 1)"))

    choice_col.alternatives = [alt_car, alt_bus, alt_air, alt_rail]
    choice_col.reference = alt_car

    # Categorical Columns
    column_data.get_columns_by_type.return_value = []

    return model


@pytest.fixture
def r_script_builder(tmp_path):
    # Path validation relative to project root
    # Assuming execution from project root or ensuring path resolving works
    project_root = Path(__file__).parents[4]  # Adjusts based on depth of this test file
    template_path = project_root / "src/models/model_computation/templates/template.R.j2"

    if not template_path.exists():
        pytest.fail(f"Template not found at {template_path}")

    models_dir = tmp_path / "builder"
    return RScriptBuilder(template_path, models_dir)


def test_generate_template_alternatives(choice_model_ka_uebung):
    alternatives = choice_model_ka_uebung.column_data.get_choice_column().alternatives
    template_alts = RScriptBuilder._generate_template_alternatives(alternatives)

    assert len(template_alts) == 4

    alt1_tmpl = next(a for a in template_alts if a.value == "1")
    assert alt1_tmpl.alias == "ped"
    assert alt1_tmpl.avail == "av_ped"
