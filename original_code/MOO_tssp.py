"""
双目标
最小成本&最低GWP
将蓄热水箱的体积优化为600L的固定倍数（0.6 m3）

@author: wqp
"""

import gurobipy as gp
from gurobipy import *
import numpy as np
import math
from scipy.io import loadmat

# 字典切片求和
def dictSliceSum_1(adict, start, end):
    keys = adict.keys()
    sum = 0
    for k in list(keys)[start:end]:
        sum += adict[k]
    return sum

def dictSliceSum(adict, start, end, scenario_num):
    L = list(range(start, end))
    sum = {}
    for s in range(scenario_num):
        M = 0
        for j in L:
            M += adict[j, s]
        sum[s] = M
    return sum


m = gp.Model('SUS-TS-SO')

# -------------------------------------------- 价格参数 -----------------------------------------------------------------
P_FUEL = 1600  # 燃油价格
P_WATER = 15  # 水价
P_E = 3  # 电价
P_STEAM = 180  # 蒸汽价格
exchange_R = 6.5  # 美元汇率
tax = 10 * exchange_R  # 碳税 10$/t

# --------------------------------------- UtilitySystem 参数设置 ---------------------------------------------------------
C_LV = [1.075, 1.073, 1.057]  # 泄压阀系数

# 抽汽凝汽式蒸汽轮机的参数（其实是不确定参数）
a_ST = [0.813, 0.801, 0.641, 0.782]
b_ST = [83.34, 80.17, 60.78, 56.13]

H_FW = 924.2  # 锅炉给水的焓
H_SS = 3390  # SS的焓
Q_FUEL = 13860  # 燃料的热值(KWH/ton)
a_BOILER = [0.0851, 0.0851, 0.0913]  # 锅炉系数a
b_BOILER = [0.0079, 0.0079, 0.003]  # 锅炉系数b
F_MAX_B = [220, 220, 200]  # 锅炉生产蒸汽流量的上限
F_MIN_B = [160, 160, 140]  # 锅炉生产蒸汽流量的下限

P_M = [950, 570, 620, 660, 543, 1815, 38, 61, 62, 370, 154.4, 180]  # 电机的功率kw

F = [25.8, 17.3, 8, 9.8, 8.4, 23.1, 1.8, 3.2, 3.3, 9, 4.9, 5.6]  # 背压式蒸汽轮机的流量

B = 3  # 锅炉的数量
S = 4  # 抽汽凝汽式蒸汽轮机的数量
T = 12  # 背压式蒸汽汽轮机/电机的数量
LV = 3  # 减温减压阀的数量

DEMAND_SH = [196.46, 134.99, 55.67]  # 蒸汽需求HS,MS,LS

LV_MAX = [100, 30, 30]  # 减温减压阀的进口流量上限

F_MIN_IN = [220, 170, 70, 100]  # 抽汽凝汽式蒸汽轮机的进汽流量下限
F_MAX_IN = [250, 200, 100, 150]  # 抽汽凝汽式蒸汽轮机的进汽流量上限

F_MIN_EXT = [170, 110, 35, 50]  # 抽汽凝汽式蒸汽轮机的抽取流量下限
F_MAX_EXT = [200, 160, 70, 90]  # 抽汽凝汽式蒸汽轮机的抽取流量上限

F_MIN_EXH = [35, 35, 35, 30]  # 抽汽凝汽式蒸汽轮机的排出流量下限
F_MAX_EXH = [55, 60, 70, 60]  # 抽汽凝汽式蒸汽轮机的排出流量上限

# --------------------------------------------------- WT参数 ------------------------------------------------------------
# C_WT = 9.0993
# K_WT = 1.8527
W_R = 1500  # 额定功率1.5MW
# V_IN = 3  # 切入风速3m/s
# V_R = 13  # 额定风速13m/s
# V_OUT = 24  # 切出风速24m/s
profit = 0.0179  # 年利润率
N_Y = 25  # 设备生命周期
inv_WT = 1600 * exchange_R  # 单位投资成本 $/kW
# maint_WT = 25 * exchange_R  # 年化维护成本 $/kW-year
C_inv = (profit * pow(1 + profit, N_Y)) / (pow(1 + profit, N_Y) - 1)  # 投资成本系数

