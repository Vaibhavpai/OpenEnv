"""
llm_agent.py — Supply Chain Optimization Agent powered by OpenAI.

Usage:
    python llm_agent.py --task 1 --model gpt-4o --max_steps 20

Structure:
    - Accepts CLI args: --task (1/2/3), --model (default: gpt-4o), --max_steps (default: 20)
    - Each step:
        1. Call env.state() → serialize Observation to JSON
        2. Build a system prompt: role is "supply chain optimization agent", explain Action schema
        3. Build user prompt: paste current observation JSON, ask for next Action as JSON
        4. Call OpenAI chat completion, parse response as Action (use model_validate_json)
        5. Call env.step(action), print RewardBreakdown
        6. If done or max_steps reached → call appropriate grader, print final score
    - Wrap in try/except; on JSON parse failure, submit Action(transfers=[], advance_time=False)
    - Print a final summary table: day, total_reward, final_grade
"""

import argparse
import json
import sys
import os
from typing import Optional

from groq import Groq
from environment import SupplyChainEnv
from models import Action, Observation, Transfer

# Try to load from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv not installed, use environment variables directly


def serialize_observation(obs: Observation) -> str:
    """Serialize Observation to JSON string."""
    return obs.model_dump_json(indent=2)


def build_system_prompt() -> str:
    """Build the system prompt with Action schema."""
    action_schema = Action.model_json_schema()
    
    system_prompt = f"""You are a supply chain optimization agent responsible for managing inventory rebalancing 
across multiple warehouses in a supply chain network.

Your role:
- Analyze the current state of warehouses, demand forecasts, and incoming shipments
- Decide whether to transfer inventory between warehouses and/or advance time
- Optimize for total fulfillment, cost minimization, and inventory balance
- Prevent stockouts while avoiding excessive holding costs

For each step, you must respond with a valid JSON Action object following this exact schema:

{json.dumps(action_schema, indent=2)}

Key constraints:
- "transfers" is a list of inventory transfers. Each transfer must:
  - Have valid source and destination nodes
  - Specify a SKU and quantity
  - Only transfer what is available at the source
- "advance_time" is a boolean:
  - Set to True to advance the simulation by one day (default behavior)
  - Set to False to simulate a transfer without advancing time

Guidelines:
- Use the demand forecast to anticipate shortages
- Balance inventory proactively to minimize stockouts
- Consider shipping costs and holding costs
- Look for inventory imbalances and rebalance them
- If uncertain, prefer conservative transfers with advance_time=True

Always respond with ONLY a valid JSON Action object, with no additional text."""
    
    return system_prompt


def build_user_prompt(obs: Observation) -> str:
    """Build the user prompt with current observation and action request."""
    obs_json = serialize_observation(obs)
    
    user_prompt = f"""Current simulation state:

{obs_json}

Based on this state, decide your next action:
1. Should you transfer inventory between any warehouses?
2. Should you advance time (typically True to simulate a day)?

Respond with ONLY a valid JSON Action object. No explanations, no code blocks, just the JSON."""
    
    return user_prompt


def parse_action_from_response(response_text: str) -> Optional[Action]:
    """Parse Action from LLM response JSON. Return None if parse fails."""
    try:
        # Try to extract JSON object from response
        # If response is wrapped in markdown code blocks, extract it
        text = response_text.strip()
        if text.startswith("```"):
            # Extract content between ``` markers
            start = text.find("{")
            end = text.rfind("}") + 1
            if start >= 0 and end > start:
                text = text[start:end]
        
        action = Action.model_validate_json(text)
        return action
    except Exception as e:
        print(f"  ⚠ JSON parse error: {e}")
        return None


