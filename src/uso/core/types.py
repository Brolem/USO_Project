"""Shared data containers passed across the package."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import gurobipy as gp

from .config import ModelConfig


@dataclass(frozen=True)
class ScenarioData:
    scenarios: tuple[tuple[float, float], ...]
    probabilities: tuple[float, ...]

    @property
    def count(self) -> int:
        return len(self.probabilities)


@dataclass
class ModelArtifacts:
    model: gp.Model
    config: ModelConfig
    scenarios: ScenarioData
    variables: dict[str, Any]
    expressions: dict[str, Any]
