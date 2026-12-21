from src.models.data.alias import Alias


def test_save_name():
    alias1 = Alias(name="Alias")
    alias2 = Alias(name="Alias 2 with spaces")
    alias3 = Alias(name="3")

    assert alias1.save_name == "Alias"
    assert alias2.save_name == "Alias_2_with_spaces"
    assert alias3.save_name == "alt_3"
