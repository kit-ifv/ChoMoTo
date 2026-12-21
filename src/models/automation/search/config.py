"""Settings of one automatic search, read once per run instead of reaching into the Settings singleton."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class SearchConfig:
    used_cores: int
    correlation_threshold: float
    project_path: Path

    @classmethod
    def from_settings(cls, settings: Any) -> "SearchConfig":
        return cls(
            used_cores=settings.used_cores,
            correlation_threshold=settings.correlation_threshold,
            project_path=Path(settings.project_path),
        )
