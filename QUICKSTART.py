#!/usr/bin/env python
"""
QUICK START GUIDE — Supply Chain RL Environment

This file contains complete instructions to get started.
"""

print("""
╔════════════════════════════════════════════════════════════════════════╗
║                                                                        ║
║        SUPPLY CHAIN INVENTORY REBALANCER — OPENM RL ENVIRONMENT        ║
║                                                                        ║
║                        QUICK START GUIDE                              ║
║                                                                        ║
╚════════════════════════════════════════════════════════════════════════╝

📋 WHAT IS THIS?
==================
A production-ready RL environment for training agents to optimize multi-warehouse
supply chain inventory. Features process supervision rewards, three difficulty
levels, and Gradio + REST API interfaces.

Status: ✅ READY FOR DEPLOYMENT

🚀 QUICK SETUP (5 MINUTES)
===========================

1. Verify all dependencies are installed:
   
   python setup_and_validate.py

   Expected output: ✓ ALL CHECKS PASSED - READY TO DEPLOY

2. Run a quick test with rule-based agents (no GPU):
   
   python run_episode_demo.py --task 1

3. Launch the interactive inference server:
   
   python run_server.py
   
   Then visit: http://localhost:7860

📊 ENVIRONMENT STRUCTURE
=========================

File                  | Purpose
─────────────────────────────────────────────────────────────────
models.py             | Pydantic schemas for all data structures
environment.py        | Core RL environment + task logic
env_wrapper.py        | Text interface for LLM-based agents
run_server.py         | Production-ready launcher (recommended)
inference.py          | Gradio UI + FastAPI REST API
run_episode_demo.py   | Demo with rule-based agents
train.py              | RL training script (TRL framework)
Dockerfile            | Docker image for deployment

📚 DOCUMENTATION
=================

README.md             - Complete project overview + API reference
DEPLOYMENT.md         - Deployment to Hugging Face Spaces
ENHANCEMENTS.md       - Detailed technical enhancements
docs/state_contract.md - Detailed state/reward specification

🎯 THREE TASKS (Difficulty Levels)
====================================

Task 1 (Easy)
─────────────
Duration:     1-5 steps (auto completes)
Goal:         Transfer ≥50 units of SKU_A from Central to West
Score:        Binary (0 or 1)
Use Case:     Validation & debugging

Task 2 (Medium)
───────────────
Duration:     30 days
Challenge:    Supplier disruption (day 1-7)
Goal:         Minimize costs + stockouts
Score:        [0.0, 1.0] based on cost efficiency
Baseline:     Greedy agent ~45% accuracy

Task 3 (Hard)
─────────────
Duration:     45 days
Challenge:    Supply shock on day 3 (supplier offline)
Goal:         Maximize profit = revenue - costs
Score:        [0.0, 1.0] profit ratio
Baseline:     Greedy agent ~5% accuracy

🎁 KEY FEATURES
================

✓ Process Supervision Rewards
  - 12-component reward signal with per-step intermediate guidance
  - Accelerates convergence & produces safer policies
  - See ENHANCEMENTS.md for details

✓ Multi-Warehouse Simulation
  - 3 warehouses, 5 SKUs, dynamic demand
  - In-transit shipments with ETA tracking
  - 3-day demand forecast

✓ Production-Ready APIs
  - Gradio web UI for interactive testing
  - REST API for automated evaluation
  - Compatible with hackathon evaluator framework

✓ Fully Deterministic & Reproducible
  - Seeded randomness for exact reproducibility
  - Same seed = identical episodes

💻 USAGE EXAMPLES
==================

# Python API
──────────
from env_wrapper import SupplyChainTextEnv
import json

env = SupplyChainTextEnv(task_id=2, seed=42)
obs = env.reset()

# Execute an action
action = json.dumps({
    'transfers': [
        {
            'source_node': 'central',
            'destination_node': 'west',
            'sku': 'SKU_A',
            'quantity': 50
        }
    ],
    'advance_time': True
})

obs_text, reward, done, info = env.step(action)
print(f"Reward: {reward:.2f}")
print(f"Breakdown: {info['reward_breakdown']}")

# Web UI
────────
python run_server.py
# Visit http://localhost:7860
# - Select task (1/2/3)
# - Click "Reset Environment"
# - Enter JSON action
# - Click "Step"
# - View reward breakdown

# REST API
──────────
curl -X POST http://localhost:7860/api/reset -d '{"task_id":1,"seed":42}'
curl -X POST http://localhost:7860/api/step -d '{"task_id":1,"action":"{...}"}'
curl -X GET "http://localhost:7860/api/grade?task_id=1"

🚢 DEPLOYMENT (Hugging Face Spaces)
=====================================

1. Create a new Space on Hugging Face:
   https://huggingface.co/new-space
   - Name: supply-chain-rl-env
   - SDK: Docker

2. Clone repository and copy files

3. Commit and push

4. Monitor deployment status

(See DEPLOYMENT.md for detailed step-by-step instructions)

🔧 TROUBLESHOOTING
===================

Q: "ModuleNotFoundError: No module named 'gradio'"
A: Run: pip install -r requirements.txt

Q: "Port already in use"
A: Run with different port: python run_server.py --port 8000

Q: "Reward seems stuck at low value"
A: Check info['violations'] for action constraint violations (-50 penalty)

Q: "Test fails with import errors"
A: Run: python setup_and_validate.py (provides detailed diagnostics)

📈 TRAINING WITH RL
====================

When ready to train models with RL:

1. Install PyTorch (GPU-accelerated):
   pip install torch --index-url https://download.pytorch.org/whl/cu121

2. Run training:
   python train.py --task 2 --epochs 10 --batch_size 8

3. Monitor with Weights & Biases:
   python train.py --task 2 --report_to wandb

📊 REWARD SIGNAL (Process Supervision)
========================================

Each step provides a detailed reward breakdown:

{
  "fulfilled_demand": 2.0,        # ✓ met demand
  "stockout_penalty": -5.0,       # ✗ unmet demand
  "holding_cost": -1.0,           # inventory carrying cost
  "shipping_cost": -1.5,          # transfer costs
  "balance_score": 0.5,           # ⭐ reduces imbalance
  "forecast_alignment": 0.8,      # ⭐ matches demand patterns
  "prevention_bonus": 2.0,        # ⭐ prevents future stockouts
  "safety_margin": 0.5,           # ⭐ maintains inventory buffer
  "temporal_bonus": 0.3,          # ⭐ early decision incentive
  "invalid_penalty": 0.0,         # constraint violations
  "safety_violation": 0.0,        # risky decisions
  "total": 0.8                    # ← composite score
}

The ⭐ components are intermediate learning signals (process supervision).

✅ VALIDATION CHECKLIST
========================

□ Ran setup_and_validate.py → all passed
□ Tested run_episode_demo.py → agents worked
□ Launched run_server.py → server started
□ Visited http://localhost:7860 → UI loaded
□ Called REST API endpoints → working
□ Ran train.py (if using GPU) → training started
□ Read DEPLOYMENT.md → deployment plan clear

🎓 LEARNING RESOURCES
======================

- OpenM Docs: https://github.com/openm/docs
- Gradio Tutorial: https://gradio.app
- TRL Documentation: https://github.com/huggingface/trl
- Hugging Face Spaces: https://huggingface.co/docs/hub/spaces

🆘 SUPPORT
===========

If something doesn't work:

1. Check error message against TROUBLESHOOTING section above
2. Run diagnostics: python setup_and_validate.py
3. Enable verbose logging in environment.py
4. Review docstrings in models.py, environment.py, env_wrapper.py

📝 NEXT STEPS
==============

→ For immediate use:      python run_server.py
→ For training:           pip install torch && python train.py
→ For deployment:         Read DEPLOYMENT.md
→ For detailed specs:     Read ENHANCEMENTS.md
→ For code review:        Check individual files' docstrings

═══════════════════════════════════════════════════════════════════════

                    ✅ READY FOR HACKATHON SUBMISSION

═══════════════════════════════════════════════════════════════════════
""")