# ------------------------------------------------ SHC&TSK参数 ----------------------------------------------------------
# inv_SHC = 174.5 * exchange_R  # 集热器投资成本 $/m2
inv_SHC = 78 * exchange_R  # 集热器投资成本 $/m2
# inv_TSK = 811.2 * exchange_R  # 储热水箱的投资成本 $/m3
inv_TSK = 811.2 * exchange_R  # 储热水箱的投资成本 $/m3
rat = 0.04  # 储热水箱体积和集热器面积之比 m3/m2
# rat = 0.004  # 储热水箱体积和集热器面积之比 m3/m2
maint_all = 0.02  # 维护成本是总成本的 2%
T_in = 90  # 集热器输出温度 °C
T_out = 60  # 集热器入口温度 °C
T_a = 20  # 环境温度 °C
T_s = (T_in + T_out) / 2  # 储热水箱温度 °C
T_sat = 139  # 饱和水蒸气温度 °C
T_LS = 146  # LS温度 °C
Cp_w = 1.163  # 介质水的比热容 KWH/t°C
Cp_sat = 0.3746  # 饱和水蒸气的比热容 KWH/t°C
r_w = 597.72  # 汽化潜热 KWH/t
Loss_TSK = 0.000833  # 水箱热损失系数 KW/m2K
# Time_sto = 8  # 预设蓄热水箱存储时间8h
Time_sto = 5  # 预设蓄热水箱存储时间5h
# S_TSK = 48.5604  # 蓄热水箱的面积
S_TSK = 88560  # 蓄热水箱的面积

Time_day = 12  # 白天时间12h
Time_night = 12  # 夜间时间12h

# -------------------------------------------- 环境参数 ------------------------------------------------------------------
# 排放系数
G_FUEL = 3.2233
G_E = 0.4019

# GWP100参数
GWP_CO2 = 1
GWP_CO = 1.9
GWP_CH4 = 25
GWP_N2O = 298

# SHC 1/m2
SHC_CO2 = 128.4309187
SHC_CO = 0.510009292
SHC_CH4 = 0.43040935
SHC_N2O = 0.005325

# WT 1/KWH
WT_CO2 = 0.028473831
WT_CO = 0.000173521
WT_CH4 = 9.06026e-05
WT_N2O = 9.35e-07

# TSK 600/L
TSK_CO2 = 721.1260283
TSK_CO = 6.020131533
TSK_CH4 = 2.1150384
TSK_N2O = 0.02061

# electric 1/KWH
e_CO2 = 0.930489399
e_CO = 0.00017446
e_CH4 = 0.002634332
e_N2O = 1.41536e-05

# water 1/kg
water_CO2 = 0.00619
water_CO = 0.00000285
water_CH4 = 0.0000103
water_N2O = 0.0000002

# fuel 1/kg
fuel_CO2 = 0.058
fuel_CO = 0.0000943
fuel_CH4 = 0.00534
fuel_N2O = 0.00000134

# ------------------------------------------------- 随机场景 -------------------------------------------------------------
period = ['daytime', 'nighttime']
rad = [0.7244, 4.6207, 1.8826, 3.2090]
prob_rad = [0.1859, 0.2284, 0.3316, 0.2540]
windPower = [0, 7.83, 12.74, 27.82, 54.07, 86.3, 153.72, 172.04, 226.3, 298.16, 399.62, 511.79, 644.91, 838.74, 1021.18, 1277.7, 1500]
prob_WP = [0.1, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05, 0.15]
scenarios = []
for k in range(len(rad)):
    for t in range(len(windPower)):
        scenarios.append([rad[k], windPower[t]])
prob = []
for k in range(len(rad)):
    for t in range(len(windPower)):
        prob.append(prob_rad[k] * prob_WP[t])
scenario_num = len(prob)

big_M = 1000000

# -------------------------------------------- 变量设置 ------------------------------------------------------------------
# Stage 2
f_fuel = {}
for i in period:
    for j in range(B):
        for s in range(scenario_num):
            f_fuel[i, j, s] = m.addVar(vtype=GRB.CONTINUOUS, name='fuelFlow_' + str(i) + '_' + str(j) + '_' + str(s))

f_boiler = {}
for i in period:
    for j in range(B):
        for s in range(scenario_num):
            f_boiler[i, j, s] = m.addVar(vtype=GRB.CONTINUOUS,
                                         name='boilerSteamFlow_' + str(i) + '_' + str(j) + '_' + str(s))

