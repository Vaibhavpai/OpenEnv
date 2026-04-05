#!/usr/bin/env python
"""
Example usage of llm_agent.py

This file demonstrates different ways to run the LLM agent with various configurations.
"""

import subprocess
import sys

print("""
╔════════════════════════════════════════════════════════════════════════════════╗
║                 LLM Agent Usage Examples (Groq)                               ║
╚════════════════════════════════════════════════════════════════════════════════╝

This demonstrates how to run the Supply Chain LLM Agent with different Groq models.

IMPORTANT: Before running, get your free Groq API key at https://console.groq.com/keys
    export GROQ_API_KEY="gsk_..."  # Linux/macOS
    set GROQ_API_KEY=gsk_...       # Windows PowerShell

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📌 EXAMPLE 1: Task 1 (Simple Restock) with default Groq model
    python llm_agent.py --task 1
    - Task: Simple Restock
    - Model: mixtral-8x7b-32768 (default, free)
    - Max steps: 20
    - Goal: Transfer ≥50 units of SKU_A from Central to West

📌 EXAMPLE 2: Task 1 with llama2 (more accurate, slightly slower)
    python llm_agent.py --task 1 --model llama2-70b-4096
    - Better accuracy but slower than mixtral
    - Still completely free!

📌 EXAMPLE 3: Task 2 (Cost Optimization) with llama2
    python llm_agent.py --task 2 --model llama2-70b-4096 --max_steps 35
    - Task: 30-day cost optimization
    - Model: llama2-70b (more accurate for complex tasks)
    - Max steps: 35 (allow for more exploration)
    - Goal: Minimize costs while fulfilling demand

📌 EXAMPLE 4: Task 2 with mixtral (faster, good for quick tests)
    python llm_agent.py --task 2 --model mixtral-8x7b-32768 --max_steps 35
    - Faster responses than llama2
    - Good balance of speed and quality

📌 EXAMPLE 5: Task 3 (Supply Shock) with llama2
    python llm_agent.py --task 3 --model llama2-70b-4096 --max_steps 50
    - Task: 45-day supply shock scenario
    - Model: llama2-70b (best for complex reasoning)
    - Max steps: 50 (harder task needs more time)
    - Goal: Maximize profit under supply disruption

📌 EXAMPLE 6: Check available Groq models
    # Visit https://console.groq.com/docs/models for latest models
    python llm_agent.py --task 1 --model <any-available-groq-model>

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

💡 OPTIMIZATION TIPS:

Task 1 (Easy):
  - Usually completes in 1 step
  - Use fast model (mixtral)
  - Example: python llm_agent.py --task 1 --model mixtral-8x7b-32768 --max_steps 5

Task 2 (Medium):
  - 30-day horizon, supplier disruption on day 1-7
  - Use mixtral for speed or llama2 for accuracy
  - Example: python llm_agent.py --task 2 --model mixtral-8x7b-32768 --max_steps 40

Task 3 (Hard):
  - 45-day horizon, supplier offline on day 3
  - Most challenging, use llama2 for best reasoning
  - Example: python llm_agent.py --task 3 --model llama2-70b-4096 --max_steps 50

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📊 MODEL COMPARISON:

Model                  | Speed    | Accuracy | Best For
───────────────────────┼──────────┼──────────┼─────────────────────
mixtral-8x7b-32768     | Fastest  | Good     | Task 1, quick tests
llama2-70b-4096        | Fast     | Better   | Task 2 & 3
Other Groq models      | Varies   | Varies   | Check console.groq.com

All models are FREE with Groq's generous API tier!

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Run a quick demo with Task 1?
Type input to continue...
""")

if __name__ == "__main__":
    response = input("Run Task 1 demo? (y/n): ").strip().lower()
    if response == 'y':
        print("\nLaunching: python llm_agent.py --task 1\n")
        result = subprocess.run(
            [sys.executable, "llm_agent.py", "--task", "1"],
            cwd="."
        )
        sys.exit(result.returncode)
    else:
        print("\nTo run the agent, use:")
        print("  python llm_agent.py --task 1")
        print("  python llm_agent.py --task 2 --model gpt-4-turbo")
        print("  python llm_agent.py --task 3 --max_steps 50")
