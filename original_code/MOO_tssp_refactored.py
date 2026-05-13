"""Two-stage stochastic multi-objective utility system optimization.

The original script built and solved the whole model in global scope. This
version keeps the same mathematical model and default parameters, but organizes
the code into explicit configuration, scenario generation, model construction,
solving, and result reporting steps.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import gurobipy as gp
from gurobipy import GRB


@dataclass(frozen=True)
class PriceParams:
    """Economic parameters."""

    fuel: float = 1600
    water: float = 15
    electricity: float = 3
    exchange_rate: float = 6.5 # 美元汇率
    carbon_tax_usd_per_ton: float = 10 # 碳税 10$/t

    @property
    def carbon_tax(self) -> float:
        return self.carbon_tax_usd_per_ton * self.exchange_rate


@dataclass(frozen=True)
class UtilitySystemParams:
    """Steam, boiler, turbine, and valve parameters."""

    c_lv: tuple[float, ...] = (1.075, 1.073, 1.057) # 泄压阀系数
    
    # 抽汽凝汽式蒸汽轮机的参数（其实是不确定参数）
    a_st: tuple[float, ...] = (0.813, 0.801, 0.641, 0.782)
    b_st: tuple[float, ...] = (83.34, 80.17, 60.78, 56.13)
    
    h_fw: float = 924.2  # 锅炉给水的焓
    h_ss: float = 3390  # 超高压蒸汽的焓
    q_fuel: float = 13860  # 燃料的热值(KWH/ton)
    a_boiler: tuple[float, ...] = (0.0851, 0.0851, 0.0913)  # 锅炉系数a
    b_boiler: tuple[float, ...] = (0.0079, 0.0079, 0.003)  # 锅炉系数b
    f_max_b: tuple[float, ...] = (220, 220, 200)  # 锅炉生产蒸汽流量的上限
    f_min_b: tuple[float, ...] = (160, 160, 140)  # 锅炉生产蒸汽流量的下限
    motor_power: tuple[float, ...] = (  # 电机的功率kw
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
    back_pressure_flow: tuple[float, ...] = (  # 背压式蒸汽轮机的流量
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
    demand_sh: tuple[float, ...] = (196.46, 134.99, 55.67)  # 蒸汽需求HS,MS,LS
    lv_max: tuple[float, ...] = (100, 30, 30)  # 减温减压阀的进口流量上限
    f_min_in: tuple[float, ...] = (220, 170, 70, 100)  # 抽汽凝汽式蒸汽轮机的进汽流量下限
    f_max_in: tuple[float, ...] = (250, 200, 100, 150)  # 抽汽凝汽式蒸汽轮机的进汽流量上限
    f_min_ext: tuple[float, ...] = (170, 110, 35, 50)  # 抽汽凝汽式蒸汽轮机的抽取流量下限
    f_max_ext: tuple[float, ...] = (200, 160, 70, 90)  # 抽汽凝汽式蒸汽轮机的抽取流量上限
    f_min_exh: tuple[float, ...] = (35, 35, 35, 30)  # 抽汽凝汽式蒸汽轮机的排出流量下限
    f_max_exh: tuple[float, ...] = (55, 60, 70, 60)  # 抽汽凝汽式蒸汽轮机的排出流量上限

    @property
    def boiler_count(self) -> int:
        return len(self.f_max_b)  # 锅炉的数量

    @property
    def extraction_turbine_count(self) -> int:
        return len(self.a_st)  # 抽汽凝汽式蒸汽轮机的数量

    @property
    def back_pressure_turbine_count(self) -> int:
        return len(self.motor_power)  # 背压式蒸汽汽轮机/电机的数量

    @property
    def valve_count(self) -> int:
        return len(self.c_lv)  # 减温减压阀的数量


@dataclass(frozen=True)
class RenewableParams:
    """Wind turbine, solar heat collector, and thermal storage parameters."""

    wind_rated_power: float = 1500  # 额定功率1.5MW
    profit_rate: float = 0.0179  # 年利润率
    equipment_life_years: int = 25  # 设备生命周期
    wind_investment_per_kw_usd: float = 1600  # 风力发电机单位投资成本 $/kW
    shc_investment_per_m2_usd: float = 78  # 集热器投资成本 $/m2
    tsk_investment_per_m3_usd: float = 811.2  # 储热水箱的投资成本 $/m3
    tsk_volume_per_item: float = 0.6  # 储热水箱体积 m3
    shc_area_per_tsk_item: float = 15  # 集热器面积 m2
    maintenance_ratio: float = 0.02  # 维护成本是总成本的 2%
    t_in: float = 90  # 集热器输出温度 °C
    t_out: float = 60  # 集热器入口温度 °C
    t_ambient: float = 20  # 环境温度 °C
    t_sat: float = 139  # 饱和水蒸气温度 °C
    t_ls: float = 146  # 低压蒸汽温度 °C
    cp_w: float = 1.163  # 介质水的比热容 KWH/t°C
    cp_sat: float = 0.3746  # 饱和水蒸气的比热容 KWH/t°C
    r_w: float = 597.72  # 汽化潜热 KWH/t
    loss_tsk: float = 0.000833  # 水箱热损失系数 KW/m2K
    storage_time: float = 5  # 储存时间 h
    tsk_surface_area: float = 88560  # 储热水箱表面积 m2
    time_day: float = 12  # 白天时间 h
    time_night: float = 12  # 夜间时间 h
    days_per_year: int = 365

    def investment_factor(self) -> float:  # 投资成本系数(年平均利润率)
        rate = self.profit_rate
        years = self.equipment_life_years
        return rate * (1 + rate) ** years / ((1 + rate) ** years - 1)

    @property
    def storage_temperature(self) -> float:
        return (self.t_in + self.t_out) / 2  # 储热水箱温度 °C

    @property
    def ls_generation_heat(self) -> float:  # 集热器产生单位气压蒸汽需要的能量
        return (  # 液态水升温、汽化潜热和蒸汽过热三部分
            self.cp_w * (self.t_sat - self.t_in)
            + self.cp_sat * (self.t_ls - self.t_sat)
            + self.r_w
        )


@dataclass(frozen=True)
class EmissionParams:
    """Emission and GWP(全球变暖潜势) parameters."""

    fuel_factor: float = 3.2233  # 温室气体排放系数
    electricity_factor: float = 0.4019
    gwp_co2: float = 1
    gwp_co: float = 1.9
    gwp_ch4: float = 25
    gwp_n2o: float = 298
    
    #可持续公用工程系统(太阳能集热器、风力发电机、蓄热水箱、煤电、工业用水、煤炭)的过程排放
    shc: tuple[float, float, float, float] = (  # SHC 1/m2
        128.4309187,
        0.510009292,
        0.43040935,
        0.005325,
    )
    wind: tuple[float, float, float, float] = (  # WT 1/KWH
        0.028473831,
        0.000173521,
        9.06026e-05,
        9.35e-07,
    )
    tsk: tuple[float, float, float, float] = (  # TSK 600/L
        721.1260283,
        6.020131533,
        2.1150384,
        0.02061,
    )
    electricity: tuple[float, float, float, float] = (  # electric 1/KWH
        0.930489399,
        0.00017446,
        0.002634332,
        1.41536e-05,
    )
    water: tuple[float, float, float, float] = (  # water 1/kg
        0.00619,
        0.00000285,
        0.0000103,
        0.0000002,
    )
    fuel: tuple[float, float, float, float] = (  # fuel 1/kg
        0.058,
        0.0000943,
        0.00534,
        0.00000134,
    )

    def weighted_gwp(self, values: tuple[float, float, float, float]) -> float:
        # 计算 可持续公用工程系统 加权全球变暖潜势
        co2, co, ch4, n2o = values
        return (
            self.gwp_co2 * co2
            + self.gwp_co * co
            + self.gwp_ch4 * ch4
            + self.gwp_n2o * n2o
        )


@dataclass(frozen=True)
class ScenarioParams:
    """Uncertain solar radiation and wind power scenarios."""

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
    """Top-level model configuration."""

    name: str = "SUS-TS-SO"
    periods: tuple[str, str] = ("daytime", "nighttime")
    epsilon: float = 2758570.84210526
    big_m: float = 1_000_000
    price: PriceParams = field(default_factory=PriceParams)
    utility: UtilitySystemParams = field(default_factory=UtilitySystemParams)
    renewable: RenewableParams = field(default_factory=RenewableParams)
    emission: EmissionParams = field(default_factory=EmissionParams)
    scenario: ScenarioParams = field(default_factory=ScenarioParams)


@dataclass(frozen=True)
class ScenarioData:
    """Expanded stochastic scenarios."""

    scenarios: tuple[tuple[float, float], ...]
    probabilities: tuple[float, ...]

    @property
    def count(self) -> int:
        return len(self.probabilities)


@dataclass
class ModelArtifacts:
    """All model objects needed after optimization."""

    model: gp.Model
    config: ModelConfig
    scenarios: ScenarioData
    variables: dict[str, Any]
    expressions: dict[str, Any]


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


def slice_sum(values: dict[tuple[int, int], Any], start: int, end: int, count: int) -> dict[int, Any]:
    """Sum a scenario-indexed dictionary over first-axis indices [start, end)."""

    return {
        scenario: gp.quicksum(values[index, scenario] for index in range(start, end))
        for scenario in range(count)
    }


def variable_sum(values: dict[int, gp.Var], start: int, end: int) -> Any:
    """Sum a one-dimensional variable dictionary over [start, end)."""

    return gp.quicksum(values[index] for index in range(start, end))


def add_variables(model: gp.Model, config: ModelConfig, scenarios: ScenarioData) -> dict[str, Any]:
    utility = config.utility
    periods = config.periods
    scenario_count = scenarios.count

    f_fuel = model.addVars(
        periods,
        range(utility.boiler_count),
        range(scenario_count),
        vtype=GRB.CONTINUOUS,
        name="fuelFlow",
    )
    f_boiler = model.addVars(
        periods,
        range(utility.boiler_count),
        range(scenario_count),
        vtype=GRB.CONTINUOUS,
        name="boilerSteamFlow",
    )
    f_ext = model.addVars(
        periods,
        range(utility.extraction_turbine_count),
        range(scenario_count),
        vtype=GRB.CONTINUOUS,
        name="extractSTflow",
    )
    f_lv_in = model.addVars(
        periods,
        range(utility.valve_count),
        range(scenario_count),
        vtype=GRB.CONTINUOUS,
        name="inletLVflow",
    )
    p_e_imp = model.addVars(
        range(scenario_count),
        vtype=GRB.CONTINUOUS,
        name="importElectricPower",
    )
    steam_ene = model.addVars(
        range(scenario_count),
        vtype=GRB.CONTINUOUS,
        name="LSenergy",
    )
    tsk_ene = model.addVars(
        range(scenario_count),
        vtype=GRB.CONTINUOUS,
        name="TSK_energy",
    )
    tsk_re = model.addVars(
        range(scenario_count),
        lb=-GRB.INFINITY,
        vtype=GRB.CONTINUOUS,
        name="TSK_energyAfterTime",
    )
    tsk_loss = model.addVars(
        range(scenario_count),
        lb=-GRB.INFINITY,
        vtype=GRB.CONTINUOUS,
        name="TSKEnergyAfterLoss",
    )
    shc_ls = model.addVars(
        range(scenario_count),
        vtype=GRB.CONTINUOUS,
        name="import_LS_fromSHC",
    )
    tsk_ls = model.addVars(
        range(scenario_count),
        vtype=GRB.CONTINUOUS,
        name="import_LS_fromTSK",
    )
    y = model.addVars(
        range(utility.back_pressure_turbine_count),
        range(scenario_count),
        vtype=GRB.BINARY,
        name="UsingMotor",
    )

    n_wt = model.addVar(vtype=GRB.INTEGER, name="WT_number")
    s_shc = model.addVar(vtype=GRB.INTEGER, name="SHC_area")
    using_tsk = model.addVar(vtype=GRB.BINARY, name="UsingTSK")
    size_tsk = model.addVar(vtype=GRB.INTEGER, name="TSK_items")

    return {
        "f_fuel": f_fuel,
        "f_boiler": f_boiler,
        "f_ext": f_ext,
        "f_lv_in": f_lv_in,
        "p_e_imp": p_e_imp,
        "steam_ene": steam_ene,
        "tsk_ene": tsk_ene,
        "tsk_re": tsk_re,
        "tsk_loss": tsk_loss,
        "shc_ls": shc_ls,
        "tsk_ls": tsk_ls,
        "y": y,
        "n_wt": n_wt,
        "s_shc": s_shc,
        "using_tsk": using_tsk,
        "size_tsk": size_tsk,
    }


def build_expressions(config: ModelConfig, scenarios: ScenarioData, variables: dict[str, Any]) -> dict[str, Any]:
    utility = config.utility
    renewable = config.renewable
    emission = config.emission
    price = config.price
    periods = config.periods
    scenario_count = scenarios.count

    f_fuel = variables["f_fuel"]
    f_boiler = variables["f_boiler"]
    f_ext = variables["f_ext"]
    f_lv_in = variables["f_lv_in"]
    p_e_imp = variables["p_e_imp"]
    shc_ls = variables["shc_ls"]
    tsk_ls = variables["tsk_ls"]
    y = variables["y"]
    n_wt = variables["n_wt"]
    s_shc = variables["s_shc"]
    using_tsk = variables["using_tsk"]
    size_tsk = variables["size_tsk"]

    f_in = {
        (period, turbine, scenario): (
            utility.a_st[turbine] * f_ext[period, turbine, scenario]
            + utility.b_st[turbine]
        )
        for period in periods
        for turbine in range(utility.extraction_turbine_count)
        for scenario in range(scenario_count)
    }
    f_st = {
        (turbine, scenario): (
            (1 - y[turbine, scenario]) * utility.back_pressure_flow[turbine]
        )
        for turbine in range(utility.back_pressure_turbine_count)
        for scenario in range(scenario_count)
    }
    sum_motor_power = {
        scenario: gp.quicksum(
            y[turbine, scenario] * utility.motor_power[turbine]
            for turbine in range(utility.back_pressure_turbine_count)
        )
        for scenario in range(scenario_count)
    }
    sum_lv = {
        (period, scenario): gp.quicksum(
            (utility.c_lv[valve] - 1) * f_lv_in[period, valve, scenario]
            for valve in range(utility.valve_count)
        )
        for period in periods
        for scenario in range(scenario_count)
    }
    sum_fuel = {
        (period, scenario): gp.quicksum(
            f_fuel[period, boiler, scenario]
            for boiler in range(utility.boiler_count)
        )
        for period in periods
        for scenario in range(scenario_count)
    }
    sum_boiler = {
        (period, scenario): gp.quicksum(
            f_boiler[period, boiler, scenario]
            for boiler in range(utility.boiler_count)
        )
        for period in periods
        for scenario in range(scenario_count)
    }

    f_st_hs = slice_sum(f_st, 0, 6, scenario_count)
    f_st_ms = slice_sum(f_st, 6, 12, scenario_count)
    f_st_ls = slice_sum(f_st, 2, 12, scenario_count)
    tsk_ls_sum = variable_sum(tsk_ls, 0, scenario_count)

    q_shc = {
        scenario: scenarios.scenarios[scenario][0] / renewable.time_day * s_shc
        for scenario in range(scenario_count)
    }

    wp_energy = gp.quicksum(
        scenarios.probabilities[scenario]
        * n_wt
        * scenarios.scenarios[scenario][1]
        * 24
        * renewable.days_per_year
        for scenario in range(scenario_count)
    )
    import_electricity = gp.quicksum(
        scenarios.probabilities[scenario]
        * p_e_imp[scenario]
        * 24
        * renewable.days_per_year
        for scenario in range(scenario_count)
    )
    water_lv = gp.quicksum(
        scenarios.probabilities[scenario]
        * (
            sum_lv["daytime", scenario] * renewable.time_day
            + sum_lv["nighttime", scenario] * renewable.time_night
        )
        * 1000
        * renewable.days_per_year
        for scenario in range(scenario_count)
    )
    fuel_year = gp.quicksum(
        scenarios.probabilities[scenario]
        * (
            sum_fuel["daytime", scenario] * renewable.time_day
            + sum_fuel["nighttime", scenario] * renewable.time_night
        )
        * 1000
        * renewable.days_per_year
        for scenario in range(scenario_count)
    )

    volume_tsk = size_tsk * renewable.tsk_volume_per_item
    gwp_shc = emission.weighted_gwp(emission.shc) * s_shc
    gwp_wt = emission.weighted_gwp(emission.wind) * wp_energy
    gwp_tsk = using_tsk * emission.weighted_gwp(emission.tsk) * size_tsk
    gwp_e = emission.weighted_gwp(emission.electricity) * import_electricity
    gwp_water = emission.weighted_gwp(emission.water) * water_lv
    gwp_fuel = emission.weighted_gwp(emission.fuel) * fuel_year
    gwp_back = gwp_shc + gwp_wt + gwp_tsk + gwp_e + gwp_water + gwp_fuel
    gwp_real = 3.667 * 0.75 * fuel_year * emission.gwp_co2
    gwp_100 = (gwp_back + gwp_real) / 1000

    size = n_wt * renewable.wind_rated_power
    cost1 = (
        renewable.investment_factor()
        * (
            price.exchange_rate * renewable.wind_investment_per_kw_usd * size
            + price.exchange_rate * renewable.shc_investment_per_m2_usd * s_shc
            + using_tsk
            * price.exchange_rate
            * renewable.tsk_investment_per_m3_usd
            * volume_tsk
        )
        * (1 + renewable.maintenance_ratio)
    )
    cost2 = gp.quicksum(
        scenarios.probabilities[scenario]
        * (
            (
                price.fuel * sum_fuel["daytime", scenario]
                + price.water * sum_lv["daytime", scenario]
                + price.electricity * p_e_imp[scenario]
            )
            * renewable.time_day
            + (
                price.fuel * sum_fuel["nighttime", scenario]
                + price.water * sum_lv["nighttime", scenario]
                + price.electricity * p_e_imp[scenario]
            )
            * renewable.time_night
        )
        * renewable.days_per_year
        for scenario in range(scenario_count)
    )
    cost3 = gp.quicksum(
        scenarios.probabilities[scenario]
        * (
            (
                emission.fuel_factor * 1000 * sum_fuel["daytime", scenario]
                + emission.electricity_factor * p_e_imp[scenario]
            )
            * renewable.time_day
            * renewable.days_per_year
            / 1000
            * price.carbon_tax
            + (
                emission.fuel_factor * 1000 * sum_fuel["nighttime", scenario]
                + emission.electricity_factor * p_e_imp[scenario]
            )
            * renewable.time_night
            * renewable.days_per_year
            / 1000
            * price.carbon_tax
        )
        for scenario in range(scenario_count)
    )
    objective = cost1 + cost2 + cost3

    return {
        "f_in": f_in,
        "f_st": f_st,
        "sum_motor_power": sum_motor_power,
        "sum_lv": sum_lv,
        "sum_fuel": sum_fuel,
        "sum_boiler": sum_boiler,
        "f_st_hs": f_st_hs,
        "f_st_ms": f_st_ms,
        "f_st_ls": f_st_ls,
        "tsk_ls_sum": tsk_ls_sum,
        "q_shc": q_shc,
        "volume_tsk": volume_tsk,
        "cost1": cost1,
        "cost2": cost2,
        "cost3": cost3,
        "objective": objective,
        "gwp_100": gwp_100,
        "gwp_back": gwp_back,
        "gwp_real": gwp_real,
        "gwp_shc": gwp_shc,
        "gwp_wt": gwp_wt,
        "gwp_tsk": gwp_tsk,
        "gwp_e": gwp_e,
        "gwp_water": gwp_water,
        "gwp_fuel": gwp_fuel,
        "fuel_year": fuel_year,
    }


def add_constraints(
    model: gp.Model,
    config: ModelConfig,
    scenarios: ScenarioData,
    variables: dict[str, Any],
    expressions: dict[str, Any],
) -> None:
    utility = config.utility
    renewable = config.renewable
    periods = config.periods
    scenario_count = scenarios.count

    f_fuel = variables["f_fuel"]
    f_boiler = variables["f_boiler"]
    f_ext = variables["f_ext"]
    f_lv_in = variables["f_lv_in"]
    p_e_imp = variables["p_e_imp"]
    steam_ene = variables["steam_ene"]
    tsk_ene = variables["tsk_ene"]
    tsk_re = variables["tsk_re"]
    tsk_loss = variables["tsk_loss"]
    shc_ls = variables["shc_ls"]
    tsk_ls = variables["tsk_ls"]
    n_wt = variables["n_wt"]
    s_shc = variables["s_shc"]
    using_tsk = variables["using_tsk"]
    size_tsk = variables["size_tsk"]

    f_in = expressions["f_in"]
    f_st = expressions["f_st"]
    sum_motor_power = expressions["sum_motor_power"]
    sum_boiler = expressions["sum_boiler"]
    f_st_hs = expressions["f_st_hs"]
    f_st_ms = expressions["f_st_ms"]
    f_st_ls = expressions["f_st_ls"]
    tsk_ls_sum = expressions["tsk_ls_sum"]
    q_shc = expressions["q_shc"]

    for scenario in range(scenario_count):
        model.addConstr(
            q_shc[scenario] >= steam_ene[scenario] + tsk_ene[scenario],
            name=f"energyAllocation[{scenario}]",
        )

    model.addConstr(
        s_shc <= size_tsk * renewable.shc_area_per_tsk_item,
        name="TSK_size_upper",
    )
    model.addConstr(
        s_shc >= size_tsk * renewable.shc_area_per_tsk_item - renewable.shc_area_per_tsk_item,
        name="TSK_size_lower",
    )
    model.addConstr(tsk_ls_sum <= config.big_m * using_tsk, name="z_TSK")
    model.addConstr(expressions["gwp_100"] <= config.epsilon, name="epsilon_GWP")

    for period in periods:
        for boiler in range(utility.boiler_count):
            for scenario in range(scenario_count):
                model.addConstr(
                    (
                        utility.a_boiler[boiler] * utility.f_max_b[boiler]
                        + (utility.b_boiler[boiler] + 1)
                        * f_boiler[period, boiler, scenario]
                    )
                    * (utility.h_ss - utility.h_fw)
                    == utility.q_fuel * f_fuel[period, boiler, scenario],
                    name=f"boilerModel[{period},{boiler},{scenario}]",
                )

    for period in periods:
        for scenario in range(scenario_count):
            model.addConstr(
                sum_boiler[period, scenario]
                >= (
                    f_in[period, 0, scenario]
                    + f_in[period, 1, scenario]
                    + f_in[period, 2, scenario]
                    + f_lv_in[period, 0, scenario]
                ),
                name=f"SS_balance[{period},{scenario}]",
            )
            model.addConstr(
                (
                    f_ext[period, 0, scenario]
                    + f_ext[period, 1, scenario]
                    + utility.c_lv[0] * f_lv_in[period, 0, scenario]
                )
                >= (
                    utility.demand_sh[0]
                    + f_in[period, 3, scenario]
                    + f_lv_in[period, 1, scenario]
                    + f_st_hs[scenario]
                ),
                name=f"HS_balance[{period},{scenario}]",
            )
            model.addConstr(
                (
                    f_ext[period, 2, scenario]
                    + f_ext[period, 3, scenario]
                    + f_st[0, scenario]
                    + f_st[1, scenario]
                    + utility.c_lv[1] * f_lv_in[period, 1, scenario]
                )
                >= (
                    utility.demand_sh[1]
                    + f_lv_in[period, 2, scenario]
                    + f_st_ms[scenario]
                ),
                name=f"MS_balance[{period},{scenario}]",
            )

    for scenario in range(scenario_count):
        model.addConstr(
            (
                f_st_ls[scenario]
                + utility.c_lv[2] * f_lv_in["daytime", 2, scenario]
                + shc_ls[scenario]
            )
            >= utility.demand_sh[2],
            name=f"LS_balance_daytime[{scenario}]",
        )
        model.addConstr(
            (
                f_st_ls[scenario]
                + utility.c_lv[2] * f_lv_in["nighttime", 2, scenario]
                + tsk_ls[scenario]
            )
            >= utility.demand_sh[2],
            name=f"LS_balance_nighttime[{scenario}]",
        )

    for period in periods:
        for turbine in range(utility.extraction_turbine_count):
            for scenario in range(scenario_count):
                exhaust_flow = f_in[period, turbine, scenario] - f_ext[period, turbine, scenario]
                model.addConstr(
                    exhaust_flow <= utility.f_max_exh[turbine],
                    name=f"exhaustSTflowUpper[{period},{turbine},{scenario}]",
                )
                model.addConstr(
                    exhaust_flow >= utility.f_min_exh[turbine],
                    name=f"exhaustSTflowLower[{period},{turbine},{scenario}]",
                )
                model.addConstr(
                    f_in[period, turbine, scenario] <= utility.f_max_in[turbine],
                    name=f"inletSTflowUpper[{period},{turbine},{scenario}]",
                )
                model.addConstr(
                    f_in[period, turbine, scenario] >= utility.f_min_in[turbine],
                    name=f"inletSTflowLower[{period},{turbine},{scenario}]",
                )
                model.addConstr(
                    f_ext[period, turbine, scenario] <= utility.f_max_ext[turbine],
                    name=f"extractSTflowUpper[{period},{turbine},{scenario}]",
                )
                model.addConstr(
                    f_ext[period, turbine, scenario] >= utility.f_min_ext[turbine],
                    name=f"extractSTflowLower[{period},{turbine},{scenario}]",
                )

    for period in periods:
        for valve in range(utility.valve_count):
            for scenario in range(scenario_count):
                model.addConstr(
                    f_lv_in[period, valve, scenario] <= utility.lv_max[valve],
                    name=f"inletLVflowUpper[{period},{valve},{scenario}]",
                )

    for period in periods:
        for boiler in range(utility.boiler_count):
            for scenario in range(scenario_count):
                model.addConstr(
                    f_boiler[period, boiler, scenario] <= utility.f_max_b[boiler],
                    name=f"boilerSteamFlowUpper[{period},{boiler},{scenario}]",
                )

    for scenario in range(scenario_count):
        model.addConstr(
            steam_ene[scenario] == shc_ls[scenario] * renewable.ls_generation_heat,
            name=f"LS_generation_SHC[{scenario}]",
        )
        model.addConstr(
            tsk_loss[scenario]
            == (
                tsk_ene[scenario] * renewable.time_day
                - renewable.loss_tsk
                * renewable.tsk_surface_area
                * (renewable.storage_temperature - renewable.t_ambient)
                * renewable.storage_time
            ),
            name=f"TSK_lossModel[{scenario}]",
        )
        model.addConstr(
            tsk_re[scenario] == gp.max_(tsk_loss[scenario], constant=0),
            name=f"actuallyRemainEnergy[{scenario}]",
        )
        model.addConstr(
            tsk_re[scenario] / renewable.time_night
            == tsk_ls[scenario] * renewable.ls_generation_heat,
            name=f"LS_generation_TSK[{scenario}]",
        )
        model.addConstr(
            shc_ls[scenario] <= utility.demand_sh[2],
            name=f"shc_ls_upper[{scenario}]",
        )
        model.addConstr(
            tsk_ls[scenario] <= utility.demand_sh[2],
            name=f"tsk_ls_upper[{scenario}]",
        )
        model.addConstr(
            n_wt * scenarios.scenarios[scenario][1] + p_e_imp[scenario]
            >= sum_motor_power[scenario],
            name=f"electricBalance[{scenario}]",
        )


def build_model(config: ModelConfig | None = None) -> ModelArtifacts:
    config = config or ModelConfig()
    scenarios = create_scenarios(config.scenario)
    model = gp.Model(config.name)

    variables = add_variables(model, config, scenarios)
    expressions = build_expressions(config, scenarios, variables)
    model.setObjective(expressions["objective"], GRB.MINIMIZE)
    add_constraints(model, config, scenarios, variables, expressions)

    return ModelArtifacts(model, config, scenarios, variables, expressions)


def optimize_model(config: ModelConfig | None = None) -> ModelArtifacts:
    artifacts = build_model(config)
    artifacts.model.optimize()
    return artifacts


def value(expression: Any) -> float:
    """Return a numeric value for a solved Gurobi variable or expression."""

    if hasattr(expression, "X"):
        return expression.X
    if hasattr(expression, "getValue"):
        return expression.getValue()
    return float(expression)


def print_scenario_results(artifacts: ModelArtifacts) -> None:
    config = artifacts.config
    variables = artifacts.variables
    scenario_count = artifacts.scenarios.count

    f_fuel = variables["f_fuel"]
    f_boiler = variables["f_boiler"]
    f_ext = variables["f_ext"]
    f_lv_in = variables["f_lv_in"]
    p_e_imp = variables["p_e_imp"]
    steam_ene = variables["steam_ene"]
    tsk_ene = variables["tsk_ene"]
    tsk_re = variables["tsk_re"]
    tsk_loss = variables["tsk_loss"]
    shc_ls = variables["shc_ls"]
    tsk_ls = variables["tsk_ls"]
    y = variables["y"]

    for scenario in range(scenario_count):
        print(" ------  scenario   ", scenario, "  ------- ")
        for period in config.periods:
            for boiler in range(config.utility.boiler_count):
                var = f_fuel[period, boiler, scenario]
                print(var.VarName, " = ", var.X)

        for period in config.periods:
            for boiler in range(config.utility.boiler_count):
                var = f_boiler[period, boiler, scenario]
                print(var.VarName, " = ", var.X)

        for period in config.periods:
            for turbine in range(config.utility.extraction_turbine_count):
                var = f_ext[period, turbine, scenario]
                print(var.VarName, " = ", var.X)

        for period in config.periods:
            for valve in range(config.utility.valve_count):
                var = f_lv_in[period, valve, scenario]
                print(var.VarName, " = ", var.X)

        print(p_e_imp[scenario].VarName, " = ", p_e_imp[scenario].X)
        print(steam_ene[scenario].VarName, " = ", steam_ene[scenario].X)
        print(tsk_ene[scenario].VarName, " = ", tsk_ene[scenario].X)
        print(tsk_re[scenario].VarName, " = ", tsk_re[scenario].X)
        print(tsk_loss[scenario].VarName, " = ", tsk_loss[scenario].X)
        print(shc_ls[scenario].VarName, " = ", round(shc_ls[scenario].X, 2))
        print(tsk_ls[scenario].VarName, " = ", round(tsk_ls[scenario].X, 2))

        for turbine in range(config.utility.back_pressure_turbine_count):
            var = y[turbine, scenario]
            print(var.VarName, " = ", var.X)
        print("\n")


def print_summary(artifacts: ModelArtifacts) -> None:
    model = artifacts.model
    variables = artifacts.variables
    expressions = artifacts.expressions
    renewable = artifacts.config.renewable

    print(variables["n_wt"].VarName, " = ", variables["n_wt"].X)
    print(variables["s_shc"].VarName, " = ", variables["s_shc"].X)
    print(variables["using_tsk"].VarName, " = ", variables["using_tsk"].X)
    print("volume_TSK =", round(value(expressions["volume_tsk"])))

    print("\nCost analysis")
    print("Obj= %.3f" % model.objVal)
    print("cost1 =", round(value(expressions["cost1"])))
    print("cost2 =", round(value(expressions["cost2"])))
    print("cost3 =", round(value(expressions["cost3"])))
    print("investment_factor =", round(renewable.investment_factor(), 4))
    print("GWP_100 =", round(value(expressions["gwp_100"])))
    print("background_process_GWP =", round(value(expressions["gwp_back"])))
    print("direct_process_GWP =", round(value(expressions["gwp_real"])))
    print("GWP_SHC =", round(value(expressions["gwp_shc"])))
    print("GWP_WT =", round(value(expressions["gwp_wt"])))
    print("GWP_TSK =", round(value(expressions["gwp_tsk"])))
    print("GWP_e =", round(value(expressions["gwp_e"])))
    print("GWP_water =", round(value(expressions["gwp_water"])))
    print("GWP_fuel =", round(value(expressions["gwp_fuel"])))
    print("fuel_year =", round(value(expressions["fuel_year"])))


def print_results(artifacts: ModelArtifacts) -> None:
    if artifacts.model.Status != GRB.OPTIMAL:
        print(f"Optimization finished with status {artifacts.model.Status}.")
        return

    print_scenario_results(artifacts)
    print_summary(artifacts)


def main() -> None:
    artifacts = optimize_model()
    print_results(artifacts)


if __name__ == "__main__":
    main()