f_ext = {}
for i in period:
    for j in range(S):
        for s in range(scenario_num):
            f_ext[i, j, s] = m.addVar(vtype=GRB.CONTINUOUS,
                                      name='extractSTflow_' + str(i) + '_' + str(j) + '_' + str(s))

# f_in = {}
# for i in period:
#     for j in range(S):
#         for s in range(scenario_num):
#             f_in[i, j, s] = m.addVar(vtype=GRB.CONTINUOUS, name='inletSTflow_' + str(i) + '_' + str(j) + '_' + str(s))

f_lv_in = {}
for i in period:
    for j in range(LV):
        for s in range(scenario_num):
            f_lv_in[i, j, s] = m.addVar(vtype=GRB.CONTINUOUS,
                                        name='inletLVflow_' + str(i) + '_' + str(j) + '_' + str(s))

P_e_imp = {}
for s in range(scenario_num):
    P_e_imp[s] = m.addVar(vtype=GRB.CONTINUOUS, name='importElectricPower_' + str(s))

steam_ene = {}
for s in range(scenario_num):
    steam_ene[s] = m.addVar(vtype=GRB.CONTINUOUS, name='LSenergy_' + str(s))

tsk_ene = {}
for s in range(scenario_num):
    tsk_ene[s] = m.addVar(vtype=GRB.CONTINUOUS, name='TSK-energy_' + str(s))

tsk_re = {}
for s in range(scenario_num):
    tsk_re[s] = m.addVar(lb=-GRB.INFINITY, vtype=GRB.CONTINUOUS, name='TSK-energyAfterTime_' + str(s))

tsk_loss = {}
for s in range(scenario_num):
    tsk_loss[s] = m.addVar(lb=-GRB.INFINITY, vtype=GRB.CONTINUOUS, name='TSKEnergyAfterLoss_' + str(s))

shc_ls = {}
for s in range(scenario_num):
    shc_ls[s] = m.addVar(vtype=GRB.CONTINUOUS, name='import-LS-fromSHC_' + str(s))

tsk_ls = {}
for s in range(scenario_num):
    tsk_ls[s] = m.addVar(vtype=GRB.CONTINUOUS, name='import-LS-fromTSK_' + str(s))

y = {}
for j in range(T):
    for s in range(scenario_num):
        y[j, s] = m.addVar(vtype=GRB.BINARY, name='UsingMotor_' + str(j) + '_' + str(s))  # y=1 使用电机

# Stage 1
N_WT = m.addVar(vtype=GRB.INTEGER, name='WT-number')

S_SHC = m.addVar(vtype=GRB.INTEGER, name='SHC-area')

z = m.addVar(vtype=GRB.BINARY, name='UsingTSK')

size_TSK = m.addVar(vtype=GRB.INTEGER, name='TSK-items')
volume_TSK = size_TSK * 0.6  # TSk真正的体积 /m3
# z = 0
# 真正决定是否使用TSK的是 ： [z * S_SHC]
# z = {}
# for k in range(3):
#     z[k] = m.addVar(vtype=GRB.BINARY, name='Using_SHC_TSK_WT' + str(k))

# auxiliary variable
f_in = {}
for i in period:
    for j in range(S):
        for s in range(scenario_num):
            f_in[i, j, s] = a_ST[j] * f_ext[i, j, s] + b_ST[j]

f_ST = {}
for j in range(T):
    for s in range(scenario_num):
        f_ST[j, s] = (1 - y[j, s]) * F[j]  # ST流量

sum_M = {}
for s in range(scenario_num):
    sum_M[s] = 0
    for j in range(T):
        sum_M[s] += y[j, s] * P_M[j]  # 电机总功率

sum_lv = {}
for s in range(scenario_num):
    for i in period:
        sum_lv[i, s] = 0
        for j in range(LV):
            sum_lv[i, s] += (C_LV[j] - 1) * f_lv_in[i, j, s]

sum_fuel = {}
for i in period:
    for s in range(scenario_num):
        sum_fuel[i, s] = 0
        for j in range(B):
            sum_fuel[i, s] += f_fuel[i, j, s]

sum_b = {}
for i in period:
    for s in range(scenario_num):
        sum_b[i, s] = 0
        for j in range(B):
            sum_b[i, s] += f_boiler[i, j, s]

