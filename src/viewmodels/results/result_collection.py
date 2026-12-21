from collections.abc import Iterable

from src.models.project.choice_model import ChoiceModel
from src.viewmodels.results.categories import LIKELIHOOD_RATIO, RESULT_CATEGORIES
from src.viewmodels.results.model_comparison import ModelComparison


class ResultCollection:
    """
    A read-only snapshot of the results of all choice models.

    Public Attributes:
        model_names (list[str]): The internal names of all models.
        data (dict): {model_name: {category: {result_title: {param_name: value}}}}
        comparisons (list[ModelComparison]): One entry per model.
        categories (list[str]): The categories for which at least one model has results.
    """

    def __init__(self, choice_models: Iterable[ChoiceModel]):
        self.model_names: list[str] = [model.name for model in choice_models]
        self.data: dict[str, dict[str, dict[str, dict[str, float]]]] = {}
        self.comparisons: list[ModelComparison] = []
        available: set[str] = set()

        for model in choice_models:
            name = model.name
            model_data: dict[str, dict[str, dict[str, float]]] = {category: {} for category in RESULT_CATEGORIES}
            result = model.model_result

            if result:
                name = result.meta_data.get("Model name", model.name)
                for category, attribute in RESULT_CATEGORIES.items():
                    entries = getattr(result, attribute)
                    if entries:
                        model_data[category] = {entry.title: entry.values for entry in entries}
                        available.add(category)
                comparison = ModelComparison.from_result(name, result, model_data[LIKELIHOOD_RATIO])
            else:
                comparison = ModelComparison(name=name)

            self.data[name] = model_data
            self.comparisons.append(comparison)

        self.categories: list[str] = [c for c in RESULT_CATEGORIES if c in available]

    def parameter_types(self, category: str) -> list[str]:
        """Returns the sorted result titles of a category across all models."""
        types: set[str] = set()
        for model_data in self.data.values():
            types.update(model_data.get(category, {}))
        return sorted(types)

    def parameter_names(self, category: str) -> list[str]:
        """Returns the sorted parameter names of a category across all models."""
        names: set[str] = set()
        for model_data in self.data.values():
            for values in model_data.get(category, {}).values():
                names.update(values)
        return sorted(names)