def run_agent(task_id: int, model: str, max_steps: int) -> None:
    """Run the LLM agent against the environment."""
    
    # Initialize
    env = SupplyChainEnv(task_id=task_id)
    client = Groq()  # uses GROQ_API_KEY from environment
    
    system_prompt = build_system_prompt()
    
    print(f"\n{'='*80}")
    print(f"Supply Chain LLM Agent (Groq) — Task {task_id} | Model: {model} | Max Steps: {max_steps}")
    print(f"{'='*80}\n")
    
    # Track metrics
    total_reward = 0.0
    step_rewards = []
    
    # Main loop
    for step in range(max_steps):
        obs = env.state()
        day = obs.current_day
        
        print(f"Step {step} (Day {day}):")
        print(f"  Current inventory: {sum(sum(w.current_inventory.values()) for w in obs.warehouses)} units")
        
        # Build prompts
        user_prompt = build_user_prompt(obs)
        
        # Call Groq
        try:
            print(f"  Calling {model}...")
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.7,
                max_tokens=1000,
            )
            response_text = response.choices[0].message.content
        except Exception as e:
            print(f"  ✗ API error: {e}")
            action = Action(transfers=[], advance_time=False)
        else:
            # Parse action
            action = parse_action_from_response(response_text)
            if action is None:
                print(f"  Falling back to default action (transfers=[], advance_time=False)")
                action = Action(transfers=[], advance_time=False)
            else:
                # Display action details
                if action.transfers:
                    print(f"  ✓ Parsed action: {len(action.transfers)} transfer(s)")
                    for t in action.transfers:
                        print(f"    - {t.quantity} × {t.sku} from {t.source_node} → {t.destination_node}")
                else:
                    print(f"  ✓ Parsed action: no transfers")
                if action.advance_time:
                    print(f"    advance_time=True")
        
        # Step
        result = env.step(action)
        step_reward = result.reward.total
        total_reward += step_reward
        step_rewards.append(step_reward)
        
        # Print reward breakdown
        print(f"  Reward breakdown:")
        print(f"    Fulfilled: ${result.reward.fulfilled_demand_reward:.2f}")
        print(f"    Stockout penalty: ${result.reward.stockout_penalty:.2f}")
        print(f"    Holding cost: ${result.reward.holding_cost_penalty:.2f}")
        print(f"    Shipping cost: ${result.reward.shipping_cost_penalty:.2f}")
        print(f"    Balance reward: ${result.reward.inventory_balance_reward:.2f}")
        print(f"    Forecast alignment: ${result.reward.demand_forecast_accuracy_reward:.2f}")
        print(f"    Prevention bonus: ${result.reward.proactive_restocking_bonus:.2f}")
        print(f"    Safety bonus: ${result.reward.safety_margin_bonus:.2f}")
        print(f"    Temporal bonus: ${result.reward.temporal_incentive_bonus:.2f}")
        if result.reward.invalid_action_penalty != 0.0:
            print(f"    Invalid action penalty: ${result.reward.invalid_action_penalty:.2f}")
        if result.reward.safety_violation_penalty != 0.0:
            print(f"    Safety violation penalty: ${result.reward.safety_violation_penalty:.2f}")
        print(f"    → Step total: ${step_reward:.2f}")
        print()
        
        # Check if done
        if result.done:
            print(f"Episode complete (reached horizon on day {day})\n")
            break
    
    # Grade
    print(f"{'='*80}")
    print(f"Final Results")
    print(f"{'='*80}\n")
    
    if task_id == 1:
        grade_result = env.grade_task_1()
        print(f"Task 1 (Simple Restock):")
        print(f"  Grade: {grade_result['score']:.2f}/1.00")
        print(f"  Transferred SKU_A (Central→West): {grade_result['transferred']} units")
    elif task_id == 2:
        grade_result = env.grade_task_2()
        print(f"Task 2 (Cost-Optimised Rebalancing):")
        print(f"  Grade: {grade_result['score']:.2f}/1.00")
        print(f"  Stockout-days: {grade_result['stockout_days']}")
        print(f"  Actual cost: ${grade_result['actual_cost']:.2f}")
        print(f"  Cost excess (vs baseline): ${grade_result['cost_excess']:.2f}")
    elif task_id == 3:
        grade_result = env.grade_task_3()
        print(f"Task 3 (Supply Shock):")
        print(f"  Grade: {grade_result['score']:.2f}/1.00")
        print(f"  Total revenue: ${grade_result['total_revenue']:.2f}")
        print(f"  Total costs: ${grade_result['total_costs']:.2f}")
        print(f"  Profit: ${grade_result['profit']:.2f}")
    
    print()
    
    # Summary table
    print(f"{'='*80}")
    print(f"Summary")
    print(f"{'='*80}\n")
    
    print(f"{'Metric':<30} {'Value':>15}")
    print(f"{'-'*46}")
    print(f"{'Final Day':<30} {day:>15}")
    print(f"{'Total Steps':<30} {len(step_rewards):>15}")
    print(f"{'Total Reward':<30} ${total_reward:>14.2f}")
    print(f"{'Average Reward/Step':<30} ${(total_reward / len(step_rewards)):>14.2f}")
    print(f"{'Final Grade':<30} {grade_result['score']:>15.2f}/1.00")
    print()


def main():
    parser = argparse.ArgumentParser(
        description="Supply Chain LLM Agent using OpenAI"
    )
    parser.add_argument(
        "--task",
        type=int,
        choices=[1, 2, 3],
        default=1,
        help="Task (1=simple restock, 2=cost optimization, 3=supply shock)"
    )
    parser.add_argument(
        "--model",
        type=str,
        default="llama-3.3-70b-versatile",
        help="Groq model to use (default: llama-3.3-70b-versatile)"
    )
    parser.add_argument(
        "--max_steps",
        type=int,
        default=20,
        help="Maximum number of steps (default: 20)"
    )
    
    args = parser.parse_args()
    
    # Validate
    if args.task not in [1, 2, 3]:
        print(f"Error: task must be 1, 2, or 3")
        sys.exit(1)
    if args.max_steps < 1:
        print(f"Error: max_steps must be >= 1")
        sys.exit(1)
    
    run_agent(task_id=args.task, model=args.model, max_steps=args.max_steps)


if __name__ == "__main__":
    main()
