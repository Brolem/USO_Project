"""Small helpers shared across model assembly and reporting."""

from __future__ import annotations

from typing import Any

import gurobipy as gp


def slice_sum(
    values: dict[tuple[int, int], Any],
    start: int,
    end: int,
    count: int,
) -> dict[int, Any]:
    return {
        scenario: gp.quicksum(values[index, scenario] for index in range(start, end))
        for scenario in range(count)
    }


def variable_sum(values: dict[int, gp.Var], start: int, end: int) -> Any:
    return gp.quicksum(values[index] for index in range(start, end))


def value(expression: Any) -> float:
    if hasattr(expression, "X"):
        return expression.X
    if hasattr(expression, "getValue"):
        return expression.getValue()
    return float(expression)
