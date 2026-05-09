"""Shared result containers for built and solved models."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import gurobipy as gp

from .config import ModelConfig
from .scenarios import ScenarioData


@dataclass
class ModelArtifacts:
    model: gp.Model
    config: ModelConfig
    scenarios: ScenarioData
    variables: dict[str, Any]
    expressions: dict[str, Any]
