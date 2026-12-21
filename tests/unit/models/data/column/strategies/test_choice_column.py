from src.models.data.alternative import Alternative
from src.models.data.column.column_type import ColumnType
from src.models.data.column.strategies.choice_column import ChoiceColumn


class TestChoiceColumn:
    def test_initialization(self):
        values = {"Alt1", "Alt2"}
        col = ChoiceColumn.create(name="Choice", unique_values=values)

        assert col.name == "Choice"
        assert col.type == ColumnType.CHOICE

        # Check alternatives creation
        alt_names = {alt.name for alt in col.alternatives}
        assert alt_names == values
        assert len(col.alternatives) == 2

        assert col.reference is None

    def test_as_choice(self):
        col = ChoiceColumn.create(name="Choice", unique_values={"A"})
        assert col.as_choice() is col

    def test_reference_setter(self):
        col = ChoiceColumn.create(name="Choice", unique_values={"A", "B"})

        # Find alternatives objects
        alt_a = next(alt for alt in col.alternatives if alt.name == "A")
        alt_b = next(alt for alt in col.alternatives if alt.name == "B")

        # Alternatives default to is_reference=True in their constructor,
        # so we ensure they are False for the test.
        alt_a.is_reference = False
        alt_b.is_reference = False

        # Test setting valid reference
        col.reference = alt_a
        assert col.reference == alt_a
        assert alt_a.is_reference is True
        assert alt_b.is_reference is False

        # Test changing reference
        col.reference = alt_b
        assert col.reference == alt_b
        assert alt_b.is_reference is True
        assert alt_a.is_reference is False

        # Test setting invalid reference (not in alternatives)
        fake_alt = Alternative(name="C", is_reference=False)
        col.reference = fake_alt
        # Should stay as B
        assert col.reference == alt_b
        assert fake_alt.is_reference is False
        assert alt_b.is_reference is True
