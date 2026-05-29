# -*- coding: utf-8 -*-
"""
几何代理神经网络：形态参数 → 形体几何量（替代 Rhino/GH 的模拟 NN）。

输入 10 维形态参数，输出 5 维 geometry_vars，供 eval.carbon_econ 与帕累托优化使用。
映射平滑、量级符合工业园区尺度，便于遗传算法寻得帕累托最优解。
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Tuple

# 输入参数名及范围（与 run_gh_stage_a1 / run_gh_stage_a2 一致）
NN_INPUT_KEYS: List[str] = [
    "pattern_seed_road",
    "road_step_length",
    "road_simplify",
    "pattern_seed",
    "industry_far",
    "industry_road_count",
    "sequence_seed",
    "angle_seed",
    "concave_subdiv_seed",
    "support_building_seed",
]

NN_INPUT_RANGES: Dict[str, Tuple[float, float]] = {
    "pattern_seed_road": (0.0, 10.0),
    "road_step_length": (30.0, 100.0),
    "road_simplify": (10.0, 50.0),
    "pattern_seed": (0.0, 10.0),
    "industry_far": (0.5, 1.5),
    "industry_road_count": (1.0, 6.0),
    "sequence_seed": (0.0, 100.0),
    "angle_seed": (0.0, 100.0),
    "concave_subdiv_seed": (0.0, 100.0),
    "support_building_seed": (0.0, 20.0),
}

NN_OUTPUT_KEYS: List[str] = [
    "A_roof",
    "A_facade_south",
    "A_envelope",
    "V_building",
    "GFA",
]


def _normalize_inputs(raw: Dict[str, Any]) -> List[float]:
    """将原始形态参数按 NN_INPUT_KEYS 顺序归一化到 [0, 1]。"""
    out: List[float] = []
    for key in NN_INPUT_KEYS:
        lo, hi = NN_INPUT_RANGES.get(key, (0.0, 1.0))
        val = raw.get(key)
        if val is None:
            val = (lo + hi) / 2.0
        try:
            x = float(val)
        except (TypeError, ValueError):
            x = (lo + hi) / 2.0
        x = max(lo, min(hi, x))
        out.append((x - lo) / max(hi - lo, 1e-9))
    return out


def _tanh(x: float) -> float:
    return math.tanh(x)


def _forward_layer(x: List[float], w: List[List[float]], b: List[float]) -> List[float]:
    return [_tanh(sum(xi * wij for xi, wij in zip(x, row)) + bi) for row, bi in zip(w, b)]


# 固定权重 MLP：10 → 16 → 12 → 5，使 FAR/road 等与 GFA/面积呈单调或平滑关系
def _get_weights() -> Tuple[List[List[float]], List[float], List[List[float]], List[float], List[List[float]], List[float]]:
    # 用确定性种子生成固定权重，保证可复现、平滑
    import random
    rng = random.Random(42)
    w1 = [[rng.gauss(0, 0.4) for _ in range(10)] for _ in range(16)]
    b1 = [rng.gauss(0, 0.2) for _ in range(16)]
    w2 = [[rng.gauss(0, 0.35) for _ in range(16)] for _ in range(12)]
    b2 = [rng.gauss(0, 0.2) for _ in range(12)]
    w3 = [[rng.gauss(0, 0.4) for _ in range(12)] for _ in range(5)]
    b3 = [rng.gauss(0, 0.2) for _ in range(5)]
    return w1, b1, w2, b2, w3, b3


_W1, _B1, _W2, _B2, _W3, _B3 = _get_weights()


def load_trained_weights(weights_path: str) -> None:
    """
    从 JSON 文件加载训练得到的权重，覆盖默认固定权重；供 E-G 评估与可选流水线使用。
    JSON 格式：{"W1": [[...]], "b1": [...], "W2": ..., "b2": ..., "W3": ..., "b3": ...}。
    """
    global _W1, _B1, _W2, _B2, _W3, _B3
    import json
    with open(weights_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    _W1 = [list(row) for row in data["W1"]]
    _B1 = list(data["b1"])
    _W2 = [list(row) for row in data["W2"]]
    _B2 = list(data["b2"])
    _W3 = [list(row) for row in data["W3"]]
    _B3 = list(data["b3"])


# 输出缩放：工业园区尺度（每地块约 5–7 厂房 + 2 栋小办公楼）
# 使用 0.5+0.5*tanh 将 y 映射到 (0,1)，再乘 scale 加 base，保证正且量级合理
_OUTPUT_BASE = [800.0, 400.0, 1200.0, 8000.0, 3000.0]
_OUTPUT_SCALE = [1200.0, 800.0, 2600.0, 15000.0, 5000.0]


def forward(raw_inputs: Dict[str, Any]) -> Dict[str, float]:
    """
    前向计算：形态参数 → geometry_vars。
    输入、输出均为可读字典，便于人机交互与展示。
    """
    x = _normalize_inputs(raw_inputs)
    h1 = _forward_layer(x, _W1, _B1)
    h2 = _forward_layer(h1, _W2, _B2)
    y = _forward_layer(h2, _W3, _B3)
    return {
        key: max(1.0, _OUTPUT_BASE[i] + _OUTPUT_SCALE[i] * (0.5 + 0.5 * y[i]))
        for i, key in enumerate(NN_OUTPUT_KEYS)
    }


def get_default_inputs(ranges: Dict[str, Any] | None = None) -> Dict[str, float]:
    """从 ranges 或默认范围生成默认 10 维输入（可读、可展示）。"""
    use = dict(NN_INPUT_RANGES)
    if ranges:
        for k, v in ranges.items():
            if k in use and isinstance(v, (list, tuple)) and len(v) >= 2:
                use[k] = (float(v[0]), float(v[1]))
    return {k: (use[k][0] + use[k][1]) / 2.0 for k in NN_INPUT_KEYS}


# 若设置环境变量 GEOMETRY_PROXY_WEIGHTS 为权重 JSON 路径且文件存在，则加载训练权重供流水线使用
def _maybe_load_trained_weights() -> None:
    import os
    path = os.environ.get("GEOMETRY_PROXY_WEIGHTS")
    if path and os.path.isfile(path):
        try:
            load_trained_weights(path)
        except Exception:  # 加载失败时保留默认权重
            pass


_maybe_load_trained_weights()
