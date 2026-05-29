from __future__ import annotations

from typing import Any, Dict


PARAM_KEY_MAP = {
    "PV/T_coverage_ratio": "rho_pvt_roof",
    "PV/T_efficiency": "pvt_efficiency",
    "ElectricityPrice": "p_elec",
}


def _map_params(params: Dict[str, Any]) -> Dict[str, Any]:
    mapped = dict(params)
    for src, dst in PARAM_KEY_MAP.items():
        if src in params and dst not in mapped:
            mapped[dst] = params[src]
    return mapped


def carbon_econ(args: Dict[str, Any]) -> Dict[str, Any]:
    geometry_vars = args.get("geometry_vars", {})
    thermal_params = _map_params(args.get("thermal_params", {}))
    scenario = dict(args.get("scenario", {}))

    gfa = float(geometry_vars.get("GFA", 0.0) or 0.0)
    a_roof = float(geometry_vars.get("A_roof", 0.0) or 0.0)
    ef_grid = float(scenario.get("EF_grid", 0.5) or 0.5)
    ef_heat = float(scenario.get("EF_heat", 0.3) or 0.3)
    # G_annual: kWh/m²/year (e.g. 1500 for sunny); PV output in kWh/year
    g_annual = float(scenario.get("G_annual", 1500) or 1500)
    if "p_elec" not in scenario and "p_elec" in thermal_params:
        scenario["p_elec"] = thermal_params.get("p_elec")

    p_elec = float(scenario.get("p_elec", 0.8) or 0.8)
    p_carbon = float(scenario.get("p_carbon", 50) or 50)

    rho_pvt_roof = float(thermal_params.get("rho_pvt_roof", 0.6) or 0.6)
    pvt_eff = float(thermal_params.get("pvt_efficiency", 0.2) or 0.2)
    cop_hp = float(thermal_params.get("COP_hp", 3.2) or 3.2)

    # pv_energy [kWh/year] = A_roof [m²] * coverage * efficiency * G_annual [kWh/m²]
    pv_energy = a_roof * rho_pvt_roof * pvt_eff * g_annual
    grid_energy = max(0.0, gfa * 12.0 - pv_energy)
    heat_energy = max(0.0, gfa * 6.0 / max(cop_hp, 0.1))

    # 方案 A（单一计入）：PV 减排已体现在 E_grid 降低（grid_energy = max(0, gfa*12 - pv_energy)），
    # 不再单独减 E_PV·k_PV，避免重复计入。deltaC = 电网排放 + 供热排放（单位 kgCO₂e/年）。
    delta_c = grid_energy * ef_grid + heat_energy * ef_heat
    npv = pv_energy * p_elec * 20.0 - delta_c * p_carbon
    land_eff = (gfa / max(1.0, 10000.0))

    return {
        "deltaC": round(delta_c, 2),
        "NPV": round(npv, 2),
        "land_eff": round(land_eff, 3),
        "violations": [],
    }
