"""
train.py — GRPO training loop for the Supply Chain Inventory Rebalancer.

Architecture
------------
[Qwen-1.5B-Instruct]  →  JSON action text
         ↓
[SupplyChainTextEnv.step()]  →  scalar reward
         ↓
[GRPOTrainer]  →  weight update via GRPO loss

Two reward modes
----------------
  single_step  (default — fast, good for early convergence)
    Each training example is one (observation, action) pair.
    The reward function spins up a fresh env, calls step() once,
    and returns the scalar step reward.

  episode  (process supervision — richer signal, slower)
    The reward function runs a COMPLETE episode from the current
    observation, accumulating per-step rewards across all steps.
    The model is called auto-regressively inside reward_function.
    This mirrors how DeepSeek-R1 applies GRPO to multi-step tasks.

Usage
-----
  # Single-step mode (task 2, default model):
  python train.py

  # Episode / process-supervision mode on task 3:
  python train.py --task 3 --mode episode --epochs 20

  # Custom model, task 1:
  python train.py --model Qwen/Qwen2.5-3B-Instruct --task 1 --batch_size 2
"""

from __future__ import annotations

import argparse
import json
import logging
import os
from typing import Any

import torch
from torch.utils.data import Dataset
from transformers import AutoModelForCausalLM, AutoTokenizer
from trl import GRPOConfig, GRPOTrainer

from env_wrapper import SupplyChainTextEnv

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

# --------------------------------------------------------------------------- #
# Defaults
# --------------------------------------------------------------------------- #

DEFAULT_MODEL = "Qwen/Qwen2.5-1.5B-Instruct"

# 16 seeds → diverse observations across the dataset
TRAIN_SEEDS = list(range(42, 58))

MAX_NEW_TOKENS = 256     # max tokens the model generates per action
TEMPERATURE    = 0.8     # sampling temperature for rollouts


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #

def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="GRPO training for SupplyChainEnv",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--model",           default=DEFAULT_MODEL,
                   help="HuggingFace model id or local path")
    p.add_argument("--task",            type=int, default=2, choices=[1, 2, 3],
                   help="Task id (1=easy, 2=medium, 3=hard/supply-shock)")
    p.add_argument("--mode",            default="single_step",
                   choices=["single_step", "episode"],
                   help="Reward mode: one step per example, or full episode rollout")
    p.add_argument("--epochs",          type=int,   default=10)
    p.add_argument("--batch_size",      type=int,   default=8,
                   help="Per-device train batch size (must be divisible by num_generations)")
    p.add_argument("--lr",              type=float, default=1e-5)
    p.add_argument("--num_generations", type=int,   default=8,
                   help="GRPO G: completions sampled per prompt")
    p.add_argument("--days_per_seed",   type=int,   default=5,
                   help="Observation snapshots collected per seed for the dataset")
    p.add_argument("--max_steps",       type=int,   default=30,
                   help="Episode mode: max steps per rollout")
    p.add_argument("--output_dir",      default="supply_chain_rl_output")
    p.add_argument("--report_to",       default="none",
                   help="Logging backend: 'none', 'wandb', 'tensorboard'")
    return p


# --------------------------------------------------------------------------- #
# Dataset
# --------------------------------------------------------------------------- #

class ObservationDataset(Dataset):
    """
    A fixed dataset of (system_prompt, observation_text) pairs built by
    rolling each seed's environment forward *days_per_seed* steps with
    no-op actions.

    GRPOTrainer samples prompts from this dataset, generates completions,
    and passes them to the reward function.
    """

    def __init__(
        self,
        task_id: int,
        seeds: list[int] = TRAIN_SEEDS,
        days_per_seed: int = 5,
    ) -> None:
        self.records: list[dict[str, Any]] = []

        for seed in seeds:
            env = SupplyChainTextEnv(task_id=task_id, seed=seed)
            obs_text = env.reset()
            system   = env.system_prompt

            for day_idx in range(days_per_seed):
                self.records.append({
                    "prompt": obs_text,
                    "system": system,
                    "seed":   seed,
                    "day":    day_idx,
                })

                # Advance with a no-op to collect observations from later days
                noop = '{"transfers": [], "advance_time": true}'
                obs_text, _, done, _ = env.step(noop)
                if done:
                    obs_text = env.reset()
                    break

        log.info(
            "ObservationDataset: task_id=%d  seeds=%d  records=%d",
            task_id, len(seeds), len(self.records),
        )

    def __len__(self) -> int:
        return len(self.records)

    def __getitem__(self, idx: int) -> dict[str, Any]:
        return self.records[idx]


# --------------------------------------------------------------------------- #
# Data collator
# --------------------------------------------------------------------------- #

def data_collator(batch: list[dict[str, Any]]) -> dict[str, Any]:
    """
    GRPOTrainer expects a dict with a 'prompt' key per batch.
    We also forward 'seed' as extra kwargs so reward functions can
    recreate deterministic environments.
    """
    return {
        "prompt": [item["prompt"] for item in batch],
        "seed":   [item["seed"]   for item in batch],
    }


# --------------------------------------------------------------------------- #
# Reward function — single_step mode
# --------------------------------------------------------------------------- #

def make_single_step_reward_fn(task_id: int):
    """
    Returns a TRL-compatible reward_function.

    For each (prompt, completion) pair:
      1. Spin up a fresh SupplyChainTextEnv with the matching seed.
      2. Call step(completion) exactly ONCE.
      3. Return the scalar step reward.

    This is fast and ideal for the first training runs.
    An extra -5 penalty is applied when the LM output cannot be parsed.
    """

    def reward_function(
        prompts:     list[str],
        completions: list[str],
        **kwargs: Any,
    ) -> list[float]:
        seeds = kwargs.get("seed", [42] * len(prompts))
        if not isinstance(seeds, list):
            seeds = [int(seeds)] * len(prompts)

        rewards: list[float] = []
        for completion, seed in zip(completions, seeds):
            env = SupplyChainTextEnv(task_id=task_id, seed=int(seed))
            env.reset()
            _, reward, _, info = env.step(completion)
            rewards.append(float(reward))

        return rewards

    return reward_function