f_SThs = dictSliceSum(f_ST, 0, 6, scenario_num)
f_STms = dictSliceSum(f_ST, 6, 12, scenario_num)
f_STls = dictSliceSum(f_ST, 2, 12, scenario_num)

# sum_shc_ls = dictSliceSum_1(shc_ls, 0, 4)
# sum_tsk_ls = dictSliceSum_1(tsk_ls, 0, 4)

tsk_ls_sum = dictSliceSum_1(tsk_ls, 0, scenario_num)

Q_SHC = {}
for s in range(scenario_num):
    Q_SHC[s] = scenarios[s][0]/Time_day * S_SHC  # 平均每小时收集的能量

# ------------------------------------------------- 定义目标函数 ---------------------------------------------------------
# 一年的运行时间
# SHC 1/m2
GWP_SHC = (GWP_CO2 * SHC_CO2 + GWP_CO * SHC_CO + GWP_CH4 * SHC_CH4 + GWP_N2O * SHC_N2O) * S_SHC

# WT 1/KWH
WP_energy = 0  # 风机发电
for s in range(scenario_num):
    WP_energy += prob[s] * N_WT * scenarios[s][1] * 24 * 365
GWP_WT = (GWP_CO2 * WT_CO2 + GWP_CO * WT_CO + GWP_CH4 * WT_CH4 + GWP_N2O * WT_N2O) * WP_energy

# TSK 600/L
# size_TSK = math.ceil(S_SHC / 15)
GWP_TSK = z * (GWP_CO2 * TSK_CO2 + GWP_CO * TSK_CO + GWP_CH4 * TSK_CH4 + GWP_N2O * TSK_N2O) * size_TSK

# electric 1/KWH
import_ele = 0  # 买入电力
for s in range(scenario_num):
    import_ele += prob[s] * P_e_imp[s] * 24 * 365
GWP_e = (GWP_CO2 * e_CO2 + GWP_CO * e_CO + GWP_CH4 * e_CH4 + GWP_N2O * e_N2O) * import_ele

# water 1/kg
water_lv = 0  # 用水量
for s in range(scenario_num):
    water_lv += prob[s] * (sum_lv['daytime', s] * Time_day + sum_lv['nighttime', s] * Time_night) * 1000 * 365
GWP_water = (GWP_CO2 * water_CO2 + GWP_CO * water_CO + GWP_CH4 * water_CH4 + GWP_N2O * water_N2O) * water_lv

# fuel 1/kg
fuel_year = 0  # 年燃料消耗
for s in range(scenario_num):
    fuel_year += prob[s] * (sum_fuel['daytime', s] * Time_day + sum_fuel['nighttime', s] * Time_night) * 1000 * 365
GWP_fuel = (GWP_CO2 * fuel_CO2 + GWP_CO * fuel_CO + GWP_CH4 * fuel_CH4 + GWP_N2O * fuel_N2O) * fuel_year

GWP_back = GWP_SHC + GWP_WT + GWP_TSK + GWP_e + GWP_water + GWP_fuel
GWP_real = 3.667 * 0.75 * fuel_year * GWP_CO2
GWP_100 = (GWP_back + GWP_real)/1000  # CO2 /ton


# 年化（投资成本 + 维护成本）
Size = N_WT * W_R  # 安装系数
# cost1 = (inv_WT * C_inv + maint_WT) * Size + (inv_SHC * S_SHC + z * inv_TSK * rat * S_SHC) * (1 + maint_all)
cost1 = C_inv * (inv_WT * Size + inv_SHC * S_SHC + z * inv_TSK * volume_TSK) * (1 + maint_all)

# 年运行成本
TIME_Y = 365

cost2 = 0
for s in range(scenario_num):
    cost2 += prob[s] * ((P_FUEL * sum_fuel['daytime', s] + P_WATER * sum_lv['daytime', s] + P_E * P_e_imp[s]) * Time_day +
                        (P_FUEL * sum_fuel['nighttime', s] + P_WATER * sum_lv['nighttime', s] + P_E * P_e_imp[s]) * Time_night) * TIME_Y

