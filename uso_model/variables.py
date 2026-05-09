"""Decision variable creation for the Gurobi model."""

from __future__ import annotations

from typing import Any

import gurobipy as gp
from gurobipy import GRB

from .config import ModelConfig
from .scenarios import ScenarioData


def add_variables(
    model: gp.Model,
    config: ModelConfig,
    scenarios: ScenarioData,
) -> dict[str, Any]:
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
