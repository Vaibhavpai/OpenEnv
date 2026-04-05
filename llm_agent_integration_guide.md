# LLM Agent Integration Guide

This document describes the LLM agent system that has been added to the OpenEnv supply chain environment using Groq's API.

## What Was Created

### New Files

| File | Purpose |
|------|---------|
| `llm_agent.py` | Main LLM agent script using OpenAI's chat completion API |
| `LLM_AGENT_README.md` | Comprehensive user guide |
| `llm_agent_examples.py` | Usage examples with different configurations |
| `verify_llm_agent_setup.py` | Verification script to check setup |
| `llm_agent_integration_guide.md` | This file |

### Modified Files

| File | Changes |
|------|---------|
| `requirements.txt` | Added `openai>=1.0` in new LLM Integration section |

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    LLM Agent Loop                               │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  1. env.state() → Observation (JSON)                           │
│                  ↓                                              │
│  2. Build prompts (system + user with Action schema)            │
│                  ↓                                              │
│  3. OpenAI Chat Completion API call                            │
│                  ↓                                              │
│  4. Parse JSON response → Action                               │
│       (with fallback to default on parse error)                │
│                  ↓                                              │
│  5. env.step(action) → StepResult                              │
│       (ProcessSupervisionReward)                               │
│                  ↓                                              │
│  6. Print metrics & check done state                           │
│                  ↓                                              │
│  Repeat until done or max_steps reached                        │
│                  ↓                                              │
│  7. env.grade_task_*() → Final score                          │
│  8. Print summary table                                        │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

## System Prompt Strategy

The agent receives a detailed system prompt that:

1. **Defines the role**: "Supply chain optimization agent"
2. **Includes the full Action JSON schema** (via `Action.model_json_schema()`)
3. **Specifies constraints**:
   - Valid source/destination nodes
   - Only transfer available inventory
   - `advance_time` boolean controls time advancement
4. **Provides optimization guidelines**:
   - Use demand forecasts to anticipate shortages
   - Balance inventory proactively
   - Consider shipping and holding costs
   - Minimize stockouts while reducing costs

The user prompt for each step includes:
- Current observation serialized to JSON
- Simple instruction to respond with only JSON
- No additional formatting requirements

## Error Handling

The script implements robust error handling:

1. **API Errors**: If the OpenAI API call fails, falls back to `Action(transfers=[], advance_time=False)`
2. **JSON Parse Errors**: If response isn't valid JSON, attempts to extract JSON from code blocks
3. **On Parse Failure**: Uses fallback default action
4. **Graceful Degradation**: Agent continues even if individual steps fail

## CLI Interface

### Command Format

```bash
python llm_agent.py [--task TASK] [--model MODEL] [--max_steps STEPS]
```

### Parameters

- `--task` (required: 1, 2, or 3)
  - 1: Simple Restock (1-5 steps)
  - 2: Cost Optimization (30-day horizon)
  - 3: Supply Shock (45-day horizon)

- `--model` (default: `gpt-4o`)
  - Any OpenAI model: `gpt-4o`, `gpt-4-turbo`, `gpt-3.5-turbo`, etc.

- `--max_steps` (default: 20)
  - Maximum iterations before stopping
  - Episode may end earlier if `done=True`

## Output Structure

For each step, the agent prints:

```
Step N (Day M):
  Current inventory: X units
  Calling MODEL...
  ✓ Parsed action: K transfer(s)
    - Q × SKU from SOURCE → DEST
    advance_time=TRUE
  Reward breakdown:
    Fulfilled: $X
    Stockout penalty: $X
    Holding cost: $X
    Shipping cost: $X
    Balance reward: $X
    Forecast alignment: $X
    Prevention bonus: $X
    Safety bonus: $X
    Temporal bonus: $X
    [Optional penalties if triggered]
    → Step total: $X
```

After episode ends:

```
Final Results
─────────────
Task N (Description):
  Grade: X.XX/1.00
  [Task-specific metrics]

Summary
───────
Metric                         │ Value
Final Day                      │ X
Total Steps                    │ X
Total Reward                   │ $X.XX
Average Reward/Step            │ $X.XX
Final Grade                    │ X.XX/1.00
```

## Integration with Existing Environment

The LLM agent is fully compatible with the existing SupplyChainEnv:

### Environment API Used

```python
env = SupplyChainEnv(task_id=1)                    # Create environment
obs = env.state()                                   # Get current observation
result = env.step(action)                           # Execute action
grade = env.grade_task_1() | _2() | _3()           # Grade final performance
```

### Data Structures

The agent works with three key models:

1. **Observation** (env → agent)
   - `current_day`: int
   - `warehouses`: list[WarehouseState]
   - `shipping_rates`: dict
   - `transit_times`: dict
   - `demand_forecast`: list[DemandForecast]
   - `active_alerts`: list[str]

2. **Action** (agent → env)
   - `transfers`: list[Transfer]
   - `advance_time`: bool

3. **StepResult** (env → agent)
   - `observation`: Observation
   - `reward`: ProcessSupervisionReward
   - `done`: bool
   - `info`: dict

## Setup and Verification

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

This installs `groq>=0.4.0` among other dependencies.

### 2. Set API Key

