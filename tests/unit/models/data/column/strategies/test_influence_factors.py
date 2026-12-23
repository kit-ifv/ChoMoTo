from typing import Any

from src.models.data.betaparameters.single_beta_parameter import SingleBetaParameter
from src.models.data.betaparameters.characteristic import Characteristic
from src.models.data.column.column_type import ColumnType
from src.models.data.column.strategies.column_strategy import ColumnStrategy
from src.models.data.column.strategies.influence_factors import (
    BinaryInfluenceFactor,
    CategoricalInfluenceFactor,
    InfluenceFactor,
    NumericInfluenceFactor,
)
from src.models.data.range import Range


class TestInfluenceFactor:
    """Test the abstract base class InfluenceFactor."""

    class ConcreteInfluenceFactor(InfluenceFactor):
        def get_state(self) -> dict[str, Any]:
            pass

        @classmethod
        def from_state(cls, name: str, state: dict[str, Any]) -> ColumnStrategy:
            pass

        @property
        def type(self) -> ColumnType:
            return ColumnType.NUMERIC

        @property
        def related_beta_parameter(self) -> set:
            # Calling super().related_beta_parameter to cover the 'pass' in the base class
            super().related_beta_parameter
            return set()

    def test_influence_factor_base(self):
        col = self.ConcreteInfluenceFactor(name="Base")
        assert col.name == "Base"
        assert col.type == ColumnType.NUMERIC
        assert col.related_beta_parameter == set()


class TestBinaryInfluenceFactor:
    def test_initialization(self):
        col = BinaryInfluenceFactor(name="Binary")
        assert col.name == "Binary"
        assert col.type == ColumnType.BINARY
        assert col.specific_alternative is None
        assert col.label is None

    def test_as_binary(self):
        col = BinaryInfluenceFactor(name="Binary")
        assert col.as_binary() is col
        assert col.as_influence_factor() is col
        assert col.as_numeric() is None

    def test_related_beta_parameter(self):
        col = BinaryInfluenceFactor(name="Binary")
        params = col.related_beta_parameter
        assert len(params) == 1
        param = list(params)[0]
        assert isinstance(param, SingleBetaParameter)
        assert param.column_name == "Binary"


class TestNumericInfluenceFactor:
    def test_initialization(self):
        r = Range(min=0, max=10)
        col = NumericInfluenceFactor(name="Numeric", value_range=r)

        assert col.name == "Numeric"
        assert col.type == ColumnType.NUMERIC
        assert col.min_value == 0
        assert col.max_value == 10

    def test_as_numeric(self):
        r = Range(min=0, max=10)
        col = NumericInfluenceFactor(name="Numeric", value_range=r)
        assert col.as_numeric() is col
        assert col.as_influence_factor() is col
        assert col.as_binary() is None

    def test_related_beta_parameter(self):
        r = Range(min=0, max=10)
        col = NumericInfluenceFactor(name="Numeric", value_range=r)
        params = col.related_beta_parameter
        assert len(params) == 1
        param = list(params)[0]
        assert isinstance(param, SingleBetaParameter)
        assert param.column_name == "Numeric"


class TestCategoricalInfluenceFactor:
    def test_initialization(self):
        values = {"Cat1", "Cat2"}
        col = CategoricalInfluenceFactor.create(name="Categorical", unique_values=values)

        assert col.name == "Categorical"
        assert col.type == ColumnType.CATEGORICAL
        assert col.reference is None

        # Check characteristics
        char_names = {char.name for char in col._characteristics}
        assert char_names == {"Cat1", "Cat2"}

        assert len(col._characteristics) == 2

    def test_as_categorical(self):
        col = CategoricalInfluenceFactor.create(name="Categorical", unique_values={"A"})
        assert col.as_categorical() is col
        assert col.as_influence_factor() is col

    def test_reference_setter(self):
        col = CategoricalInfluenceFactor.create(name="Categorical", unique_values={"A", "B"})

        # Find characteristics objects
        char_a = next(c for c in col._characteristics if c.name == "A")
        char_b = next(c for c in col._characteristics if c.name == "B")

        # Set valid reference
        col.reference = char_a
        assert col.reference == char_a
        assert char_a.is_reference is True
        assert char_b.is_reference is False

        # Change reference
        col.reference = char_b
        assert col.reference == char_b
        assert char_b.is_reference is True
        assert char_a.is_reference is False

        # Invalid reference
        fake_char = Characteristic(column_name="Cat", name="C")
        col.reference = fake_char
        # Should remain B
        assert col.reference == char_b
        assert fake_char.is_reference is False
        assert char_b.is_reference is True

    def test_related_beta_parameter(self):
        col = CategoricalInfluenceFactor.create(name="Categorical", unique_values={"A", "B"})
        params = col.related_beta_parameter
        assert params == col._characteristics
        assert len(params) == 2
        for p in params:
            assert isinstance(p, Characteristic)
