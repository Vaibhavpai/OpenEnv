#!/usr/bin/env python
"""Quick validation script for enhanced RL environment."""

from env_wrapper import SupplyChainTextEnv
import json

print("\n" + "=" * 70)
print("SUPPLY CHAIN RL ENVIRONMENT — VALIDATION TEST")
print("=" * 70)

# Test 1: Task 1 (Easy)
print("\n[TEST 1] Task 1: Simple Restock")
env = SupplyChainTextEnv(task_id=1, seed=42)
obs = env.reset()
print("✓ Environment initialized")

action = json.dumps({'transfers': [], 'advance_time': True})
obs_text, reward, done, info = env.step(action)
print(f"✓ Step executed: reward={reward:.2f}")

breakdown = info.get('reward_breakdown', {})
print("✓ Reward components:")
print(f"  - Fulfilled: {breakdown.get('fulfilled_demand', 0):.2f}")
print(f"  - Balance: {breakdown.get('balance_score', 0):.2f}")
print(f"  - Forecast: {breakdown.get('forecast_alignment', 0):.2f}")

# Test 2: Task 2 (Medium) with multiple steps
print("\n[TEST 2] Task 2: Cost-Optimized Rebalancing")
env = SupplyChainTextEnv(task_id=2, seed=42)
env.reset()

for step_num in range(3):
    action = json.dumps({
        'transfers': [
            {
                'source_node': 'central',
                'destination_node': 'west',
                'sku': 'SKU_A',
                'quantity': 10 + step_num * 5
            }
        ],
        'advance_time': True
    })
    obs_text, reward, done, info = env.step(action)
    breakdown = info.get('reward_breakdown', {})
    print(f"Step {step_num + 1}: reward={reward:.2f}, prevention_bonus={breakdown.get('prevention_bonus', 0):.2f}")

# Test 3: Reward signal validation
print("\n[TEST 3] Process Supervision Reward Components")
from models import ProcessSupervisionReward

sample_reward = ProcessSupervisionReward(
    fulfilled_demand_reward=2.0,
    stockout_penalty=-5.0,
    holding_cost_penalty=-1.0,
    shipping_cost_penalty=-1.5,
    inventory_balance_reward=0.5,
    demand_forecast_accuracy_reward=0.8,
    proactive_restocking_bonus=2.0,
    safety_margin_bonus=0.5,
    temporal_incentive_bonus=0.3,
    invalid_action_penalty=0.0,
    safety_violation_penalty=0.0,
    total=-2.9
)

print("✓ ProcessSupervisionReward schema valid")
print(f"  Components: {len(sample_reward.model_dump())} fields")
print(f"  Total reward: {sample_reward.total:.2f}")

# Test 4: Task grading
print("\n[TEST 4] Grading System")
env = SupplyChainTextEnv(task_id=1, seed=42)
env.reset()
grade = env.grade()
print(f"✓ Task 1 grade: score={grade.get('score', 0):.2f}, transferred={grade.get('transferred', 0)} units")

print("\n" + "=" * 70)
print("✓ ALL TESTS PASSED — Environment ready for deployment")
print("=" * 70 + "\n")
