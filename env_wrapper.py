"""
env_wrapper.py — Text interface wrapping SupplyChainEnv for LLM-based RL.

The language model reads observations as formatted text prompts and outputs
actions as JSON strings. This wrapper handles translation in both directions,
plus graceful error recovery for malformed model outputs.

Usage
-----
    from env_wrapper import SupplyChainTextEnv

    env = SupplyChainTextEnv(task_id=2, seed=42)
    obs_text = env.reset()
    obs_text, reward, done, info = env.step('{"transfers": [], "advance_time": true}')
"""

from __future__ import annotations

import json
import re
import textwrap
from typing import Any

from environment import SupplyChainEnv
from models import Action, Observation, Transfer

# --------------------------------------------------------------------------- #
# System prompt (prepended once at the start of each episode)
# --------------------------------------------------------------------------- #

SYSTEM_PROMPT: str = textwrap.dedent("""\
    You are a supply chain optimisation agent managing inventory across three
    warehouses: east, central, and west.  Five SKUs are tracked: SKU_A – SKU_E.

    Each turn you receive:
      • Current day and on-hand inventory per warehouse
      • Shipments already in transit (source → destination, ETA)
      • A 3-day demand forecast
      • Active operational alerts (e.g. supplier disruptions)
      • Shipping costs ($/unit) and transit times (days) between nodes

    Your goal is to MINIMISE stockouts and total costs (holding + shipping).

    ── Reward Structure (Process Supervision) ────────────────────────────────
    Your reward each step consists of multiple components:
      • Fulfillment: +2.0 per unit fulfilled, -5.0 per unit in stockout
      • Costs: -1.0 × (holding costs + shipping costs)
      • Balance: +0.5 if transfers reduce inventory imbalance, -0.5 if exacerbating
      • Forecast alignment: +1.0 based on how well transfers match demand patterns
      • Prevention: +2.0 bonus if transfers prevent future stockouts
      • Safety margin: +0.5 bonus if maintaining 5-day inventory buffer
      • Temporal: higher bonus for early decisions to prevent problems
      • Penalties: -50.0 for invalid actions, -10.0 for risky decisions

    ── Output format ──────────────────────────────────────────────────────────
    Respond ONLY with a single valid JSON object — no prose, no markdown fences:

    {
      "transfers": [
        {"source_node": "central", "destination_node": "west",
         "sku": "SKU_A", "quantity": 50}
      ],
      "advance_time": true
    }

    ── Hard rules ─────────────────────────────────────────────────────────────
    • "transfers" may be [] if no movement is needed.
    • "quantity" must be a positive integer ≤ current on-hand stock at source.
    • "source_node" must be one of: east, central, west.
    • "destination_node" must be reachable from source (check transit_times).
    • "advance_time" must be true or false (boolean, not string).
""")


# --------------------------------------------------------------------------- #
# Main wrapper
# --------------------------------------------------------------------------- #

