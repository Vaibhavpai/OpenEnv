# Deployment Guide: Supply Chain RL Environment

This guide covers deployment to Hugging Face Spaces and local testing for the OpenM environment.

## Quick Start (Local Testing)

### 1. Install Dependencies

```bash
pip install -r requirements.txt
# For RL training, also install PyTorch:
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
```

### 2. Run Interactive Demo

Test with rule-based agents (no GPU required):

```bash
python run_episode_demo.py                    # Task 1, greedy agent
python run_episode_demo.py --task 2           # Task 2, greedy
python run_episode_demo.py --task 3           # Task 3, greedy
python run_episode_demo.py --all              # All tasks with all agents
python run_episode_demo.py --task 2 --agent random --quiet
```

### 3. Launch Inference Server (Local)

Start the Gradio web UI + FastAPI REST API:

```bash
# Option A: Recommended (production-ready launcher)
python run_server.py

# Option B: Direct inference
python inference.py
```

Then visit: **http://localhost:7860**

## Server Launcher Options

### Production-Ready Launcher (Recommended)

```bash
python run_server.py              # Default: Gradio + REST API on 0.0.0.0:7860
python run_server.py --port 8000  # Custom port
python run_server.py --localhost  # Localhost-only (safer for local dev)
```

Features:
- Better error messages
- Graceful shutdown (Ctrl+C)
- Console output with endpoint information
- Suitable for CI/CD and containerized environments

### Direct Inference Launch

Alternative if you prefer the simpler approach:

```bash
python inference.py
```

## REST API Endpoints

All endpoints are available at `/api`:

### Reset Environment
```bash
curl -X POST http://localhost:7860/api/reset \
  -H "Content-Type: application/json" \
  -d '{"task_id": 1, "seed": 42}'
```

**Response:**
```json
{
  "status": "ok",
  "observation": "<formatted observation>",
  "task_id": 1,
  "seed": 42
}
```

### Execute Step
```bash
curl -X POST http://localhost:7860/api/step \
  -H "Content-Type: application/json" \
  -d '{
    "task_id": 1,
    "action": "{\"transfers\": [], \"advance_time\": true}"
  }'
```

**Response:**
```json
{
  "status": "ok",
  "observation": "<formatted observation>",
  "reward": 5.3,
  "done": false,
  "reward_breakdown": {
    "fulfilled_demand": 2.0,
    "stockout_penalty": 0.0,
    "holding_cost": -1.0,
    ...
  },
  "info": {...}
}
```

### Grade Episode
```bash
curl -X GET http://localhost:7860/api/grade?task_id=1
```

### Get System Prompt
```bash
curl -X GET http://localhost:7860/api/prompt?task_id=1
```

### Health Check
```bash
curl http://localhost:7860/health
```

## Deployment to Hugging Face Spaces

### Prerequisites
- Hugging Face account
- `huggingface_hub` CLI installed: `pip install huggingface_hub`
- Logged in: `huggingface-cli login`

### Steps

1. **Create a new Space on Hugging Face**
   - Go to https://huggingface.co/new-space
   - Name: `supply-chain-rl-env`
   - License: MIT (or your choice)
   - Space SDK: Docker

2. **Clone the Space repository**
   ```bash
   git clone https://huggingface.co/spaces/<your-username>/<space-name>
   cd <space-name>
   ```

3. **Copy files to Space directory**
   ```bash
   cp models.py environment.py env_wrapper.py inference.py requirements.txt Dockerfile .
   ```

4. **Commit and push**
   ```bash
   git add .
   git commit -m "Initial RL environment deployment"
   git push
   ```

5. **Monitor deployment**
   - Go to your Space URL: `https://huggingface.co/spaces/<your-username>/<space-name>`
   - Status will show as "Building" → "Running"
   - Once deployed, visit the Space URL to access the Gradio UI

### Docker Build Configuration

