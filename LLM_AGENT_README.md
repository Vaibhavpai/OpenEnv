# LLM Agent for Supply Chain Optimization

This script runs an LLM-powered agent that interacts with the OpenEnv supply chain simulation environment using Groq's chat completion API.

## Prerequisites

1. **Python 3.10+**
2. **Dependencies installed:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Groq API Key:**
   Set as environment variable:
   ```bash
   export GROQ_API_KEY="gsk_..."  # Linux/macOS
   set GROQ_API_KEY=gsk_...       # Windows PowerShell
   ```

## Usage

Run the agent with optional parameters:

```bash
python llm_agent.py [--task TASK] [--model MODEL] [--max_steps STEPS]
```

### Parameters

- `--task TASK` (default: 1)
  - `1`: Simple Restock — transfer at least 50 units of SKU_A from Central to West
  - `2`: Cost-Optimised Rebalancing — minimize costs over 30-day horizon with supplier disruption
  - `3`: Supply Shock — handle supplier disruption and maximize profit over 45-day horizon

- `--model MODEL` (default: mixtral-8x7b-32768)
  - Groq model to use (e.g., `mixtral-8x7b-32768`, `llama2-70b-4096`, etc.)

- `--max_steps STEPS` (default: 20)
  - Maximum number of steps to run before stopping

### Examples

```bash
# Task 1 with default settings
python llm_agent.py --task 1

# Task 2 with specific Groq model, max 30 steps
python llm_agent.py --task 2 --model llama2-70b-4096 --max_steps 30

# Task 3 with extended horizon
python llm_agent.py --task 3 --max_steps 50
```

## How It Works

1. **Initialize Environment**: Loads task-specific scenario with inventory, demand, and costs
2. **Agent Loop** (repeats until `max_steps` or episode ends):
   - Get current state via `env.state()`
   - Serialize to JSON and send to LLM with system prompt
   - LLM generates Action (transfers and time advancement)
   - Validate and parse JSON response
   - Execute action via `env.step(action)`
   - Print reward breakdown and metrics
3. **Grading**: Evaluate task performance using task-specific grader
4. **Summary**: Display final metrics table with grade

## System Prompt

The agent receives a detailed system prompt including:
- Role description as "supply chain optimization agent"
- Full Action JSON schema (transfers list + advance_time boolean)
- Constraints and guidelines (shipping costs, holding costs, demand forecasts)
- Optimization objectives (minimize stockouts, reduce costs, balance inventory)

## Response Parsing

- LLM response must be valid JSON matching the Action schema
- Automatically strips markdown code block markers if present
- On parse failure, falls back to `Action(transfers=[], advance_time=False)`

## Output

The script prints:
- Step-by-step execution trace (inventory, transfers, decisions)
- Detailed reward breakdown per step (fulfillment, costs, bonuses)
- Final task-specific grade (0.0-1.0)
- Summary table with:
  - Final day reached
  - Total steps executed
  - Total cumulative reward
  - Average reward per step
  - Final task grade

## API Costs

Groq offers several models with free API access for development:

- Free tier includes access to:
  - `mixtral-8x7b-32768` (fast, recommended)
  - `llama2-70b-4096` (accurate, slower)
  - Other open-source models

For production use, check Groq's current pricing at https://console.groq.com/keys

Typical episode uses 20-50 steps × ~1500 tokens per step = 30K-75K tokens, which is well within free tier limits.

## Troubleshooting

**"OpenAI API Key not found"** / **"Groq API Key not found"**
- Ensure `GROQ_API_KEY` environment variable is set
- Verify key is valid at https://console.groq.com/keys

**"Unable to parse JSON response"**
- LLM may be returning invalid JSON
- Try a different model (e.g., `llama2-70b-4096`)
- Increase temperature or adjust prompt

**Low performance/grade**
- Agent may need more context in system prompt
- Try increasing `--max_steps` to allow more iterations
- Experiment with different Groq models

## Files

- `llm_agent.py`: Main agent script
- `environment.py`: SupplyChainEnv with step(), state(), grade_task_*() methods
- `models.py`: Pydantic schemas (Observation, Action, etc.)
- `requirements.txt`: Dependencies including `openai>=1.0`
