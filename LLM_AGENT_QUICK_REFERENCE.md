# LLM Agent Quick Reference

## Setup (2 minutes)

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set API key
export GROQ_API_KEY="gsk_..."                    # Linux/macOS
$env:GROQ_API_KEY="gsk_..."                      # Windows PowerShell

# 3. Verify setup
python verify_llm_agent_setup.py
```

## Run Agent (Choose One)

```bash
# Task 1 (Easy, 1-5 steps) — Transfer SKU_A
python llm_agent.py --task 1

# Task 2 (Medium, 30 days) — Minimize costs with disruption
python llm_agent.py --task 2 --max_steps 35

# Task 3 (Hard, 45 days) — Maximize profit after supply shock
python llm_agent.py --task 3 --max_steps 50

# Custom model
python llm_agent.py --task 1 --model gpt-3.5-turbo
```

## Common Commands

```bash
# Fast & cheap testing (mixtral is fast and free)
python llm_agent.py --task 1 --model mixtral-8x7b-32768

# Best quality results (llama2 is more accurate)
python llm_agent.py --task 3 --model llama2-70b-4096 --max_steps 50

# Cost-optimized medium task
python llm_agent.py --task 2 --model mixtral-8x7b-32768 --max_steps 35

# Silent mode (no verbose output)
python llm_agent.py --task 1 > /tmp/agent.log 2>&1
```

## What the Agent Does

1. **Gets state**: Reads current inventory, demand forecast, shipping costs
2. **Thinks**: Calls OpenAI LLM with system prompt + observation JSON
3. **Decides**: Parses JSON response as Action (transfers + time advancement)
4. **Acts**: Executes action and gets reward feedback
5. **Repeats**: Step 1-4 until episode ends or max_steps reached
6. **Grades**: Evaluates final performance with task-specific scorer
7. **Reports**: Prints summary with final grade

## System Prompt (What Agent Sees)

```
You are a supply chain optimization agent.
→ Goal: Optimize fulfillment, minimize costs, balance inventory
→ Responds with JSON only:
{
  "transfers": [
    {
      "source_node": "central",
      "destination_node": "west", 
      "sku": "SKU_A",
      "quantity": 50
    }
  ],
  "advance_time": true
}
```

## Output Format

```
Step 0 (Day 0):
  Current inventory: 1095 units
  ✓ Parsed action: 1 transfer(s)
    - 50 × SKU_A: central → west
  Reward: $9.50 (fulfilled: $220, costs: -$187.40)

[... more steps ...]

Task 1 (Simple Restock):
  Grade: 1.00/1.00 ✓
  Transferred: 50 units

Summary:
  Final Day: 1
  Total Steps: 1  
  Total Reward: $9.50
  Final Grade: 1.00/1.00
```

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `ModuleNotFoundError: No module named 'groq'` | `pip install groq>=0.4.0` |
| `Unauthorized: invalid_api_key` | Check key: `echo $GROQ_API_KEY` at https://console.groq.com/keys |
| `RateLimitError` | Wait & retry, Groq has generous free tier limits |
| `Rate limit exceeded` | Use default model (mixtral is faster) |
| Agent makes bad decisions | Use more capable model: `llama2-70b-4096` |
| JSON parse errors | Try different model; some are better at JSON output |

## Model Recommendations

| Task | Fast | Balanced | Accurate |
|------|------|----------|----------|
| **1** (Simple) | mixtral | mixtral | llama2 |
| **2** (Medium) | mixtral | mixtral | llama2 |
| **3** (Hard) | mixtral | llama2 | llama2 |

## Cost Comparison (per task run)

| Model | Cost | Speed | Quality |
|-------|------|-------|---------|
| mixtral-8x7b-32768 | Free | ⚡⚡⚡ | Good |
| llama2-70b-4096 | Free | ⚡⚡ | Better |
| Groq other models | Free | ⚡ | Varies |

**Note:** Groq offers free API access for most models. Check https://console.groq.com/keys for available models and pricing.

## Files

| What | File |
|------|------|
| **Main Agent** | `llm_agent.py` |
| **User Guide** | `LLM_AGENT_README.md` |
| **Integration Guide** | `llm_agent_integration_guide.md` |
| **This Guide** | `LLM_AGENT_QUICK_REFERENCE.md` |
| **Examples** | `llm_agent_examples.py` |
| **Setup Check** | `verify_llm_agent_setup.py` |

## Task Objectives

### Task 1 (Easy)
- **Horizon**: 5 days
- **Goal**: Transfer ≥50 units of SKU_A from Central to West
- **Grading**: Binary (0 or 1)
- **Typical Result**: Solves in 1 step

### Task 2 (Medium)
- **Horizon**: 30 days
- **Challenge**: Supplier disruption days 1-7
- **Goal**: Minimize costs + stockouts
- **Grading**: [0.0-1.0] based on cost efficiency
- **Baseline**: ~45% accuracy with simple rules

### Task 3 (Hard)
- **Horizon**: 45 days
- **Challenge**: Supplier 1 offline on day 3
- **Goal**: Maximize profit (revenue - costs)
- **Grading**: [0.0-1.0] based on profit ratio
- **Baseline**: ~5% accuracy with simple rules

## Reward Components (Per Step)

1. Fulfilled demand reward: +$2/unit
2. Stockout penalty: -$5/unit
3. Holding cost: -$1/$ cost
4. Shipping cost: -$1/$ cost  
5. Inventory balance: ±$0.5
6. Forecast alignment: $0-1
7. Prevention bonus: $0-2
8. Safety margin: ±$0.5
9. Temporal bonus: $0-1
10. Invalid action penalty: -$50
11. Safety violation: -$10
12. **Total**: Sum of all components

## Advanced Usage

### Custom Model
```bash
python llm_agent.py --task 3 --model llama2-70b-4096
# Check https://console.groq.com/docs/models for available models
```

### Long Horizon
```bash
python llm_agent.py --task 3 --max_steps 100
```

### See Examples
```bash
python llm_agent_examples.py
```

### Full Setup Check
```bash
python verify_llm_agent_setup.py
```

## Key Insights

- **System Prompt Matters**: Includes full Action schema + guidelines
- **JSON Only**: Agent must respond with only JSON, no explanations
- **Fallback Safety**: Invalid JSON → default action (transfers=[], advance_time=False)
- **Reward Feedback**: Agent sees detailed per-step reward breakdown
- **Early Termination**: Episode ends automatically when horizon reached
- **Grade Evaluation**: Final score from task-specific grader

## Getting Help

1. **Read**: `LLM_AGENT_README.md` for detailed guide
2. **Check**: `verify_llm_agent_setup.py` for setup issues
3. **Examples**: `llm_agent_examples.py` for different configurations
4. **Technical**: `llm_agent_integration_guide.md` for architecture details
5. **Summary**: `LLM_AGENT_IMPLEMENTATION_SUMMARY.md` for complete overview

---

**Status**: ✅ Ready to Use  
**Last Updated**: 2025  
**Quick Start Time**: ~5 minutes