class SupplyChainTextEnv:
    """
    Text wrapper around SupplyChainEnv for LLM-based RL.

    Public interface
    ----------------
    reset()  -> str                              Initial obs as text prompt.
    step(lm_output: str)
             -> (str, float, bool, dict)         obs_text, reward, done, info.
    grade()  -> dict                             Runs task-specific grader.
    system_prompt -> str                         Static system prompt.
    """

    def __init__(self, task_id: int = 1, seed: int = 42) -> None:
        self.env = SupplyChainEnv(task_id=task_id, seed=seed)
        self._task_id = task_id
        self._seed = seed
        self._last_parse_error: str | None = None
        self._step_count: int = 0

    # ------------------------------------------------------------------ #
    # Properties
    # ------------------------------------------------------------------ #

    @property
    def system_prompt(self) -> str:
        return SYSTEM_PROMPT

    @property
    def current_day(self) -> int:
        return self.env._internal_state["day"]  # type: ignore[index]

    @property
    def done(self) -> bool:
        s = self.env._internal_state
        return s["day"] >= s["horizon"]  # type: ignore[operator]

    # ------------------------------------------------------------------ #
    # Core API
    # ------------------------------------------------------------------ #

    def reset(self) -> str:
        """Reset env; return initial observation as a text prompt."""
        obs = self.env.reset()
        self._last_parse_error = None
        self._step_count = 0
        return self.observation_to_text(obs)

    def step(self, lm_output: str) -> tuple[str, float, bool, dict[str, Any]]:
        """
        Parse *lm_output* → Action, execute in env, return (obs_text, reward, done, info).

        On any parse failure a no-op Action (empty transfers, advance_time=True)
        is submitted so the episode continues; a 5-point parse-error penalty is
        added on top of the env's own invalid-action handling.
        """
        action, parse_error = self.text_to_action(lm_output)
        self._last_parse_error = parse_error

        result = self.env.step(action)
        self._step_count += 1

        reward: float = result.reward.total
        if parse_error:
            reward -= 5.0   # extra penalty for unparseable output

        obs_text = self.observation_to_text(result.observation)

        info: dict[str, Any] = dict(result.info)
        # Include full reward breakdown for analysis
        info["reward_breakdown"] = {
            "fulfilled_demand": result.reward.fulfilled_demand_reward,
            "stockout_penalty": result.reward.stockout_penalty,
            "holding_cost": result.reward.holding_cost_penalty,
            "shipping_cost": result.reward.shipping_cost_penalty,
            "balance_score": result.reward.inventory_balance_reward,
            "forecast_alignment": result.reward.demand_forecast_accuracy_reward,
            "prevention_bonus": result.reward.proactive_restocking_bonus,
            "safety_margin": result.reward.safety_margin_bonus,
            "temporal_bonus": result.reward.temporal_incentive_bonus,
            "invalid_penalty": result.reward.invalid_action_penalty,
            "safety_violation": result.reward.safety_violation_penalty,
            "total": result.reward.total,
        }
        info["step"] = self._step_count
        if parse_error:
            info["parse_error"] = parse_error

        return obs_text, reward, result.done, info

    def grade(self) -> dict[str, Any]:
        """Run the task-appropriate grader and return its result dict."""
        graders = {
            1: self.env.grade_task_1,
            2: self.env.grade_task_2,
            3: self.env.grade_task_3,
        }
        return graders[self._task_id]()

    # ------------------------------------------------------------------ #
    # Observation → text
    # ------------------------------------------------------------------ #

    @staticmethod
    def observation_to_text(obs: Observation) -> str:
        """Convert a structured Observation into a human-readable LLM prompt."""
        lines: list[str] = [f"=== Day {obs.current_day} ===\n"]

        # ── On-hand inventory ──────────────────────────────────────────
        lines.append("INVENTORY (on-hand units):")
        for wh in obs.warehouses:
            inv_str = "  ".join(
                f"{sku}: {qty}"
                for sku, qty in sorted(wh.current_inventory.items())
            )
            lines.append(f"  {wh.warehouse_id:<10} {inv_str}")

        # ── In-transit shipments ───────────────────────────────────────
        all_shipments = [
            (wh.warehouse_id, sh)
            for wh in obs.warehouses
            for sh in wh.incoming_shipments
        ]
        if all_shipments:
            lines.append("\nIN-TRANSIT SHIPMENTS:")
            for dst_id, sh in all_shipments:
                lines.append(
                    f"  {sh.source_node} → {dst_id}: "
                    f"{sh.sku} ×{sh.quantity}  (arrives day {sh.arrives_on_day})"
                )

        # ── Demand forecast (grouped by day) ───────────────────────────
        lines.append("\nDEMAND FORECAST (next 3 days):")
        by_day: dict[int, list[str]] = {}
        for fc in obs.demand_forecast:
            by_day.setdefault(fc.day, []).append(
                f"{fc.warehouse_id}/{fc.sku}:{fc.quantity}"
            )
        for day in sorted(by_day):
            lines.append(f"  Day {day}: " + "  ".join(by_day[day]))

        # ── Shipping costs & transit (warehouse→warehouse only) ────────
        lines.append("\nSHIPPING COSTS ($/unit) | TRANSIT (days):")
        warehouse_nodes = {"east", "central", "west"}
        for src, dsts in sorted(obs.shipping_rates.items()):
            if src not in warehouse_nodes:
                continue
            for dst, cost in sorted(dsts.items()):
                tt = obs.transit_times.get(src, {}).get(dst, "?")
                lines.append(f"  {src} → {dst}: ${cost:.2f}/unit  {tt}d")

        # ── Active alerts ─────────────────────────────────────────────
        if obs.active_alerts:
            lines.append("\n⚠  ACTIVE ALERTS:")
            for alert in obs.active_alerts:
                lines.append(f"  • {alert}")

        lines.append("\nRespond with your action JSON:")
        return "\n".join(lines)

    # ------------------------------------------------------------------ #
    # Text → Action
    # ------------------------------------------------------------------ #

    @staticmethod
    def text_to_action(text: str) -> tuple[Action, str | None]:
        """
        Parse LM output text into an Action object.

        Returns (action, error_string_or_None).
        On any parse failure, returns a safe no-op Action so the episode
        can continue (the caller may apply an additional penalty).

        Handles:
          • Markdown code fences (```json … ```)
          • Leading/trailing prose around the JSON block
          • Missing or malformed fields
        """
        # 1. Strip markdown fences
        cleaned = re.sub(r"```(?:json)?|```", "", text).strip()

        # 2. Extract first {...} block (greedy to grab nested objects)
        brace_match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if not brace_match:
            return (
                Action(transfers=[], advance_time=True),
                "No JSON object found in LM output",
            )

        # 3. Parse JSON
        try:
            data = json.loads(brace_match.group())
        except json.JSONDecodeError as exc:
            return (
                Action(transfers=[], advance_time=True),
                f"JSON parse error: {exc}",
            )

        # 4. Build Action
        try:
            raw_transfers: list[dict] = data.get("transfers", [])
            if not isinstance(raw_transfers, list):
                raise TypeError("'transfers' must be a list")

            transfers: list[Transfer] = []
            for t in raw_transfers:
                transfers.append(
                    Transfer(
                        source_node=str(t["source_node"]),
                        destination_node=str(t["destination_node"]),
                        sku=str(t["sku"]),
                        quantity=int(t["quantity"]),
                    )
                )

            advance_time_raw = data.get("advance_time", True)
            # Accept string "true"/"false" from poorly formatted LM output
            if isinstance(advance_time_raw, str):
                advance_time = advance_time_raw.strip().lower() == "true"
            else:
                advance_time = bool(advance_time_raw)

            return Action(transfers=transfers, advance_time=advance_time), None

        except (KeyError, TypeError, ValueError) as exc:
            return (
                Action(transfers=[], advance_time=True),
                f"Action build error: {exc}",
            )