cost3 = 0
for s in range(scenario_num):
    cost3 += prob[s] * (((G_FUEL * 1000 * sum_fuel['daytime', s] + G_E * P_e_imp[s]) * Time_day * TIME_Y / 1000 * tax) +
                        (G_FUEL * 1000 * sum_fuel['nighttime',s] + G_E * P_e_imp[s]) * Time_night * TIME_Y / 1000 * tax)
emission = cost3 / tax


obj = cost1 + cost2 + cost3
# obj = GWP_100
epsilon = 2758570.84210526
m.setObjective(obj, GRB.MINIMIZE)

# ------------------------------------------------ 约束设置 --------------------------------------------------------------
for s in range(scenario_num):
    m.addConstr(Q_SHC[s] >= steam_ene[s] + tsk_ene[s], name='energyAllocation')

# TSK 体积
m.addConstr(S_SHC <= size_TSK * 15, name='TSK_size1')
m.addConstr(S_SHC >= size_TSK * 15 - 15, name='TSK_size2')

# m.addConstr(S_SHC >= big_M * z)
m.addConstr(tsk_ls_sum <= big_M * z, name='z_TSK')

# epsilon constraint method
m.addConstr(GWP_100 <= epsilon)

# daytime operation
for i in period:
    for j in range(B):
        for s in range(scenario_num):
            m.addConstr((a_BOILER[j] * F_MAX_B[j] + (b_BOILER[j] + 1) * f_boiler[i, j, s]) * (H_SS - H_FW) ==
                        Q_FUEL * f_fuel[i, j, s], name='boilerModel')

for i in period:
    for s in range(scenario_num):
        m.addConstr(sum_b[i, s] >= f_in[i, 0, s] + f_in[i, 1, s] + f_in[i, 2, s] + f_lv_in[i, 0, s], name='SS-balance')
        m.addConstr(f_ext[i, 0, s] + f_ext[i, 1, s] + C_LV[0] * f_lv_in[i, 0, s] >=
                    DEMAND_SH[0] + f_in[i, 3, s] + f_lv_in[i, 1, s] + f_SThs[s], name='HS-balance')
        m.addConstr(f_ext[i, 2, s] + f_ext[i, 3, s] + f_ST[0, s] + f_ST[1, s] + C_LV[1] * f_lv_in[i, 1, s] >=
                    DEMAND_SH[1] + f_lv_in[i, 2, s] + f_STms[s], name='MS-balance')

# daytime
for s in range(scenario_num):
    m.addConstr(f_STls[s] + C_LV[2] * f_lv_in['daytime', 2, s] + shc_ls[s] >= DEMAND_SH[2], name='LS-balance-daytime')
# nighttime
for s in range(scenario_num):
    m.addConstr(f_STls[s] + C_LV[2] * f_lv_in['nighttime', 2, s] + tsk_ls[s] >= DEMAND_SH[2], name='LS-balance-nighttime')

for i in period:
    for j in range(S):
        for s in range(scenario_num):
            m.addConstr(f_in[i, j, s] - f_ext[i, j, s] <= F_MAX_EXH[j], name='exhaustSTflowUpper')
            m.addConstr(f_in[i, j, s] - f_ext[i, j, s] >= F_MIN_EXH[j], name='exhaustSTflowLower')
            m.addConstr(f_in[i, j, s] <= F_MAX_IN[j], name='inletSTflowUpper')
            m.addConstr(f_in[i, j, s] >= F_MIN_IN[j], name='inletSTflowLower')
            m.addConstr(f_ext[i, j, s] <= F_MAX_EXT[j], name='extractSTflowUpper')
            m.addConstr(f_ext[i, j, s] >= F_MIN_EXT[j], name='extractSTflowLower')

for i in period:
    for j in range(LV):
        for s in range(scenario_num):
            m.addConstr(f_lv_in[i, j, s] <= LV_MAX[j], name='inletLVflowUpper')

for i in period:
    for j in range(B):
        for s in range(scenario_num):
            m.addConstr(f_boiler[i, j, s] <= F_MAX_B[j], name='boilerSteamFlowUpper')
            # m.addConstr(f_boiler[i, j, s] >= F_MIN_B[j], name='boilerSteamFlowLower')

