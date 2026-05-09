"""Static configuration objects for the utility system model."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class PriceParams:
    fuel: float = 1600
    water: float = 15
    electricity: float = 3
    exchange_rate: float = 6.5
    carbon_tax_usd_per_ton: float = 10

    @property
    def carbon_tax(self) -> float:
        return self.carbon_tax_usd_per_ton * self.exchange_rate


@dataclass(frozen=True)
class UtilitySystemParams:
    c_lv: tuple[float, ...] = (1.075, 1.073, 1.057)
    a_st: tuple[float, ...] = (0.813, 0.801, 0.641, 0.782)
    b_st: tuple[float, ...] = (83.34, 80.17, 60.78, 56.13)
    h_fw: float = 924.2
    h_ss: float = 3390
    q_fuel: float = 13860
    a_boiler: tuple[float, ...] = (0.0851, 0.0851, 0.0913)
    b_boiler: tuple[float, ...] = (0.0079, 0.0079, 0.003)
    f_max_b: tuple[float, ...] = (220, 220, 200)
    f_min_b: tuple[float, ...] = (160, 160, 140)
    motor_power: tuple[float, ...] = (
        950,
        570,
        620,
        660,
        543,
        1815,
        38,
        61,
        62,
        370,
        154.4,
        180,
    )
    back_pressure_flow: tuple[float, ...] = (
        25.8,
        17.3,
        8,
        9.8,
        8.4,
        23.1,
        1.8,
        3.2,
        3.3,
        9,
        4.9,
        5.6,
    )
    demand_sh: tuple[float, ...] = (196.46, 134.99, 55.67)
    lv_max: tuple[float, ...] = (100, 30, 30)
    f_min_in: tuple[float, ...] = (220, 170, 70, 100)
    f_max_in: tuple[float, ...] = (250, 200, 100, 150)
    f_min_ext: tuple[float, ...] = (170, 110, 35, 50)
    f_max_ext: tuple[float, ...] = (200, 160, 70, 90)
    f_min_exh: tuple[float, ...] = (35, 35, 35, 30)
    f_max_exh: tuple[float, ...] = (55, 60, 70, 60)

    @property
    def boiler_count(self) -> int:
        return len(self.f_max_b)

    @property
    def extraction_turbine_count(self) -> int:
        return len(self.a_st)

    @property
    def back_pressure_turbine_count(self) -> int:
        return len(self.motor_power)

    @property
    def valve_count(self) -> int:
        return len(self.c_lv)


@dataclass(frozen=True)
class RenewableParams:
    wind_rated_power: float = 1500
    profit_rate: float = 0.0179
    equipment_life_years: int = 25
    wind_investment_per_kw_usd: float = 1600
    shc_investment_per_m2_usd: float = 78
    tsk_investment_per_m3_usd: float = 811.2
    tsk_volume_per_item: float = 0.6
    shc_area_per_tsk_item: float = 15
    maintenance_ratio: float = 0.02
    t_in: float = 90
    t_out: float = 60
    t_ambient: float = 20
    t_sat: float = 139
    t_ls: float = 146
    cp_w: float = 1.163
    cp_sat: float = 0.3746
    r_w: float = 597.72
    loss_tsk: float = 0.000833
    storage_time: float = 5
    tsk_surface_area: float = 88560
    time_day: float = 12
    time_night: float = 12
    days_per_year: int = 365

    def investment_factor(self) -> float:
        rate = self.profit_rate
        years = self.equipment_life_years
        return rate * (1 + rate) ** years / ((1 + rate) ** years - 1)

    @property
    def storage_temperature(self) -> float:
        return (self.t_in + self.t_out) / 2

    @property
    def ls_generation_heat(self) -> float:
        return (
            self.cp_w * (self.t_sat - self.t_in)
            + self.cp_sat * (self.t_ls - self.t_sat)
            + self.r_w
        )


@dataclass(frozen=True)
class EmissionParams:
    fuel_factor: float = 3.2233
    electricity_factor: float = 0.4019
    gwp_co2: float = 1
    gwp_co: float = 1.9
    gwp_ch4: float = 25
    gwp_n2o: float = 298
    shc: tuple[float, float, float, float] = (
        128.4309187,
        0.510009292,
        0.43040935,
        0.005325,
    )
    wind: tuple[float, float, float, float] = (
        0.028473831,
        0.000173521,
        9.06026e-05,
        9.35e-07,
    )
    tsk: tuple[float, float, float, float] = (
        721.1260283,
        6.020131533,
        2.1150384,
        0.02061,
    )
    electricity: tuple[float, float, float, float] = (
        0.930489399,
        0.00017446,
        0.002634332,
        1.41536e-05,
    )
    water: tuple[float, float, float, float] = (
        0.00619,
        0.00000285,
        0.0000103,
        0.0000002,
    )
    fuel: tuple[float, float, float, float] = (
        0.058,
        0.0000943,
        0.00534,
        0.00000134,
    )

    def weighted_gwp(self, values: tuple[float, float, float, float]) -> float:
        co2, co, ch4, n2o = values
        return (
            self.gwp_co2 * co2
            + self.gwp_co * co
            + self.gwp_ch4 * ch4
            + self.gwp_n2o * n2o
        )


@dataclass(frozen=True)
class ScenarioParams:
    radiation: tuple[float, ...] = (0.7244, 4.6207, 1.8826, 3.2090)
    radiation_probability: tuple[float, ...] = (0.1859, 0.2284, 0.3316, 0.2540)
    wind_power: tuple[float, ...] = (
        0,
        7.83,
        12.74,
        27.82,
        54.07,
        86.3,
        153.72,
        172.04,
        226.3,
        298.16,
        399.62,
        511.79,
        644.91,
        838.74,
        1021.18,
        1277.7,
        1500,
    )
    wind_probability: tuple[float, ...] = (
        0.1,
        0.05,
        0.05,
        0.05,
        0.05,
        0.05,
        0.05,
        0.05,
        0.05,
        0.05,
        0.05,
        0.05,
        0.05,
        0.05,
        0.05,
        0.05,
        0.15,
    )


@dataclass(frozen=True)
class ModelConfig:
    name: str = "SUS-TS-SO"
    periods: tuple[str, str] = ("daytime", "nighttime")
    epsilon: float = 2758570.84210526
    big_m: float = 1_000_000
    price: PriceParams = field(default_factory=PriceParams)
    utility: UtilitySystemParams = field(default_factory=UtilitySystemParams)
    renewable: RenewableParams = field(default_factory=RenewableParams)
    emission: EmissionParams = field(default_factory=EmissionParams)
    scenario: ScenarioParams = field(default_factory=ScenarioParams)
