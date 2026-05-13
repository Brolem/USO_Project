"""静态参数层。

这里集中维护经济参数、设备参数、可再生能源参数和排放参数。
这一层只描述“模型吃进去的数据是什么”，不放建模流程和求解逻辑。
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PriceParams:
    """经济参数。"""

    fuel: float = 1600  # 燃油价格
    water: float = 15  # 水价
    electricity: float = 3  # 电价
    exchange_rate: float = 6.5  # 美元汇率
    carbon_tax_usd_per_ton: float = 10  # 碳税 10$/t

    @property
    def carbon_tax(self) -> float:
        """按汇率折算后的碳税。"""

        return self.carbon_tax_usd_per_ton * self.exchange_rate


@dataclass(frozen=True)
class UtilitySystemParams:
    """公用工程系统参数。"""

    c_lv: tuple[float, ...] = (1.075, 1.073, 1.057)  # 泄压阀系数

    # 抽汽凝汽式蒸汽轮机的特性参数。
    a_st: tuple[float, ...] = (0.813, 0.801, 0.641, 0.782)
    b_st: tuple[float, ...] = (83.34, 80.17, 60.78, 56.13)

    h_fw: float = 924.2  # 锅炉给水焓
    h_ss: float = 3390  # 超高压蒸汽焓
    q_fuel: float = 13860  # 燃料热值 KWH/ton
    a_boiler: tuple[float, ...] = (0.0851, 0.0851, 0.0913)  # 锅炉系数 a
    b_boiler: tuple[float, ...] = (0.0079, 0.0079, 0.003)  # 锅炉系数 b
    f_max_b: tuple[float, ...] = (220, 220, 200)  # 锅炉蒸汽流量上限
    f_min_b: tuple[float, ...] = (160, 160, 140)  # 锅炉蒸汽流量下限
    motor_power: tuple[float, ...] = (  # 电机功率 kw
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
    back_pressure_flow: tuple[float, ...] = (  # 背压式蒸汽轮机流量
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
    demand_sh: tuple[float, ...] = (196.46, 134.99, 55.67)  # HS、MS、LS 蒸汽需求
    lv_max: tuple[float, ...] = (100, 30, 30)  # 减温减压阀进口流量上限
    f_min_in: tuple[float, ...] = (220, 170, 70, 100)  # 抽汽凝汽式蒸汽轮机进汽流量下限
    f_max_in: tuple[float, ...] = (250, 200, 100, 150)  # 抽汽凝汽式蒸汽轮机进汽流量上限
    f_min_ext: tuple[float, ...] = (170, 110, 35, 50)  # 抽汽凝汽式蒸汽轮机抽汽流量下限
    f_max_ext: tuple[float, ...] = (200, 160, 70, 90)  # 抽汽凝汽式蒸汽轮机抽汽流量上限
    f_min_exh: tuple[float, ...] = (35, 35, 35, 30)  # 抽汽凝汽式蒸汽轮机排汽流量下限
    f_max_exh: tuple[float, ...] = (55, 60, 70, 60)  # 抽汽凝汽式蒸汽轮机排汽流量上限

    @property
    def boiler_count(self) -> int:
        """锅炉数量。"""

        return len(self.f_max_b)

    @property
    def extraction_turbine_count(self) -> int:
        """抽汽凝汽式蒸汽轮机数量。"""

        return len(self.a_st)

    @property
    def back_pressure_turbine_count(self) -> int:
        """背压式蒸汽轮机/电机数量。"""

        return len(self.motor_power)

    @property
    def valve_count(self) -> int:
        """减温减压阀数量。"""

        return len(self.c_lv)


@dataclass(frozen=True)
class RenewableParams:
    """风机、太阳能集热器和蓄热水箱参数。"""

    wind_rated_power: float = 1500  # 风机额定功率 1.5MW
    profit_rate: float = 0.0179  # 年利润率
    equipment_life_years: int = 25  # 设备生命周期
    wind_investment_per_kw_usd: float = 1600  # 风力发电机单位投资成本 $/kW
    shc_investment_per_m2_usd: float = 78  # 集热器投资成本 $/m2
    tsk_investment_per_m3_usd: float = 811.2  # 蓄热水箱投资成本 $/m3
    tsk_volume_per_item: float = 0.6  # 单个蓄热水箱对应体积 m3
    shc_area_per_tsk_item: float = 15  # 单个蓄热水箱对应集热面积 m2
    maintenance_ratio: float = 0.02  # 维护成本比例
    t_in: float = 90  # 集热器输出温度 °C
    t_out: float = 60  # 集热器入口温度 °C
    t_ambient: float = 20  # 环境温度 °C
    t_sat: float = 139  # 饱和水蒸气温度 °C
    t_ls: float = 146  # 低压蒸汽温度 °C
    cp_w: float = 1.163  # 水的比热容 KWH/t°C
    cp_sat: float = 0.3746  # 饱和蒸汽比热容 KWH/t°C
    r_w: float = 597.72  # 汽化潜热 KWH/t
    loss_tsk: float = 0.000833  # 水箱热损失系数 KW/m2K
    storage_time: float = 5  # 蓄热时间 h
    tsk_surface_area: float = 88560  # 蓄热水箱表面积 m2
    time_day: float = 12  # 白天时间 h
    time_night: float = 12  # 夜间时间 h
    days_per_year: int = 365

    def investment_factor(self) -> float:
        """投资成本折算系数。"""

        rate = self.profit_rate
        years = self.equipment_life_years
        return rate * (1 + rate) ** years / ((1 + rate) ** years - 1)

    @property
    def storage_temperature(self) -> float:
        """蓄热水箱平均温度。"""

        return (self.t_in + self.t_out) / 2

    @property
    def ls_generation_heat(self) -> float:
        """生成单位低压蒸汽所需的总热量。

        包含液态水升温、汽化潜热和蒸汽过热三部分。
        """

        return (
            self.cp_w * (self.t_sat - self.t_in)
            + self.cp_sat * (self.t_ls - self.t_sat)
            + self.r_w
        )


@dataclass(frozen=True)
class EmissionParams:
    """排放系数与 GWP 参数。"""

    fuel_factor: float = 3.2233  # 温室气体排放系数
    electricity_factor: float = 0.4019  # 电力排放系数
    gwp_co2: float = 1
    gwp_co: float = 1.9
    gwp_ch4: float = 25
    gwp_n2o: float = 298

    # 可持续公用工程系统各过程的生命周期排放口径。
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
        """计算某一类过程排放的加权全球变暖潜势。"""

        co2, co, ch4, n2o = values
        return (
            self.gwp_co2 * co2
            + self.gwp_co * co
            + self.gwp_ch4 * ch4
            + self.gwp_n2o * n2o
        )


@dataclass(frozen=True)
class ScenarioParams:
    """太阳辐射与风电出力的离散场景。"""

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
