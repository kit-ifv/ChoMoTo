"""Thin orchestration around the ModelCalculator parts (script_builder, script_runner, reader)."""

from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING, Optional, Sequence

if TYPE_CHECKING:
    from src.models.model_computation.model_calculator import ModelCalculator
    from src.models.project.choice_model import ChoiceModel


class ModelRunner:
    def __init__(self, calculator: "ModelCalculator", logger: Optional[logging.Logger] = None) -> None:
        self._calculator = calculator
        self._logger = logger or logging.getLogger(__name__)

    async def run_empty(self, model: "ChoiceModel", output_callback=None) -> "ChoiceModel":
        """Estimates the model as it is (cold start) via the calculator; used for the empty start model."""
        model.model_result = await self._calculator.execute(choice_model=model, output_callback=output_callback)
        return model

    async def run_batch(
        self,
        models: Sequence["ChoiceModel"],
        *,
        previous_model: "ChoiceModel",
        max_workers: int,
        calculate_hessian: bool = False,
    ) -> list["ChoiceModel"]:
        """
        Builds the warm-start scripts of all models (starting from the estimates of ``previous_model``), runs them
        with at most ``max_workers`` in parallel and reads the results into ``model.model_result``.

        A failed run or an unreadable result never raises: the model keeps ``model_result`` unchanged (None for
        fresh models) and the caller decides what that means (see ModelHealthChecker).
        """
        if not models:
            return []
        for model in models:
            self._calculator.script_builder.build_script_warm_start(
                choice_model=model, previous_model=previous_model, calculate_hessian=calculate_hessian
            )
        await self._run_scripts([m.name for m in models], max_workers=max_workers)
        self._read_results(models)
        return list(models)

    async def run_one(
        self, model: "ChoiceModel", *, previous_model: "ChoiceModel", calculate_hessian: bool = False
    ) -> "ChoiceModel":
        """Sequential single run, e.g. Hessian re-estimation of a winner or one pruning step."""
        await self.run_batch([model], previous_model=previous_model, max_workers=1, calculate_hessian=calculate_hessian)
        return model

    async def _run_scripts(self, model_names: list[str], *, max_workers: int) -> None:
        runner = self._calculator.script_runner
        semaphore = asyncio.Semaphore(max(1, max_workers))

        async def run(name: str) -> tuple[str, int]:
            async with semaphore:
                try:
                    # blocking script run on a worker thread so the UI loop keeps updating
                    return name, await asyncio.to_thread(runner.run_script, name, lambda _message: None)
                except Exception as e:
                    self._logger.error(f"[{name}] Runner threw an exception: {e}")
                    return name, -1

        self._logger.info(f"Kicking off {len(model_names)} models via ScriptRunner...")
        completed = await asyncio.gather(*(run(n) for n in model_names))

        self._logger.info("ITERATION RUN SUMMARY")
        for name, exit_code in completed:
            status = "SUCCESS" if exit_code == 0 else f"FAILED (Code {exit_code})"
            self._logger.info(f"Model '{name}': {status}")

    def _read_results(self, models: Sequence["ChoiceModel"]) -> None:
        for model in models:
            try:
                model.model_result = self._calculator.reader.read_result(model.name)
            except Exception as e:
                self._logger.error(f"Error reading results for {model.name}: {e}")
