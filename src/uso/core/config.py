"""顶层运行配置。"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..data.parameters import (
    EmissionParams,
    PriceParams,
    RenewableParams,
    ScenarioParams,
    UtilitySystemParams,
)


@dataclass(frozen=True)
class ModelConfig:
    """把一次实验需要的顶层控制参数集中到一个对象里。"""

    name: str = "SUS-TS-SO"
    periods: tuple[str, str] = ("daytime", "nighttime")
    epsilon: float = 2758570.84210526
    big_m: float = 1_000_000
    price: PriceParams = field(default_factory=PriceParams)
    utility: UtilitySystemParams = field(default_factory=UtilitySystemParams)
    renewable: RenewableParams = field(default_factory=RenewableParams)
    emission: EmissionParams = field(default_factory=EmissionParams)
    scenario: ScenarioParams = field(default_factory=ScenarioParams)
