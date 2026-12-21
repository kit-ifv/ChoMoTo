from typing import Any

from src.viewmodels.results.categories import RESULT_CATEGORIES
from src.viewmodels.results.color_service import DEFAULT_COLOR, ResultColorService

ROUNDING_DECIMALS = 4


class ResultTableBuilder:
    """Turns result values into the table structures used by the view."""

    def __init__(self, color_service: ResultColorService):
        self._color_service = color_service

    def comparison_rows(
        self, data: dict, parameter_names: list[str], category: str, parameter_type: str
    ) -> list[dict[str, Any]]:
        """Builds one row per parameter with one cell per model."""
        columns = [model_data.get(category, {}).get(parameter_type, {}) for model_data in data.values()]
        return [
            {"name": name, "values": [self._cell(parameter_type, column.get(name)) for column in columns]}
            for name in parameter_names
        ]

    def single_model_tables(self, result) -> list[dict[str, Any]]:
        """Builds one table per category that has results."""
        tables = []
        for category, attribute in RESULT_CATEGORIES.items():
            entries = getattr(result, attribute)
            if entries:
                tables.append(self._table(category, entries))
        return tables

    def _table(self, title: str, entries: list) -> dict[str, Any]:
        # dict.fromkeys removes duplicates and keeps the order of first appearance.
        names = dict.fromkeys(name for entry in entries for name in entry.values)
        rows = [
            {"name": name, "values": [self._cell(entry.title, entry.values.get(name)) for entry in entries]}
            for name in names
        ]
        return {"title": title, "headers": ["Parameter"] + [entry.title for entry in entries], "rows": rows}

    def _cell(self, title: str, value: float | None) -> dict[str, str]:
        if value is None:
            return {"val": "-", "color": DEFAULT_COLOR}
        return {"val": f"{value:.{ROUNDING_DECIMALS}f}", "color": self._color_service.get_color(title, value)}
