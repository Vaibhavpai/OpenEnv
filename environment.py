"""
environment.py — Static data + SupplyChainEnv skeleton.
OpenEnv-compliant Supply Chain Inventory Rebalancer.

Dev 2 fills:  step(), _compute_reward()
Dev 3 fills:  grade_task_1(), grade_task_2(), grade_task_3()
"""

from __future__ import annotations

import copy
import random
from typing import Any

from models import (
    Action,
    DemandForecast,
    IncomingShipment,
    Observation,
    StepResult,
    Transfer,
    WarehouseState,
)

# ---------------------------------------------------------------------------
# Static topology constants
# ---------------------------------------------------------------------------

NODES: list[str] = ["east", "central", "west", "supplier_1", "supplier_2"]
WAREHOUSES: list[str] = ["east", "central", "west"]
SKUS: list[str] = ["SKU_A", "SKU_B", "SKU_C", "SKU_D", "SKU_E"]

SHIPPING_COSTS: dict[str, dict[str, float]] = {
    "east":       {"central": 2.0, "west": 3.5},
    "central":    {"east": 2.0,    "west": 1.5},
    "west":       {"east": 3.5,    "central": 1.5},
    "supplier_1": {"east": 5.0,    "central": 5.0, "west": 5.0},
    "supplier_2": {"east": 6.0,    "central": 6.0, "west": 6.0},
}

TRANSIT_TIMES: dict[str, dict[str, int]] = {
    "east":       {"central": 1, "west": 2},
    "central":    {"east": 1,    "west": 1},
    "west":       {"east": 2,    "central": 1},
    "supplier_1": {"east": 2,    "central": 2, "west": 2},
    "supplier_2": {"east": 2,    "central": 2, "west": 2},
}

HOLDING_COSTS: dict[str, float] = {
    "east":    0.10,
    "central": 0.08,
    "west":    0.10,
}

# ---------------------------------------------------------------------------
# Task catalogue
# ---------------------------------------------------------------------------

_TASK_CATALOGUE: dict[int, dict[str, Any]] = {
    1: {
        "inventory": {
            "east":    {"SKU_A": 200, "SKU_B": 150, "SKU_C": 100, "SKU_D": 80,  "SKU_E": 60},
            "central": {"SKU_A": 120, "SKU_B": 200, "SKU_C": 180, "SKU_D": 100, "SKU_E": 90},
            "west":    {"SKU_A": 80,  "SKU_B": 60,  "SKU_C": 140, "SKU_D": 200, "SKU_E": 110},
        },
        "demand_pattern": {
            "east":    {"SKU_A": 30, "SKU_B": 20, "SKU_C": 10, "SKU_D": 5,  "SKU_E": 8},
            "central": {"SKU_A": 15, "SKU_B": 25, "SKU_C": 20, "SKU_D": 12, "SKU_E": 10},
            "west":    {"SKU_A": 10, "SKU_B": 8,  "SKU_C": 18, "SKU_D": 25, "SKU_E": 15},
        },
        "horizon": 30,
        "alerts": [],
    },
    2: {
        "inventory": {
            "east":    {"SKU_A": 40,  "SKU_B": 30,  "SKU_C": 20,  "SKU_D": 15,  "SKU_E": 10},
            "central": {"SKU_A": 300, "SKU_B": 250, "SKU_C": 200, "SKU_D": 150, "SKU_E": 120},
            "west":    {"SKU_A": 180, "SKU_B": 160, "SKU_C": 140, "SKU_D": 130, "SKU_E": 100},
        },
        "demand_pattern": {
            "east":    {"SKU_A": 40, "SKU_B": 30, "SKU_C": 15, "SKU_D": 8,  "SKU_E": 12},
            "central": {"SKU_A": 10, "SKU_B": 15, "SKU_C": 10, "SKU_D": 8,  "SKU_E": 6},
            "west":    {"SKU_A": 12, "SKU_B": 10, "SKU_C": 20, "SKU_D": 30, "SKU_E": 18},
        },
        "horizon": 30,
        "alerts": ["supplier_1 disrupted — no inbound orders until day 7"],
    },
    3: {
        "inventory": {
            "east":    {"SKU_A": 150, "SKU_B": 150, "SKU_C": 150, "SKU_D": 150, "SKU_E": 150},
            "central": {"SKU_A": 150, "SKU_B": 150, "SKU_C": 150, "SKU_D": 150, "SKU_E": 150},
            "west":    {"SKU_A": 150, "SKU_B": 150, "SKU_C": 150, "SKU_D": 150, "SKU_E": 150},
        },
        "demand_pattern": {
            "east":    {"SKU_A": 25, "SKU_B": 25, "SKU_C": 25, "SKU_D": 25, "SKU_E": 25},
            "central": {"SKU_A": 25, "SKU_B": 25, "SKU_C": 25, "SKU_D": 25, "SKU_E": 25},
            "west":    {"SKU_A": 25, "SKU_B": 25, "SKU_C": 25, "SKU_D": 25, "SKU_E": 25},
        },
        "horizon": 45,
        "alerts": [],
    },
}

