"""Scenario expansion for stochastic solar radiation and wind power inputs."""

from __future__ import annotations

from dataclasses import dataclass

from .config import ScenarioParams


@dataclass(frozen=True)
class ScenarioData:
    scenarios: tuple[tuple[float, float], ...]
    probabilities: tuple[float, ...]

    @property
    def count(self) -> int:
        return len(self.probabilities)


def create_scenarios(params: ScenarioParams) -> ScenarioData:
    scenarios: list[tuple[float, float]] = []
    probabilities: list[float] = []

    for rad_index, radiation in enumerate(params.radiation):
        for wind_index, wind_power in enumerate(params.wind_power):
            scenarios.append((radiation, wind_power))
            probabilities.append(
                params.radiation_probability[rad_index]
                * params.wind_probability[wind_index]
            )

    return ScenarioData(tuple(scenarios), tuple(probabilities))
