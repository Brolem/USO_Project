"""场景生成层。

负责把太阳辐射场景和风电出力场景展开成联合场景集合。
"""

from __future__ import annotations

from ..core.types import ScenarioData
from ..data.parameters import ScenarioParams


def create_scenarios(params: ScenarioParams) -> ScenarioData:
    """根据边际离散场景生成联合场景。"""

    scenarios: list[tuple[float, float]] = []
    probabilities: list[float] = []

    # 原模型把太阳辐射和风电出力视为独立不确定量，
    # 因此联合场景概率等于两个边际概率的乘积。
    for rad_index, radiation in enumerate(params.radiation):
        for wind_index, wind_power in enumerate(params.wind_power):
            scenarios.append((radiation, wind_power))
            probabilities.append(
                params.radiation_probability[rad_index]
                * params.wind_probability[wind_index]
            )

    return ScenarioData(tuple(scenarios), tuple(probabilities))
