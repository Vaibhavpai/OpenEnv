"""
run_episode_demo.py — Validate SupplyChainTextEnv with rule-based agents.

No GPU or model download required.  Use this to confirm the text wrapper,
reward signals, and graders all work before launching train.py.

Usage
-----
    python run_episode_demo.py                         # task 1, greedy agent
    python run_episode_demo.py --task 2 --agent random
    python run_episode_demo.py --task 3 --agent passthrough --quiet
    python run_episode_demo.py --all                   # run all tasks/agents
"""

from __future__ import annotations

import argparse
import json
import random

from env_wrapper import SupplyChainTextEnv
from environment import SKUS, WAREHOUSES


# --------------------------------------------------------------------------- #
# Rule-based agents  (produce JSON strings, just like an LLM would)
# --------------------------------------------------------------------------- #

def random_agent(env: SupplyChainTextEnv, rng: random.Random) -> str:
    """Issue a random valid-looking transfer 50 % of the time."""
    if rng.random() < 0.5:
        src, dst = rng.sample(WAREHOUSES, 2)
        sku = rng.choice(SKUS)
        qty = rng.randint(1, 30)
        transfers = [
            {"source_node": src, "destination_node": dst, "sku": sku, "quantity": qty}
        ]
    else:
        transfers = []
    return json.dumps({"transfers": transfers, "advance_time": True})


def greedy_agent(env: SupplyChainTextEnv) -> str:
    """
    Simple greedy: find the SKU with the largest inventory gap between
    two warehouses and move 20 % of the surplus across.
    """
    inv = env.env._internal_state["inventory"]
    best: dict | None = None
    best_surplus = 0

    for sku in SKUS:
        levels = {wh: inv[wh].get(sku, 0) for wh in WAREHOUSES}
        src = max(levels, key=levels.__getitem__)
        dst = min(levels, key=levels.__getitem__)
        surplus = levels[src] - levels[dst]
        if surplus > best_surplus and src != dst:
            qty = max(1, int(levels[src] * 0.20))
            best = {
                "source_node": src,
                "destination_node": dst,
                "sku": sku,
                "quantity": qty,
            }
            best_surplus = surplus

    transfers = [best] if best else []
    return json.dumps({"transfers": transfers, "advance_time": True})


def passthrough_agent(*_) -> str:
    """Do nothing — advance time with no transfers."""
    return '{"transfers": [], "advance_time": true}'


# --------------------------------------------------------------------------- #
# Episode runner
# --------------------------------------------------------------------------- #

def run_episode(
    task_id: int,
    agent: str,
    seed: int = 42,
    verbose: bool = True,
) -> dict:
    env = SupplyChainTextEnv(task_id=task_id, seed=seed)
    obs_text = env.reset()
    rng = random.Random(seed + 9999)

    total_reward = 0.0
    step_count = 0

    if verbose:
        bar = "=" * 62
        print(f"\n{bar}")
        print(f"  Task {task_id}  |  Agent: {agent:<12}  |  Seed: {seed}")
        print(f"{bar}")
        print(obs_text)

    done = False
    while not done:
        day = env.current_day

        if agent == "random":
            action_text = random_agent(env, rng)
        elif agent == "greedy":
            action_text = greedy_agent(env)
        else:
            action_text = passthrough_agent()

        if verbose:
            print(f"\n── Step {step_count + 1}  (day {day}) ──────────────────────────")
            action_data = json.loads(action_text)
            if action_data["transfers"]:
                for t in action_data["transfers"]:
                    print(f"   TRANSFER  {t['source_node']} → {t['destination_node']}"
                          f"  {t['sku']} ×{t['quantity']}")
            else:
                print("   TRANSFER  (none)")

        obs_text, step_reward, done, info = env.step(action_text)
        total_reward += step_reward
        step_count += 1

        if verbose:
            bd = info.get("reward_breakdown", {})
            print(
                f"   reward={step_reward:+8.2f}  "
                f"fulfilled={bd.get('fulfilled_demand_reward', 0):+7.2f}  "
                f"holding={bd.get('holding_cost_penalty', 0):+7.2f}  "
                f"shipping={bd.get('shipping_cost_penalty', 0):+7.2f}"
            )
            if info.get("parse_error"):
                print(f"   ⚠ parse_error: {info['parse_error']}")

    grade = env.grade()

    if verbose:
        bar = "=" * 62
        print(f"\n{bar}")
        print(f"  Episode complete  ({step_count} steps)")
        print(f"  Total reward : {total_reward:+.2f}")
        print(f"  Grade        : {grade}")
        print(f"{bar}\n")

    return {
        "task_id":      task_id,
        "agent":        agent,
        "seed":         seed,
        "steps":        step_count,
        "total_reward": round(total_reward, 4),
        "grade":        grade,
    }


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #

def main() -> None:
    p = argparse.ArgumentParser(description="Run a demo episode without a GPU/model")
    p.add_argument("--task",  type=int, default=1, choices=[1, 2, 3])
    p.add_argument("--agent", default="greedy",
                   choices=["random", "greedy", "passthrough"])
    p.add_argument("--seed",  type=int, default=42)
    p.add_argument("--quiet", action="store_true",
                   help="Suppress per-step output; print only the summary")
    p.add_argument("--all",   action="store_true",
                   help="Run every (task, agent) combination and print a table")
    args = p.parse_args()

    if args.all:
        import itertools

        results = []
        for task_id, agent in itertools.product([1, 2, 3], ["greedy", "random", "passthrough"]):
            r = run_episode(task_id=task_id, agent=agent, seed=42, verbose=False)
            results.append(r)

        # Print table
        header = f"{'Task':>4}  {'Agent':<14}  {'Steps':>5}  {'Reward':>10}  {'Score':>6}"
        print("\n" + "─" * len(header))
        print(header)
        print("─" * len(header))
        for r in results:
            score = r["grade"].get("score", "?")
            print(
                f"{r['task_id']:>4}  {r['agent']:<14}  {r['steps']:>5}  "
                f"{r['total_reward']:>10.2f}  {score:>6.3f}"
            )
        print("─" * len(header) + "\n")
    else:
        run_episode(
            task_id=args.task,
            agent=args.agent,
            seed=args.seed,
            verbose=not args.quiet,
        )


if __name__ == "__main__":
    main()
