import math
from html import escape
from typing import Any

from nicegui import ui

from src.viewmodels.results.metric_series import MetricSeries, ModelStatistics


class MetricChart:
    """A line chart showing the progress of one metric, with the best model highlighted."""

    _LINE_COLOR = "#000000"
    _BEST_COLOR = "#7ec8f5"
    _GRID_LEFT = 70

    def __init__(self, series: MetricSeries):
        self._series = series

    def render(self):
        with ui.card().classes("settings-card flex-1").style("min-width: 20rem"):
            ui.label(self._series.title).classes("text-l")
            ui.echart(self._options()).classes("w-full h-64")

    def _options(self) -> dict:
        y_min, y_max = self._axis_range()
        return {
            "animation": False,
            "grid": {"left": self._GRID_LEFT, "right": 20, "top": 25, "bottom": 35},
            "tooltip": {"trigger": "item", "confine": True},
            "xAxis": {"type": "category", "data": [model.name for model in self._series.models]},
            "yAxis": {
                "type": "value",
                "min": y_min,
                "max": y_max,
                # The range ends would crowd the regular labels.
                "axisLabel": {"showMinLabel": False, "showMaxLabel": False},
            },
            "series": [
                {
                    "type": "line",
                    "symbol": "circle",
                    "symbolSize": 10,
                    "connectNulls": True,
                    "lineStyle": {"color": self._LINE_COLOR, "width": 2},
                    "itemStyle": {"color": self._LINE_COLOR},
                    "data": self._points(),
                    "markLine": self._best_line(),
                }
            ],
        }

    def _points(self) -> list[dict[str, Any]]:
        best = self._series.best_index
        points: list[dict[str, Any]] = []
        for index, (model, value) in enumerate(zip(self._series.models, self._series.values)):
            point: dict[str, Any] = {"value": value, "tooltip": {"formatter": self._info_box(model)}}
            if index == best:
                point["symbolSize"] = 16
                point["itemStyle"] = {"color": self._BEST_COLOR, "borderColor": self._LINE_COLOR, "borderWidth": 1}
            points.append(point)
        return points

    def _best_line(self) -> dict:
        """A dotted line from the y-axis to the best point, labelled with its value."""
        best = self._series.best_index
        if best is None:
            return {"data": []}
        value = self._series.values[best]
        return {
            "silent": True,
            "symbol": "none",
            "lineStyle": {"type": "dotted", "color": self._BEST_COLOR, "width": 2},
            "label": {"position": "insideStartTop", "formatter": f"Best: {value:.2f}"},
            "data": [[{"x": self._GRID_LEFT, "yAxis": value}, {"coord": [best, value]}]],
        }

    def _axis_range(self) -> tuple[float, float]:
        """A rounded range around the values, so that differences between models stay visible."""
        values = [value for value in self._series.values if value is not None]
        if not values:
            return 0, 1
        low, high = min(values), max(values)
        span = (high - low) or abs(high) * 0.01 or 1
        step = 10 ** math.floor(math.log10(span / 2))
        return (
            round(math.floor((low - 0.15 * span) / step) * step, 10),
            round(math.ceil((high + 0.15 * span) / step) * step, 10),
        )

    @staticmethod
    def _info_box(model: ModelStatistics) -> str:
        """The hover text. It is the same in every chart."""

        def text(value: float | None) -> str:
            return "-" if value is None else f"{value:.2f}"

        return (
            f"<b>{escape(model.name)}</b><br>"
            f"AIC: {text(model.aic)}<br>"
            f"BIC: {text(model.bic)}<br>"
            f"LL: {text(model.ll)}"
        )