```bash
# Linux/macOS
export GROQ_API_KEY="gsk_..."

# Windows PowerShell
$env:GROQ_API_KEY="gsk_..."
```

Get your free Groq API key at https://console.groq.com/keys

### 3. Verify Setup

```bash
python verify_llm_agent_setup.py
```

Expected output:
```
✓ Groq Client              groq==X.X.X
✓ Groq API Key             Set (valid format)
✓ Environment Module       Imported successfully
✓ Models Module            Imported successfully
✓ Action Schema            Valid schema
✓ Environment Instantiation Environment works (day 0)

✓ ALL CHECKS PASSED - Ready to run LLM Agent!
```

## Usage Examples

### Task 1: Simple Restock (Recommended for Testing)

```bash
python llm_agent.py --task 1
```

- Duration: 1-5 steps (usually completes automatically)
- Goal: Transfer ≥50 units of SKU_A from Central to West
- Best for: Quick testing, API key verification
- Model: Uses default `mixtral-8x7b-32768`

### Task 2: Cost Optimization with Disruption

```bash
python llm_agent.py --task 2 --model llama2-70b-4096 --max_steps 35
```

- Duration: 30-day horizon
- Challenge: Supplier disruption days 1-7
- Goal: Minimize costs while fulfilling demand
- Best for: Medium complexity, cost-sensitive workloads
- Model: llama2 is more accurate for this complex task

### Task 3: Supply Shock Response

```bash
python llm_agent.py --task 3 --model llama2-70b-4096 --max_steps 50
```

- Duration: 45-day horizon
- Challenge: Supplier 1 goes offline on day 3
- Goal: Maximize profit (revenue - costs)
- Best for: Complex planning, testing agent resilience
- Model: llama2 for best quality on hardest task

## Performance Characteristics

### Model Recommendations by Task

| Task | Complexity | Recommended Model | Performance | Free Access |
|------|-----------|-------------------|-------------|------------|
| 1 | Easy | mixtral-8x7b-32768 | Fast | ✓ Yes |
| 2 | Medium | llama2-70b-4096 | Balanced | ✓ Yes |
| 3 | Hard | llama2-70b-4096 | Accurate | ✓ Yes |

### Expected Grades (for reference)

- **Task 1**: 1.0 (binary pass/fail)
- **Task 2**: 0.4-0.7 (cost-dependent, Groq provides good reasoning)
- **Task 3**: 0.1-0.5 (profit-dependent, challenging supply shock)

## Troubleshooting

### Issue: "No module named 'groq'"

**Solution:**
```bash
pip install groq>=0.4.0
```

### Issue: "Unauthorized: invalid_api_key"

**Solution:**
1. Verify API key is set: `echo $GROQ_API_KEY`
2. Get a free key at https://console.groq.com/keys
3. Ensure key format is valid

### Issue: Rate Limiting

**Solution:**
- Groq has generous free tier limits
- If rate limited, just retry after a moment
- Use `mixtral-8x7b-32768` which is faster

### Issue: Agent Makes Poor Decisions

**Solutions:**
- Try more accurate model: `llama2-70b-4096`
- Increase max steps to allow more exploration
- Check if system prompt is being received
- Verify observation JSON is complete and valid

## Extending the Agent

### Custom Prompt Tuning

Edit `build_system_prompt()` in `llm_agent.py`:

```python
def build_system_prompt() -> str:
    # Add domain-specific guidance here
    # Customize optimization objectives
    # Tune reward interpretations
```

### Custom Models

The agent works with any OpenAI model. Examples:

```bash
# Reasoning models (o1 family)
python llm_agent.py --task 3 --model o1-preview

# Vision models (for future enhancements)
python llm_agent.py --model gpt-4-vision-preview

# Specific versions
python llm_agent.py --model gpt-4-turbo-2024-04-09
```

### Multi-Agent Support

The script framework can be extended to:
- Run multiple agents in parallel
- Compare different model performances
- Implement agent teams for collaborative planning

## Debugging and Logging

### Enable Verbose Output

Modify `llm_agent.py` to add:

```python
# Before API call
print(f"System prompt:\n{system_prompt}\n")
print(f"User prompt:\n{user_prompt}\n")
print(f"Response:\n{response_text}\n")
```

### Save Conversation History

Add to the agent loop:

```python
conversation_log.append({
    "step": step,
    "system": system_prompt,
    "user": user_prompt,
    "response": response_text,
    "action": action.model_dump(),
    "reward": result.reward.model_dump(),
})
```

## Related Documentation

- [LLM_AGENT_README.md](LLM_AGENT_README.md) — User guide with examples
- [README.md](README.md) — Project overview
- [ENHANCEMENTS.md](ENHANCEMENTS.md) — Process supervision reward details
- [docs/state_contract.md](docs/state_contract.md) — Detailed state/reward spec

## Next Steps

1. **Verify Setup**: Run `python verify_llm_agent_setup.py`
2. **Try Task 1**: Run `python llm_agent.py --task 1`
3. **Explore Models**: Try different models and `--max_steps` values
4. **Analyze Results**: Review reward breakdowns and grades
5. **Custom Tuning**: Adjust system prompts for better performance

---

**Version**: 1.0  
**Created**: 2025  
**Status**: Production Ready
