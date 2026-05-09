"""High-level model assembly and optimization entry points."""

from __future__ import annotations

import gurobipy as gp
from gurobipy import GRB

from .artifacts import ModelArtifacts
from .config import ModelConfig
from .constraints import add_constraints
from .expressions import build_expressions
from .scenarios import create_scenarios
from .variables import add_variables


def build_model(config: ModelConfig | None = None) -> ModelArtifacts:
    resolved_config = config or ModelConfig()
    scenarios = create_scenarios(resolved_config.scenario)
    model = gp.Model(resolved_config.name)

    variables = add_variables(model, resolved_config, scenarios)
    expressions = build_expressions(resolved_config, scenarios, variables)
    model.setObjective(expressions["objective"], GRB.MINIMIZE)
    add_constraints(model, resolved_config, scenarios, variables, expressions)

    return ModelArtifacts(model, resolved_config, scenarios, variables, expressions)


def optimize_model(config: ModelConfig | None = None) -> ModelArtifacts:
    artifacts = build_model(config)
    artifacts.model.optimize()
    return artifacts
