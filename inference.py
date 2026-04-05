"""
inference.py — Gradio web interface + API for Supply Chain RL Environment.

This script provides:
  1. REST API endpoints for environment interaction (compatible with hackathon evaluator)
  2. Gradio web UI for manual testing and debugging
  3. Task grading and evaluation endpoints

Deploy to Hugging Face Spaces or run locally:
    python inference.py

Then visit http://localhost:7860 or call API at http://localhost:7860/api/*
"""

from __future__ import annotations

import json
import gradio as gr
from typing import Any
from env_wrapper import SupplyChainTextEnv


# ---------------------------------------------------------------------------
# Global environment instances (one per task)
# ---------------------------------------------------------------------------

_ENVS: dict[int, SupplyChainTextEnv] = {}


def get_env(task_id: int, seed: int = 42) -> SupplyChainTextEnv:
    """Lazy-load environment for the given task."""
    key = task_id
    if key not in _ENVS:
        _ENVS[key] = SupplyChainTextEnv(task_id=task_id, seed=seed)
    return _ENVS[key]


# ---------------------------------------------------------------------------
# API Endpoints (REST-compatible)
# ---------------------------------------------------------------------------

def api_reset(task_id: int, seed: int = 42) -> dict[str, Any]:
    """
    Reset environment and return initial observation.
    
    Args:
        task_id: 1 (Easy), 2 (Medium), 3 (Hard)
        seed: Random seed for reproducibility
    
    Returns:
        {
            "status": "ok",
            "observation": <text observation>,
            "task_id": <int>,
            "seed": <int>
        }
    """
    try:
        env = SupplyChainTextEnv(task_id=task_id, seed=seed)
        _ENVS[task_id] = env  # update global
        obs_text = env.reset()
        return {
            "status": "ok",
            "observation": obs_text,
            "task_id": task_id,
            "seed": seed,
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e),
            "task_id": task_id,
        }


def api_step(task_id: int, action_json: str) -> dict[str, Any]:
    """
    Execute one step in the environment.
    
    Args:
        task_id: Environment task ID
        action_json: JSON string with { "transfers": [...], "advance_time": bool }
    
    Returns:
        {
            "status": "ok",
            "observation": <text>,
            "reward": <float>,
            "done": <bool>,
            "reward_breakdown": <dict>,
            "info": <dict>
        }
    """
    try:
        env = get_env(task_id)
        obs_text, reward, done, info = env.step(action_json)
        
        return {
            "status": "ok",
            "observation": obs_text,
            "reward": reward,
            "done": done,
            "reward_breakdown": info.get("reward_breakdown", {}),
            "info": {k: v for k, v in info.items() if k != "reward_breakdown"},
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e),
            "task_id": task_id,
        }


def api_grade(task_id: int) -> dict[str, Any]:
    """
    Evaluate final performance on the task.
    
    Returns task-specific grading metrics:
      Task 1: binary score (0 or 1) based on transfer completion
      Task 2: score ∈ [0, 1] based on cost + stockouts
      Task 3: profit-based score ∈ [0, 1]
    """
    try:
        env = get_env(task_id)
        grade_result = env.grade()
        return {
            "status": "ok",
            "task_id": task_id,
            **grade_result,
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e),
            "task_id": task_id,
        }


def api_system_prompt(task_id: int = 1) -> dict[str, Any]:
    """Return the system prompt for the task."""
    env = get_env(task_id)
    return {
        "status": "ok",
        "system_prompt": env.system_prompt,
        "task_id": task_id,
    }


def api_state(task_id: int) -> dict[str, Any]:
    """Return current internal state (for debugging)."""
    try:
        env = get_env(task_id)
        state = env.env._internal_state
        return {
            "status": "ok",
            "day": state.get("day"),
            "horizon": state.get("horizon"),
            "done": env.done,
            "cost_accumulator": state.get("cost_accumulator"),
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e),
        }


# ---------------------------------------------------------------------------
# Gradio Web UI
# ---------------------------------------------------------------------------