# SHC & TSK
for s in range(scenario_num):
    m.addConstr(steam_ene[s] == shc_ls[s] * (Cp_w * (T_sat - T_in) + Cp_sat * (T_LS - T_sat) + r_w),
                name='LS-generation-SHC')
    m.addConstr(tsk_loss[s] == tsk_ene[s] * Time_day - Loss_TSK * S_TSK * (T_s - T_a) * Time_sto, name='TSK-lossModel')
    m.addConstr(tsk_re[s] == max_(tsk_loss[s], constant=0), name='actuallyRemainEnergy')
    m.addConstr(tsk_re[s] / Time_night == tsk_ls[s] * (Cp_w * (T_sat - T_in) + Cp_sat * (T_LS - T_sat) + r_w),
                name='LS-generation-TSK')
    m.addConstr(shc_ls[s] <= DEMAND_SH[2], name='shc_ls_upper')
    m.addConstr(tsk_ls[s] <= DEMAND_SH[2], name='tsk_ls_upper')

# WT
for s in range(scenario_num):
    m.addConstr(N_WT * scenarios[s][1] + P_e_imp[s] >= sum_M[s], name='electricBalance')

# m.computeIIS()
# m.write('so_model_4.ilp')
m.optimize()

# tsk_rio = {}
# for i in range(scenario_num):
#     tsk_rio[i] = tsk_loss[i]/(tsk_ene[i].x * 12)

for s in range(scenario_num):
    print(' ------  scenario   ', s, '  ------- ')
    for i in period:
        for j in range(B):
            print(f_fuel[i, j, s].varName, ' = ', f_fuel[i, j, s].x)

    for i in period:
        for j in range(B):
            print(f_boiler[i, j, s].varName, ' = ', f_boiler[i, j, s].x)

    for i in period:
        for j in range(S):
            print(f_ext[i, j, s].varName, ' = ', f_ext[i, j, s].x)

    # for i in period:
    #     for j in range(S):
    #         print(f_in[i, j, s].varName, ' = ', f_in[i, j, s].x)
    # print('\n\n')

    for i in period:
        for j in range(LV):
            print(f_lv_in[i, j, s].varName, ' = ', f_lv_in[i, j, s].x)

    print(P_e_imp[s].varName, ' = ', P_e_imp[s].x)
    print(steam_ene[s].varName, ' = ', steam_ene[s].x)
    print(tsk_ene[s].varName, ' = ', tsk_ene[s].x)
    print(tsk_re[s].varName, ' = ', tsk_re[s].x)
    print(tsk_loss[s].varName, ' = ', tsk_loss[s].x)
    print(shc_ls[s].varName, ' = ', round(shc_ls[s].x, 2))
    print(tsk_ls[s].varName, ' = ', round(tsk_ls[s].x, 2))
    for j in range(T):
        print(y[j, s].varName, ' = ', y[j, s].x)
    print('\n\n')



print(N_WT.varName, ' = ', N_WT.x)
print(S_SHC.varName, ' = ', S_SHC.x)
print(z.varName, ' = ', z.x)
print('volume_TSK =', round(volume_TSK.getValue()))

# print('\n\n')
# for s in range(scenario_num):
#     print(tsk_ls[s].varName, ' = ', round(tsk_ls[s].x, 2))
# for s in range(scenario_num):
#     print(shc_ls[s].varName, ' = ', round(shc_ls[s].x, 2))
# for k in range(2):
#     # print(z[k].varName, '=', round(z[k].x, 2))
#     print(z[k].varName, '=', z[k].x)
print('\n成本分析')
print('Obj= %.3f' % m.objVal)
print('cost1 =', round(cost1.getValue()))
print('cost2 =', round(cost2.getValue()))
print('cost3 =', round(cost3.getValue()))
print('投资系数 =', round(C_inv, 4))
# print('emission =', round(emission.getValue()))
print('GWP_100 =', round(GWP_100.getValue()))
print('背景过程GWP =', round(GWP_back.getValue()))
print('实景过程GWP =', round(GWP_real.getValue()))
print('GWP_SHC =', round(GWP_SHC.getValue()))
print('GWP_WT =', round(GWP_WT.getValue()))
print('GWP_TSK =', round(GWP_TSK.getValue()))
print('GWP_e =', round(GWP_e.getValue()))
print('GWP_water =', round(GWP_water.getValue()))
print('GWP_fuel =', round(GWP_fuel.getValue()))
print('fuel_year =', round(fuel_year.getValue()))

# for i in range(scenario_num):
#     print(tsk_rio[i].getValue(), end='    ')

