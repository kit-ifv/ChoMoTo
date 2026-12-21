"""
Structural edits on a ChoiceModel (removing estimates and their orphaned transformations).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.models.data.alternative import Alternative
    from src.models.project.choice_model import ChoiceModel


@dataclass(frozen=True)
class RemovalResult:
    changed: bool
    # transformation entries (e.g. ln_x_plus1, boxcox lambda) that became orphaned and were dropped
    dropped_transformations: tuple[str, ...] = field(default_factory=tuple)


def _alternatives(model: "ChoiceModel") -> list["Alternative"]:
    return list(model.column_data.get_choice_column().alternatives)


def _alias_of(alt: "Alternative") -> str:
    return alt.alias.save_name if alt.alias else alt.name


class ModelEditor:

    @staticmethod
    def columns_of_estimate(model: "ChoiceModel", estimate_name: str) -> set[str]:
        """
        Column names of the beta parameter or the two crossed columns of the interaction effect that the
        estimate name belongs to (exact match on the generated name, no substring matching).
        """
        columns: set[str] = set()
        for alt in _alternatives(model):
            for parameter in alt.beta_parameters:
                try:
                    if parameter.generate_name(alt) == estimate_name:
                        columns.add(parameter.column_name)
                except Exception:
                    continue
            for effect in alt.interaction_effects:
                try:
                    if effect.generate_name(alt) == estimate_name:
                        columns.update((effect.parameter1.column_name, effect.parameter2.column_name))
                except Exception:
                    continue
        return columns

    @staticmethod
    def remove_estimate(model: "ChoiceModel", estimate_name: str) -> bool:
        """
        Removes the parameter or interaction effect that an estimate name belongs to.

        Single beta parameters are removed via the beta parameter proxy, interaction effects (which live in
        ``alt.interaction_effects``, NOT in ``alt.beta_parameters``) via ``alt.remove_interaction_effect``.
        An estimate is alternative-specific if its name ends with the alias of an alternative; then it is only
        removed from that alternative, otherwise from all alternatives.

        :return: True if the model actually changed.
        """
        alternatives = _alternatives(model)
        specific = [alt for alt in alternatives if estimate_name.endswith("_" + str(_alias_of(alt)))]
        targets = specific if specific else alternatives

        bp_manager = model.column_services.beta_parameter_proxy
        changed = False
        for alt in targets:
            for parameter in list(alt.beta_parameters):
                try:
                    matches = parameter.generate_name(alt) == estimate_name
                except Exception:
                    matches = False
                if matches and bp_manager.update_parameter(parameter=parameter, alternative=alt, activated=True):
                    changed = True
            for effect in list(alt.interaction_effects):
                if effect.generate_name(alt) == estimate_name and alt.remove_interaction_effect(effect):
                    changed = True
        return changed

    @staticmethod
    def drop_orphaned_transformation(model: "ChoiceModel", column_name: str) -> bool:
        """
        Removes the transformation entry (formula + extra params such as the boxcox lambda) of a column once no
        alternative uses the column anymore. Interaction effects count as users of the column: their formula
        references it via ``parameter1``/``parameter2``, otherwise the R script would fail with an undefined object.

        :return: True if a transformation entry was removed.
        """
        alternatives = _alternatives(model)
        still_used = any(p.column_name == column_name for alt in alternatives for p in alt.beta_parameters) or any(
            column_name in (effect.parameter1.column_name, effect.parameter2.column_name)
            for alt in alternatives
            for effect in alt.interaction_effects
        )
        if still_used:
            return False
        transformations = model.interaction_transformations or []
        kept = [t for t in transformations if t.get("column_name") != column_name]
        if len(kept) == len(transformations):
            return False
        # assign a NEW list: build_choice_model hands the list of the previous model on without copying it
        model.interaction_transformations = kept
        return True

    def remove_estimate_and_cleanup(self, model: "ChoiceModel", estimate_name: str) -> RemovalResult:
        """Removes the estimate and afterward every transformation that no longer has a user."""
        # columns are collected BEFORE the removal, afterward the generated names no longer match
        columns = self.columns_of_estimate(model, estimate_name)
        if not columns or not self.remove_estimate(model, estimate_name):
            return RemovalResult(changed=False)
        dropped = tuple(c for c in sorted(columns) if self.drop_orphaned_transformation(model, c))
        return RemovalResult(changed=True, dropped_transformations=dropped)
