from pathlib import Path

import pytest

# Todo test remove/ update with not existing objects
from src.models.configuration.settings import Settings
from src.models.data.alias import Alias
from src.models.data.label import Label


@pytest.fixture
def settings():
    json_path = Path("src/models/configuration/default_settings.json")
    return Settings.load(json_path)


@pytest.fixture
def label():
    return Label(name="label", regex="lbl")


@pytest.fixture
def alias():
    return Alias(name="alias")


def test__init__(settings):
    assert settings.aliases == [Alias(name="ped"), Alias(name="bike"), Alias(name="car"), Alias(name="put")]
    assert settings.basic_separator == ";"
    assert settings.availability_regex == "^rgx$"
    assert len(settings.labels) == 1


def test_add_label(settings, label):
    label2 = Label(name="test2", regex="tst2")
    settings.add_label(name=label.name, regex=label.regex)
    assert len(settings.labels) == 2
    settings.add_label(name=label2.name, regex=label2.regex)
    assert len(settings.labels) == 3
    assert label in settings.labels
    assert label2 in settings.labels


def test_remove_label(settings, label):
    assert len(settings.labels) == 1
    settings.add_label(name=label.name, regex=label.regex)
    assert len(settings.labels) == 2
    settings.remove_label(label.name)
    assert len(settings.labels) == 1
    assert label not in settings.labels


def test_get_label_regex(settings, label):
    settings.add_label(name=label.name, regex=label.regex)
    assert settings.get_label_regex(label.name) == "lbl"


def test_update_label_name(settings, label):
    settings.labels = [label]
    settings.update_label_name(old_name=label.name, new_name="new_name")
    lab = settings.labels[0]
    assert lab.name == "new_name"
    assert lab.regex == label.regex


def test_add_alias(settings, alias):
    settings.aliases = []
    settings.add_alias(alias)
    assert alias in settings.aliases
    settings.add_alias(Alias(name="alias2"))
    assert len(settings.aliases) == 2


def test_remove_alias(settings, alias):
    settings.aliases = [alias, Alias(name="alias2")]
    settings.remove_alias(alias)
    assert len(settings.aliases) == 1
    assert alias not in settings.aliases


def test_update_alias(settings, alias):
    settings.aliases = [alias]
    settings.update_alias(old_alias=alias, new_alias="alias3")
    for ali in settings.aliases:
        assert ali.name == "alias3"


def test_add_color_of_result(settings):
    settings.add_color_of_result("Std.err.", threshold=-15, color_code="#303030")
    settings.add_color_of_result("Rob.t-ratio(0)", 1, "#030303")
    color_scale_standard_error = settings.get_color_of_result("Std.err.")
    assert color_scale_standard_error.threshold_color_scale[1].color_code == "#303030"
    color_scale_robust_standard_error = settings.get_color_of_result("Rob.t-ratio(0)")
    assert color_scale_robust_standard_error.threshold_color_scale[1].color_code == "#030303"


def test_get_color_of_result(settings):
    settings.add_color_of_result("Estimate", 2, "#000000")
    settings.add_color_of_result("Estimate", 3, "#FFFFFF")
    color_scale = settings.get_color_of_result("Estimate")
    assert color_scale.threshold_color_scale[1].color_code == "#000000"
    assert color_scale.threshold_color_scale[2].color_code == "#FFFFFF"


# Note, that this last test will reset the settings to
# the default settings, so no changes will be seen in the files.
def test_save_and_load(settings):
    path1 = Path("src/models/configuration/default_settings.json")
    path2 = Path("src/models/configuration/settings.json")
    settings.save()
    text1 = path1.read_text(encoding="utf-8")
    text2 = path2.read_text(encoding="utf-8")
    assert text1 != text2  # There were changes in the previous tests
    Settings.reset_settings()
    Settings._instance = None
    s1 = Settings.load(path1)
    Settings._instance = None
    s2 = Settings.load(path2)
    assert s1.model_dump() == s2.model_dump()
