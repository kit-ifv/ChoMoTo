import pytest

from src.models.configuration.color import Color
from src.models.configuration.color_scale import ColorScale


@pytest.fixture
def color_scale():
    colors = [Color(color_code="#331566", threshold=-0.15), Color(color_code="#FFFFFF", threshold=0.15)]
    return ColorScale(threshold_color_scale=colors)


def test_add_threshold(color_scale):
    color_scale.add_threshold(0.1, "#215003")
    color_scale.add_threshold(-15, "#111111")
    assert color_scale.threshold_color_scale[0].color_code == "#111111"
    assert color_scale.threshold_color_scale[1].color_code == "#331566"
    assert color_scale.threshold_color_scale[2].color_code == "#215003"
    assert color_scale.threshold_color_scale[3].color_code == "#FFFFFF"


def test_remove_threshold(color_scale):
    color_scale.remove_threshold(-0.15)
    assert color_scale.threshold_color_scale[0].color_code == "#FFFFFF"
    assert len(color_scale.threshold_color_scale) == 1
    color_scale.remove_threshold(0.15)
    assert len(color_scale.threshold_color_scale) == 0
