"""
models.py — Pydantic v2 schemas for Supply Chain Inventory Rebalancer RL Environment.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Shipment / Inventory
# ---------------------------------------------------------------------------

class IncomingShipment(BaseModel):
    source_node: str
    sku: str
    quantity: int
    arrives_on_day: int


class WarehouseState(BaseModel):
    warehouse_id: str                          # "east" | "central" | "west"
    current_inventory: dict[str, int]          # SKU_A..SKU_E → qty
    incoming_shipments: list[IncomingShipment]


# ---------------------------------------------------------------------------
# Forecast
# ---------------------------------------------------------------------------

class DemandForecast(BaseModel):
    warehouse_id: str
    sku: str
    day: int
    quantity: int


# ---------------------------------------------------------------------------
# Observation (env → agent)
# ---------------------------------------------------------------------------

class Observation(BaseModel):
    current_day: int
    warehouses: list[WarehouseState]
    shipping_rates: dict[str, dict[str, float]]   # node → node → $/unit
    transit_times: dict[str, dict[str, int]]      # node → node → days
    demand_forecast: list[DemandForecast]          # next 3 days
    active_alerts: list[str]                       # e.g. "supplier_1 disrupted"


# ---------------------------------------------------------------------------
# Action (agent → env)
# ---------------------------------------------------------------------------

class Transfer(BaseModel):
    source_node: str
    destination_node: str
    sku: str
    quantity: int


class Action(BaseModel):
    transfers: list[Transfer] = Field(default_factory=list)
    advance_time: bool = True


# ---------------------------------------------------------------------------
# Reward & Step result
# ---------------------------------------------------------------------------

class RewardBreakdown(BaseModel):
    fulfilled_demand_reward: float
    holding_cost_penalty: float
    shipping_cost_penalty: float
    invalid_action_penalty: float
    total: float


class StepResult(BaseModel):
    observation: Observation
    reward: RewardBreakdown
    done: bool
    info: dict