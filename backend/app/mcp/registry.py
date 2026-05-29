from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict


@dataclass
class ToolDefinition:
    name: str
    handler: Callable[[Dict[str, Any]], Dict[str, Any]]
    description: str


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: Dict[str, ToolDefinition] = {}

    def register(self, name: str, handler: Callable[[Dict[str, Any]], Dict[str, Any]], description: str) -> None:
        self._tools[name] = ToolDefinition(name=name, handler=handler, description=description)

    def call(self, name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        if name not in self._tools:
            raise ValueError(f"Unknown MCP tool: {name}")
        return self._tools[name].handler(args)


_registry: ToolRegistry | None = None


def default_registry() -> ToolRegistry:
    global _registry
    if _registry is not None:
        return _registry

    from .tools.rhino import select_curves
    from .tools.grasshopper import run_definition
    from .tools.geometry import derive_vars
    from .tools.eval import carbon_econ
    from .tools.optimize import nsga3

    registry = ToolRegistry()
    registry.register("rhino.select_curves", select_curves, "Select curves in Rhino UI or mock ids.")
    registry.register("gh.run_definition", run_definition, "Run Grasshopper definition via compute or stub.")
    registry.register("geometry.derive_vars", derive_vars, "Derive geometry metrics from Brep ids.")
    registry.register("eval.carbon_econ", carbon_econ, "Evaluate carbon and economic metrics.")
    registry.register("optimize.nsga3", nsga3, "Run multi-objective optimization (stub sampler).")

    _registry = registry
    return registry