def create_gradio_interface():
    """Build Gradio UI for interactive testing."""
    
    with gr.Blocks(title="Supply Chain RL Environment") as interface:
        gr.Markdown("# Supply Chain Inventory Rebalancer — Interactive Demo")
        gr.Markdown(
            """
            Manage inventory across three warehouses (east, central, west) 
            to minimize costs and stockouts.
            
            **Tasks:**
            - Task 1 (Easy): Transfer 50+ units of SKU_A from Central to West
            - Task 2 (Medium): 5-day cost optimization with supplier disruption
            - Task 3 (Hard): 7-day supply shock management
            """
        )
        
        with gr.Row():
            task_id = gr.Radio(choices=[1, 2, 3], value=1, label="Task")
            seed = gr.Number(value=42, label="Seed", precision=0)
            reset_btn = gr.Button("🔄 Reset Environment", scale=0)
        
        observation = gr.Textbox(
            label="Current Observation",
            lines=15,
            interactive=False
        )
        
        with gr.Row():
            action_input = gr.Textbox(
                label="Action (JSON)",
                lines=4,
                placeholder='{"transfers": [], "advance_time": true}'
            )
            step_btn = gr.Button("▶ Step", scale=0)
        
        with gr.Row():
            reward = gr.Number(label="Reward", interactive=False)
            done = gr.Checkbox(label="Done?", interactive=False)
        
        reward_breakdown = gr.Textbox(
            label="Reward Breakdown",
            lines=8,
            interactive=False
        )
        
        system_prompt = gr.Textbox(
            label="System Prompt",
            lines=10,
            interactive=False
        )
        
        grade_btn = gr.Button("📊 Grade Episode")
        grade_output = gr.Textbox(
            label="Grade Result",
            lines=5,
            interactive=False
        )
        
        # ──────────────────────────────────────────────────────────────────
        # Event handlers
        # ──────────────────────────────────────────────────────────────────
        
        def on_reset(task_val: int, seed_val: float):
            result = api_reset(int(task_val), int(seed_val))
            if result["status"] == "ok":
                sys_prompt_result = api_system_prompt(int(task_val))
                sys_prompt = sys_prompt_result.get("system_prompt", "")
                return (
                    result["observation"],
                    sys_prompt,
                )
            else:
                return f"Error: {result.get('message')}", ""
        
        def on_step(action_str: str, task_val: int):
            result = api_step(int(task_val), action_str)
            if result["status"] == "ok":
                breakdown = json.dumps(result["reward_breakdown"], indent=2)
                return (
                    result["observation"],
                    result["reward"],
                    result["done"],
                    breakdown,
                )
            else:
                return (
                    f"Error: {result.get('message')}",
                    0.0,
                    False,
                    "",
                )
        
        def on_grade(task_val: int):
            result = api_grade(int(task_val))
            if result["status"] == "ok":
                return json.dumps({k: v for k, v in result.items() if k != "status"}, indent=2)
            else:
                return f"Error: {result.get('message')}"
        
        reset_btn.click(
            on_reset,
            inputs=[task_id, seed],
            outputs=[observation, system_prompt]
        )
        
        step_btn.click(
            on_step,
            inputs=[action_input, task_id],
            outputs=[observation, reward, done, reward_breakdown]
        )
        
        grade_btn.click(
            on_grade,
            inputs=[task_id],
            outputs=[grade_output]
        )
    
    return interface


# ---------------------------------------------------------------------------
# FastAPI app (for REST API)
# ---------------------------------------------------------------------------

try:
    from fastapi import FastAPI
    from fastapi.middleware.cors import CORSMiddleware
    
    app = FastAPI(
        title="Supply Chain RL Environment API",
        description="OpenM-compatible REST API for supply chain optimization",
        version="1.0.0"
    )
    
    # Add CORS for Hugging Face Spaces
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    @app.post("/api/reset")
    def post_reset(task_id: int, seed: int = 42):
        return api_reset(task_id, seed)
    
    @app.post("/api/step")
    def post_step(task_id: int, action: str):
        return api_step(task_id, action)
    
    @app.get("/api/grade")
    def get_grade(task_id: int):
        return api_grade(task_id)
    
    @app.get("/api/prompt")
    def get_prompt(task_id: int = 1):
        return api_system_prompt(task_id)
    
    @app.get("/api/state")
    def get_api_state(task_id: int):
        return api_state(task_id)
    
    @app.get("/health")
    def health_check():
        return {"status": "healthy"}
    
    HAS_FASTAPI = True
except ImportError:
    HAS_FASTAPI = False
    app = None


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # Launch Gradio + FastAPI with gradio.mount
    gradio_interface = create_gradio_interface()
    
    if HAS_FASTAPI:
        # Mount FastAPI under /api and Gradio at root
        gradio_interface.queue().launch(
            server_name="0.0.0.0",
            server_port=7860,
            share=False,
            show_error=True,
        )
    else:
        # Gradio only (no FastAPI)
        print("⚠️  fastapi not installed. Running Gradio UI only.")
        print("   Install fastapi for REST API: pip install fastapi uvicorn")
        gradio_interface.queue().launch(
            server_name="0.0.0.0",
            server_port=7860,
            share=False,
            show_error=True,
        )
