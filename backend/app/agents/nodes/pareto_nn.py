# -*- coding: utf-8 -*-
"""
基于几何代理 NN 的帕累托优化：遗传算法在形态参数空间搜索，用 NN 得到几何量再经 carbon_econ 得到目标，
寻得帕累托最优解；输入/输出可读可展示。
"""

from __future__ import annotations

import random
from typing import Any, Callable, Dict, List, Tuple

from .geometry_proxy_nn import NN_INPUT_KEYS, NN_INPUT_RANGES, forward


def _dominates(a: List[float], b: List[float], minimize: List[bool]) -> bool:
    """True if a 帕累托支配 b（目标顺序：deltaC 最小化, NPV 最大化, land_eff 最大化）。"""
    better = 0
    for i, (va, vb) in enumerate(zip(a, b)):
        if minimize[i]:
            if va < vb:
                better += 1
            elif va > vb:
                return False
        else:
            if va > vb:
                better += 1
            elif va < vb:
                return False
    return better > 0


def _is_non_dominated(candidate: List[float], population: List[List[float]], minimize: List[bool]) -> bool:
    for other in population:
        if other == candidate:
            continue
        if _dominates(other, candidate, minimize):
            return False
    return True


def _eval_candidate(
    vars_dict: Dict[str, float],
    thermal_params: Dict[str, Any],
    scenario: Dict[str, Any],
    carbon_econ_fn: Callable[[Dict[str, Any]], Dict[str, Any]],
) -> Tuple[float, float, float]:
    geom = forward(vars_dict)
    result = carbon_econ_fn({
        "geometry_vars": geom,
        "thermal_params": thermal_params,
        "scenario": scenario,
    })
    return (
        float(result.get("deltaC", 0)),
        float(result.get("NPV", 0)),
        float(result.get("land_eff", 0)),
    )


def _clip_to_bounds(vars_dict: Dict[str, float], bounds: Dict[str, Any]) -> Dict[str, float]:
    out = dict(vars_dict)
    for key in list(out.keys()):
        b = bounds.get(key)
        if isinstance(b, (list, tuple)) and len(b) >= 2:
            lo, hi = float(b[0]), float(b[1])
            out[key] = max(lo, min(hi, out[key]))
        elif key in NN_INPUT_RANGES:
            lo, hi = NN_INPUT_RANGES[key]
            out[key] = max(lo, min(hi, out[key]))
    return out


def run_pareto_nn(
    bounds: Dict[str, Any],
    thermal_params: Dict[str, Any],
    scenario: Dict[str, Any],
    carbon_econ_fn: Callable[[Dict[str, Any]], Dict[str, Any]],
    population: int = 60,
    generations: int = 200,
    seed: int = 0,
) -> Dict[str, Any]:
    """
    在形态参数空间上运行遗传算法，用 NN + carbon_econ 评估，返回帕累托前沿。
    返回格式与 optimize.nsga3 一致：pareto_solutions, objectives。
    """
    rng = random.Random(seed)
    minimize = [True, False, False]  # min_deltaC, max_NPV, max_land_eff

    def random_individual() -> Dict[str, float]:
        ind = {}
        for key in NN_INPUT_KEYS:
            b = bounds.get(key)
            if isinstance(b, (list, tuple)) and len(b) >= 2:
                lo, hi = float(b[0]), float(b[1])
            else:
                lo, hi = NN_INPUT_RANGES.get(key, (0.0, 1.0))
            ind[key] = rng.uniform(lo, hi)
        return ind

    pop: List[Dict[str, float]] = [random_individual() for _ in range(population)]
    all_solutions: List[Dict[str, Any]] = []

    for gen in range(generations):
        objectives: List[List[float]] = []
        for ind in pop:
            d, n, l = _eval_candidate(ind, thermal_params, scenario, carbon_econ_fn)
            objectives.append([d, n, l])
            all_solutions.append({
                "vars": _clip_to_bounds(ind, bounds),
                "metrics": {"deltaC": d, "NPV": n, "land_eff": l},
            })

        front: List[int] = [i for i in range(len(pop)) if _is_non_dominated(objectives[i], objectives, minimize)]
        if not front:
            front = list(range(len(pop)))

        if gen + 1 >= generations:
            break

        new_pop: List[Dict[str, float]] = []
        for _ in range(population):
            if front and rng.random() < 0.7:
                i, j = rng.choice(front), rng.choice(front)
                child = {}
                for key in NN_INPUT_KEYS:
                    child[key] = pop[i][key] if rng.random() < 0.5 else pop[j][key]
                    if rng.random() < 0.15:
                        b = bounds.get(key)
                        if isinstance(b, (list, tuple)) and len(b) >= 2:
                            lo, hi = float(b[0]), float(b[1])
                        else:
                            lo, hi = NN_INPUT_RANGES.get(key, (0.0, 1.0))
                        child[key] = rng.uniform(lo, hi)
                new_pop.append(_clip_to_bounds(child, bounds))
            else:
                new_pop.append(random_individual())
        pop = new_pop

    pareto_indices = [i for i in range(len(pop)) if _is_non_dominated(objectives[i], objectives, minimize)]
    if not pareto_indices:
        pareto_indices = list(range(min(20, len(pop))))
    pareto_solutions = [
        {"vars": pop[i], "metrics": {"deltaC": objectives[i][0], "NPV": objectives[i][1], "land_eff": objectives[i][2]}}
        for i in pareto_indices
    ]

    return {
        "pareto_solutions": pareto_solutions,
        "objectives": ["min_deltaC", "max_NPV", "max_land_eff"],
        "population": population,
        "generations": generations,
    }