_FORECAST_HORIZON: int = 3


# ---------------------------------------------------------------------------
# Environment
# ---------------------------------------------------------------------------

class SupplyChainEnv:
    """
    Skeleton environment.  Dev 2 implements step(); Dev 3 implements graders.

    _internal_state keys — see docs/state_contract.md for full contract.
    """

    def __init__(self, task_id: int = 1, seed: int = 42) -> None:
        if task_id not in _TASK_CATALOGUE:
            raise ValueError(
                f"Unknown task_id={task_id}. Available: {sorted(_TASK_CATALOGUE)}"
            )
        self._task_id = task_id
        self._seed = seed

        # Declare ALL keys up-front so the contract is visible before reset()
        self._internal_state: dict[str, Any] = {
            "day":              None,   # int
            "inventory":        None,   # dict[warehouse_id, dict[sku, int]]
            "in_transit":       None,   # list[dict]
            "demand_log":       None,   # list[dict]
            "cost_accumulator": None,   # dict[str, float]
            "alerts":           None,   # list[str]
            "horizon":          None,   # int
            "rng":              None,   # random.Random
            "demand_pattern":   None,   # dict[warehouse_id, dict[sku, int]]
        }

        self.reset()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def reset(self) -> Observation:
        """Wipe all state, load task-specific initial conditions, return fresh Observation."""
        task = _TASK_CATALOGUE[self._task_id]
        self._internal_state = {
            "day":              0,
            "inventory":        copy.deepcopy(task["inventory"]),
            "in_transit":       [],
            "demand_log":       [],
            "cost_accumulator": {"holding": 0.0, "shipping": 0.0, "unfulfilled": 0.0},
            "alerts":           list(task["alerts"]),
            "horizon":          task["horizon"],
            "rng":              random.Random(self._seed),
            "demand_pattern":   copy.deepcopy(task["demand_pattern"]),
        }
        return self._get_observation()

    def state(self) -> Observation:
        """Return current Observation without mutating any state."""
        return self._get_observation()

    def step(self, action: Action) -> StepResult:
        """Execute one action.  Implemented by Dev 2."""
        raise NotImplementedError("step() is Dev 2's responsibility")

    # ------------------------------------------------------------------
    # Grader stubs  (Dev 3)
    # ------------------------------------------------------------------

    def grade_task_1(self) -> dict[str, Any]:
        """Grade an episode run on task_id=1.  Implemented by Dev 3."""
        raise NotImplementedError("grade_task_1() is Dev 3's responsibility")

    def grade_task_2(self) -> dict[str, Any]:
        """Grade an episode run on task_id=2.  Implemented by Dev 3."""
        raise NotImplementedError("grade_task_2() is Dev 3's responsibility")

    def grade_task_3(self) -> dict[str, Any]:
        """Grade an episode run on task_id=3.  Implemented by Dev 3."""
        raise NotImplementedError("grade_task_3() is Dev 3's responsibility")

    # ------------------------------------------------------------------
    # Internal builders
    # ------------------------------------------------------------------

    def _get_observation(self) -> Observation:
        """Construct an Observation from _internal_state (read-only)."""
        s = self._internal_state
        day: int = s["day"]

        warehouse_states: list[WarehouseState] = []
        for wh_id in WAREHOUSES:
            incoming = [
                IncomingShipment(
                    source_node=t["source_node"],
                    sku=t["sku"],
                    quantity=t["quantity"],
                    arrives_on_day=t["arrives_on_day"],
                )
                for t in s["in_transit"]
                if t["destination_node"] == wh_id
            ]
            warehouse_states.append(
                WarehouseState(
                    warehouse_id=wh_id,
                    current_inventory=dict(s["inventory"][wh_id]),
                    incoming_shipments=incoming,
                )
            )

        forecast: list[DemandForecast] = []
        for offset in range(1, _FORECAST_HORIZON + 1):
            fday = day + offset
            for wh_id in WAREHOUSES:
                pattern = s["demand_pattern"][wh_id]
                for sku in SKUS:
                    base_qty = pattern.get(sku, 0)
                    # Deterministic ±20 % jitter — hash-based so state() never mutates rng
                    jitter = 1.0 + 0.2 * (((hash((fday, wh_id, sku)) % 100) - 50) / 100.0)
                    forecast.append(
                        DemandForecast(
                            warehouse_id=wh_id,
                            sku=sku,
                            day=fday,
                            quantity=max(0, round(base_qty * jitter)),
                        )
                    )

        return Observation(
            current_day=day,
            warehouses=warehouse_states,
            shipping_rates=copy.deepcopy(SHIPPING_COSTS),
            transit_times=copy.deepcopy(TRANSIT_TIMES),
            demand_forecast=forecast,
            active_alerts=list(s["alerts"]),
        )

    def _validate_action(self, action: Action) -> list[str]:
        """
        Validate an Action against current inventory.
        Returns a list of human-readable violation strings.
        Empty list → action is fully valid.
        """
        violations: list[str] = []
        s = self._internal_state
        committed: dict[tuple[str, str], int] = {}

        for idx, t in enumerate(action.transfers):
            label = (
                f"Transfer[{idx}] "
                f"({t.source_node}→{t.destination_node} {t.sku} ×{t.quantity})"
            )

            if t.source_node not in NODES:
                violations.append(f"{label}: unknown source_node '{t.source_node}'")
                continue
            if t.destination_node not in NODES:
                violations.append(f"{label}: unknown destination_node '{t.destination_node}'")
                continue
            if t.source_node == t.destination_node:
                violations.append(f"{label}: source and destination are the same node")
                continue
            if t.sku not in SKUS:
                violations.append(f"{label}: unknown SKU '{t.sku}'")
                continue
            if t.quantity <= 0:
                violations.append(f"{label}: quantity must be > 0, got {t.quantity}")
                continue
            if t.source_node not in WAREHOUSES:
                violations.append(
                    f"{label}: source_node '{t.source_node}' is not a warehouse"
                )
                continue
            if t.destination_node not in TRANSIT_TIMES.get(t.source_node, {}):
                violations.append(
                    f"{label}: no route from '{t.source_node}' to '{t.destination_node}'"
                )
                continue

            key = (t.source_node, t.sku)
            committed[key] = committed.get(key, 0) + t.quantity
            available = s["inventory"][t.source_node].get(t.sku, 0)
            if committed[key] > available:
                violations.append(
                    f"Insufficient {t.sku} at {t.source_node}: "
                    f"need {committed[key]} (cumulative), have {available}"
                )

        return violations