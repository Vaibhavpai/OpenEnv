#!/usr/bin/env python
"""
setup_and_validate.py — Comprehensive setup and validation for deployment.

This script:
1. Checks all dependencies are installed
2. Validates environment components
3. Tests inference API endpoints
4. Provides deployment recommendations
"""

import sys
from pathlib import Path


def check_dependencies():
    """Check if all required packages are installed."""
    print("\n" + "=" * 70)
    print("CHECKING DEPENDENCIES")
    print("=" * 70)
    
    required = {
        'pydantic': 'Core models',
        'pytest': 'Testing',
        'gradio': 'Web UI',
        'fastapi': 'REST API',
        'uvicorn': 'ASGI server',
    }
    
    # Note: pyyaml is optional, only used for some configurations
    optional = {
        'pyyaml': 'Configuration (optional)',
    }
    
    missing = []
    for package, description in required.items():
        try:
            __import__(package)
            print(f"✓ {package:<15} {description}")
        except ImportError:
            print(f"✗ {package:<15} {description} — MISSING")
            missing.append(package)
    
    print()
    for package, description in optional.items():
        try:
            __import__(package)
            print(f"✓ {package:<15} {description}")
        except ImportError:
            print(f"⚠ {package:<15} {description} — not installed (optional)")
    
    if missing:
        print(f"\n⚠️  Missing required packages: {', '.join(missing)}")
        print("\nInstall with:")
        print(f"  pip install {' '.join(missing)}")
        return False
    
    print("\n✓ All required dependencies installed")
    return True


def check_modules():
    """Check if core modules can be imported."""
    print("\n" + "=" * 70)
    print("CHECKING CORE MODULES")
    print("=" * 70)
    
    modules_to_test = [
        ('models', 'Data models'),
        ('environment', 'RL environment'),
        ('env_wrapper', 'Text wrapper'),
        ('inference', 'Inference API'),
    ]
    
    for module_name, description in modules_to_test:
        try:
            __import__(module_name)
            print(f"✓ {module_name:<20} {description}")
        except Exception as e:
            print(f"✗ {module_name:<20} {description}")
            print(f"  Error: {e}")
            return False
    
    return True


def test_environment():
    """Test environment functionality."""
    print("\n" + "=" * 70)
    print("TESTING ENVIRONMENT")
    print("=" * 70)
    
    try:
        from env_wrapper import SupplyChainTextEnv
        
        # Test Task 1
        env = SupplyChainTextEnv(task_id=1, seed=42)
        obs = env.reset()
        print("✓ Task 1 environment initialized")
        
        import json
        action = json.dumps({'transfers': [], 'advance_time': True})
        obs_text, reward, done, info = env.step(action)
        print(f"✓ Step executed (reward: {reward:.2f})")
        
        # Test grading
        grade = env.grade()
        print(f"✓ Grading works (score: {grade.get('score', 0):.2f})")
        
        return True
    except Exception as e:
        print(f"✗ Environment test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_inference_api():
    """Test inference API endpoints."""
    print("\n" + "=" * 70)
    print("TESTING INFERENCE API")
    print("=" * 70)
    
    try:
        from inference import (
            api_reset, api_step, api_grade,
            api_system_prompt, api_state
        )
        
        # Test reset
        result = api_reset(1, 42)
        assert result['status'] == 'ok', "Reset failed"
        print("✓ api_reset endpoint works")
        
        # Test step
        import json
        action = json.dumps({'transfers': [], 'advance_time': True})
        result = api_step(1, action)
        assert result['status'] == 'ok', "Step failed"
        print("✓ api_step endpoint works")
        
        # Test grade
        result = api_grade(1)
        assert result['status'] == 'ok', "Grade failed"
        print("✓ api_grade endpoint works")
        
        # Test system prompt
        result = api_system_prompt(1)
        assert result['status'] == 'ok', "Prompt failed"
        print("✓ api_system_prompt endpoint works")
        
        # Test state
        result = api_state(1)
        assert result['status'] == 'ok', "State failed"
        print("✓ api_state endpoint works")
        
        return True
    except Exception as e:
        print(f"✗ Inference API test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    print("\n" + "=" * 70)
    print("SUPPLY CHAIN RL ENVIRONMENT - SETUP & VALIDATION")
    print("=" * 70)
    
    checks = [
        ("Dependencies", check_dependencies),
        ("Core Modules", check_modules),
        ("Environment", test_environment),
        ("Inference API", test_inference_api),
    ]
    
    results = []
    for name, check_func in checks:
        try:
            result = check_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n✗ {name} check failed: {e}")
            results.append((name, False))
    
    # Summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    
    all_passed = all(result for _, result in results)
    
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}  {name}")
    
    if all_passed:
        print("\n" + "=" * 70)
        print("✓ ALL CHECKS PASSED - READY TO DEPLOY")
        print("=" * 70)
        print("\nNext steps:")
        print("\n1. LOCAL TESTING:")
        print("   python run_episode_demo.py --task 2 --agent greedy")
        print("\n2. LAUNCH INFERENCE SERVER:")
        print("   python run_server.py")
        print("   Then visit: http://localhost:7860")
        print("\n3. DEPLOY TO HUGGING FACE SPACES:")
        print("   See DEPLOYMENT.md for detailed instructions")
        print()
        return 0
    else:
        print("\n" + "=" * 70)
        print("✗ SOME CHECKS FAILED - FIX ERRORS ABOVE")
        print("=" * 70)
        print()
        return 1


if __name__ == "__main__":
    sys.exit(main())
