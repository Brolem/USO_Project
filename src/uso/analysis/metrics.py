"""Metric extraction for cost and lifecycle-impact summaries."""

from __future__ import annotations

from typing import Any

from ..core.types import ModelArtifacts


def _value(expression: Any) -> float:
    if hasattr(expression, "X"):
        return expression.X
    if hasattr(expression, "getValue"):
        return expression.getValue()
    return float(expression)


def extract_summary_metrics(artifacts: ModelArtifacts) -> dict[str, float]:
    expressions = artifacts.expressions
    renewable = artifacts.config.renewable

    return {
        "objective": artifacts.model.objVal,
        "cost1": _value(expressions["cost1"]),
        "cost2": _value(expressions["cost2"]),
        "cost3": _value(expressions["cost3"]),
        "investment_factor": renewable.investment_factor(),
        "gwp_100": _value(expressions["gwp_100"]),
        "gwp_back": _value(expressions["gwp_back"]),
        "gwp_real": _value(expressions["gwp_real"]),
        "gwp_shc": _value(expressions["gwp_shc"]),
        "gwp_wt": _value(expressions["gwp_wt"]),
        "gwp_tsk": _value(expressions["gwp_tsk"]),
        "gwp_e": _value(expressions["gwp_e"]),
        "gwp_water": _value(expressions["gwp_water"]),
        "gwp_fuel": _value(expressions["gwp_fuel"]),
        "fuel_year": _value(expressions["fuel_year"]),
        "volume_tsk": _value(expressions["volume_tsk"]),
    }