The `Dockerfile` is automatically detected by Hugging Face Spaces. It:
- Uses Python 3.10
- Installs dependencies from `requirements.txt`
- Mounts the repository root
- Exposes port 7860 for Gradio
- Runs `python inference.py` as the default command

## Hackathon Submission Checklist

- [ ] **Environment Logic**: All three tasks implemented with different difficulty levels
- [ ] **Reward System**: Process supervision with per-step intermediate rewards
- [ ] **Inference API**: REST endpoints for automated evaluation
- [ ] **Grading Functions**: Tasks grade_task_1(), grade_task_2(), grade_task_3()
- [ ] **Deployment**: Dockerfile and inference.py present and tested
- [ ] **Documentation**: README.md, state_contract.md, and this DEPLOYMENT.md
- [ ] **Safety**: Environment handles edge cases and invalid actions gracefully
- [ ] **Testing**: run_episode_demo.py validates all components

## Environment Design Highlights

### Core Components (OpenM-compliant)

1. **Action Space**: Transfers between warehouses + time advance
   - Type: structured JSON with validation
   - Constraints: non-negative quantities, valid routes

2. **Observation Space**: Multi-warehouse state snapshot
   - Inventory levels per warehouse per SKU
   - In-transit shipments with ETAs
   - 3-day demand forecast
   - Operational alerts

3. **State**: Internal inventory, shipments, demand patterns, cost accumulator
   - Fully deterministic given seed
   - Reproducible episodes

4. **Reward Signal**: Process supervision with multiple signals
   - Base: fulfillment (+2.0/unit), stockouts (-5.0/unit)
   - Intermediate: balance, forecast alignment, prevention bonus
   - Safety: margin bonus, temporal incentive
   - Penalties: invalid actions (-50.0), safety violations (-10.0)

### Task Difficulty Progression

| Task | Difficulty | Duration | Challenge | Score Metric |
|------|-----------|----------|-----------|--------------|
| 1    | Easy      | Auto-runs | Single transfer goal | Binary (0 or 1) |
| 2    | Medium    | 30 days  | Supplier disruption | Cost + stockouts |
| 3    | Hard      | 45 days  | Supply shock (day 3) | Profit ratio |

## Debugging

### Enable verbose logging

Edit `env_wrapper.py` or `environment.py` Step result `info` dict to include:
- Violations from action validation
- Demand realization per warehouse
- In-transit shipment status
- Cost accumulator breakdown

### Test reward computation

```python
from environment import SupplyChainEnv
from models import Action, Transfer

env = SupplyChainEnv(task_id=2)
env.reset()

# Create a test action
action = Action(
    transfers=[
        Transfer(source_node="central", destination_node="west", sku="SKU_A", quantity=50)
    ],
    advance_time=True
)

result = env.step(action)
print(f"Reward breakdown:\n{result.reward}")
```

## Performance Expectations

### Rule-based Agents
- **Greedy**: Task 1 ✓, Task 2 partial (high costs), Task 3 ✗
- **Random**: All tasks fail (no planning)

### LLM-based Agents
- Expected improvement with larger models (Llama 2, Mistral, etc.)
- Process supervision should help intermediate learning
- Estimated training time (Task 2): 1-2 hours on single GPU

## Troubleshooting

### Gradio UI not loading
```bash
# Check if port 7860 is in use
lsof -i :7860  # or: netstat -ano | findstr :7860
# Kill and restart if needed
```

### FastAPI import error
```bash
# Install missing dependency
pip install fastapi uvicorn
```

### Dockerfile build fails
```bash
# Rebuild locally
docker build -t supply-chain-rl .
docker run -p 7860:7860 supply-chain-rl
```

## Support & Resources

- **OpenM Docs**: https://github.com/openm/docs
- **Hugging Face Spaces**: https://huggingface.co/docs/hub/spaces
- **TRL (RL Training)**: https://github.com/huggingface/trl
- **Gradio**: https://gradio.app

---

**Last Updated**: 2024-04-03  
**Status**: Ready for hackathon submission ✓
