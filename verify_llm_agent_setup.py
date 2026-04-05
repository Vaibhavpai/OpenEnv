#!/usr/bin/env python
"""
verify_llm_agent_setup.py — Verify LLM Agent can be run.

Checks:
  1. Groq client is installed
  2. Groq API key is set
  3. Environment module can be imported
  4. Models module can be imported
  5. (Optional) Test a simple state serialization
"""

import sys
import os


def check_groq_installed():
    """Check if groq>=0.4.0 is installed."""
    print("Checking groq client...", end=" ")
    try:
        import groq
        version = groq.__version__
        parts = version.split(".")
        major = int(parts[0])
        minor = int(parts[1]) if len(parts) > 1 else 0
        if major > 0 or (major == 0 and minor >= 4):
            print(f"✓ groq=={version}")
            return True
        else:
            print(f"✗ groq=={version} (need >=0.4.0)")
            return False
    except ImportError:
        print("✗ groq not installed")
        return False


def check_groq_api_key():
    """Check if GROQ_API_KEY environment variable is set."""
    print("Checking GROQ_API_KEY...", end=" ")
    key = os.environ.get("GROQ_API_KEY")
    if key and len(key) > 10:
        print(f"✓ Set (valid format)")
        return True
    elif key:
        print(f"✗ Set but possibly invalid format")
        return False
    else:
        print("✗ Not set")
        return False


def check_environment_module():
    """Check if environment module can be imported."""
    print("Checking environment module...", end=" ")
    try:
        from environment import SupplyChainEnv
        print("✓ Imported successfully")
        return True
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False


def check_models_module():
    """Check if models module can be imported."""
    print("Checking models module...", end=" ")
    try:
        from models import Action, Observation
        print("✓ Imported successfully")
        return True
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False


def check_action_schema():
    """Check if Action schema is valid."""
    print("Checking Action schema...", end=" ")
    try:
        from models import Action
        schema = Action.model_json_schema()
        if "properties" in schema and "transfers" in schema["properties"]:
            print("✓ Valid schema")
            return True
        else:
            print("✗ Schema missing expected properties")
            return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False


def check_env_instantiation():
    """Check if environment can be instantiated."""
    print("Checking environment instantiation...", end=" ")
    try:
        from environment import SupplyChainEnv
        env = SupplyChainEnv(task_id=1)
        obs = env.state()
        print(f"✓ Environment works (day {obs.current_day})")
        return True
    except Exception as e:
        print(f"✗ Error: {e}")
        return False


def main():
    print("\n" + "="*80)
    print("LLM Agent Setup Verification (Groq)")
    print("="*80 + "\n")
    
    checks = [
        ("Groq Client", check_groq_installed),
        ("Groq API Key", check_groq_api_key),
        ("Environment Module", check_environment_module),
        ("Models Module", check_models_module),
        ("Action Schema", check_action_schema),
        ("Environment Instantiation", check_env_instantiation),
    ]
    
    results = []
    for name, check_fn in checks:
        result = check_fn()
        results.append(result)
    
    print("\n" + "="*80)
    if all(results):
        print("✓ ALL CHECKS PASSED - Ready to run LLM Agent!")
        print("="*80 + "\n")
        print("Quick start:")
        print("  python llm_agent.py --task 1")
        print("  python llm_agent.py --task 2 --model mixtral-8x7b-32768")
        print("  python llm_agent.py --task 3 --max_steps 50")
        return 0
    else:
        print("✗ Some checks failed - see issues above")
        print("="*80 + "\n")
        failed = [name for (name, _), result in zip(checks, results) if not result]
        print(f"Failed checks: {', '.join(failed)}\n")
        
        print("Next steps:")
        if not check_groq_installed():
            print("  1. Install groq: pip install 'groq>=0.4.0'")
        if not check_groq_api_key():
            print("  2. Set GROQ_API_KEY environment variable")
        print("  3. Verify other dependencies: pip install -r requirements.txt")
        
        return 1


if __name__ == "__main__":
    sys.exit(main())