# --------------------------------------------------------------------------- #
# Reward function — episode mode (process supervision)
# --------------------------------------------------------------------------- #

def make_episode_reward_fn(
    task_id:   int,
    model:     "AutoModelForCausalLM",
    tokenizer: "AutoTokenizer",
    max_steps: int = 30,
):
    """
    Returns a TRL-compatible reward_function that runs a FULL episode.

    Process supervision: each intermediate step contributes to the
    final scalar reward returned to GRPO, not just the episode end.
    This mirrors how DeepSeek-R1-style GRPO handles multi-step tasks.

    Flow
    ----
    1. Use the completion already generated by GRPOTrainer as step 0.
    2. Roll out the remaining episode with model.generate() (no_grad).
    3. Return the sum of all per-step rewards.

    NOTE: The model is called *inside* the reward function for the
    remaining steps.  Gradients are disabled here — GRPO computes
    gradients separately on the stored step-0 completion.
    """

    def _generate_action(obs_text: str, system: str) -> str:
        """Auto-regressively generate one action string from the model."""
        messages = [
            {"role": "system", "content": system},
            {"role": "user",   "content": obs_text},
        ]
        input_ids = tokenizer.apply_chat_template(
            messages,
            add_generation_prompt=True,
            return_tensors="pt",
        ).to(model.device)

        with torch.no_grad():
            output_ids = model.generate(
                input_ids,
                max_new_tokens=MAX_NEW_TOKENS,
                temperature=TEMPERATURE,
                do_sample=True,
                pad_token_id=tokenizer.eos_token_id,
            )

        new_tokens = output_ids[0, input_ids.shape[-1]:]
        return tokenizer.decode(new_tokens, skip_special_tokens=True)

    def reward_function(
        prompts:     list[str],
        completions: list[str],   # GRPOTrainer's step-0 completions
        **kwargs: Any,
    ) -> list[float]:
        seeds = kwargs.get("seed", [42] * len(prompts))
        if not isinstance(seeds, list):
            seeds = [int(seeds)] * len(prompts)

        rewards: list[float] = []

        for completion, seed in zip(completions, seeds):
            env    = SupplyChainTextEnv(task_id=task_id, seed=int(seed))
            system = env.system_prompt
            obs_text = env.reset()
            total   = 0.0

            # ── Step 0: use GRPO's generated completion ──────────────
            obs_text, step_reward, done, _ = env.step(completion)
            total += step_reward

            # ── Remaining steps: model rollout ───────────────────────
            step = 1
            while not done and step < max_steps:
                action_text = _generate_action(obs_text, system)
                obs_text, step_reward, done, _ = env.step(action_text)
                total += step_reward   # ← process supervision
                step  += 1

            rewards.append(float(total))

        return rewards

    return reward_function


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #

def main() -> None:
    args = _build_parser().parse_args()

    # ── Model & tokenizer ─────────────────────────────────────────────
    log.info("Loading tokenizer: %s", args.model)
    tokenizer = AutoTokenizer.from_pretrained(args.model)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    log.info("Loading model: %s", args.model)
    model = AutoModelForCausalLM.from_pretrained(
        args.model,
        torch_dtype=torch.bfloat16 if torch.cuda.is_available() else torch.float32,
        device_map="auto",
    )

    # ── Dataset ───────────────────────────────────────────────────────
    log.info("Building ObservationDataset (task_id=%d, days_per_seed=%d)",
             args.task, args.days_per_seed)
    dataset = ObservationDataset(
        task_id=args.task,
        seeds=TRAIN_SEEDS,
        days_per_seed=args.days_per_seed,
    )

    # ── Reward function ───────────────────────────────────────────────
    if args.mode == "single_step":
        log.info("Reward mode: single_step  (one env step per completion)")
        reward_fn = make_single_step_reward_fn(task_id=args.task)
    else:
        log.info("Reward mode: episode  (full rollout, process supervision, max_steps=%d)",
                 args.max_steps)
        reward_fn = make_episode_reward_fn(
            task_id=args.task,
            model=model,
            tokenizer=tokenizer,
            max_steps=args.max_steps,
        )

    # ── GRPO config ───────────────────────────────────────────────────
    use_bf16 = torch.cuda.is_available()
    grpo_cfg = GRPOConfig(
        output_dir=args.output_dir,
        num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch_size,
        learning_rate=args.lr,
        # GRPO-specific
        num_generations=args.num_generations,    # G in the paper
        max_completion_length=MAX_NEW_TOKENS,
        temperature=TEMPERATURE,
        # Logging / saving
        logging_steps=5,
        save_steps=100,
        report_to=args.report_to,
        # Precision
        bf16=use_bf16,
        fp16=False,
    )

    # ── Trainer ───────────────────────────────────────────────────────
    trainer = GRPOTrainer(
        model=model,
        processing_class=tokenizer,
        reward_funcs=reward_fn,
        args=grpo_cfg,
        train_dataset=dataset,
    )

    log.info("Starting GRPO training …  output → %s", args.output_dir)
    trainer.train()

    log.info("Saving fine-tuned model to %s", args.output_dir)
    trainer.save_model(args.output_dir)
    tokenizer.save_pretrained(args.output_dir)
    log.info("Done.")


if __name__ == "__main__":
    main()
