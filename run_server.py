#!/usr/bin/env python
"""
run_server.py — Production-ready launcher for Supply Chain RL Environment.

This script launches the inference server with better console output and
error handling suitable for deployment.

Usage:
    python run_server.py              # Default: Gradio + REST API on 0.0.0.0:7860
    python run_server.py --port 8000  # Custom port
    python run_server.py --localhost  # Bind to localhost only (safer)
"""

import argparse
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(
        description="Launch Supply Chain RL Environment inference server"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=7860,
        help="Port to bind to (default: 7860)"
    )
    parser.add_argument(
        "--localhost",
        action="store_true",
        help="Bind to localhost only (default: 0.0.0.0)"
    )
    parser.add_argument(
        "--no-share",
        action="store_true",
        default=True,
        help="Do not share (default: true for security)"
    )
    
    args = parser.parse_args()
    
    # Import after argument parsing to fail fast on bad CLI args
    try:
        from inference import create_gradio_interface, HAS_FASTAPI
        import gradio as gr
    except ImportError as e:
        print(f"ERROR: Missing dependency: {e}")
        print("\nInstall dependencies with:")
        print("  pip install -r requirements.txt")
        sys.exit(1)
    
    print("\n" + "=" * 70)
    print("SUPPLY CHAIN RL ENVIRONMENT — INFERENCE SERVER")
    print("=" * 70)
    print(f"\nStarting server on {('localhost' if args.localhost else '0.0.0.0')}:{args.port}")
    
    if HAS_FASTAPI:
        print("✓ FastAPI REST API enabled")
        print(f"  REST endpoints: http://localhost:{args.port}/api/*")
    else:
        print("⚠ FastAPI not available (REST API disabled)")
        print("  Install with: pip install fastapi uvicorn")
    
    print(f"\n📊 Gradio UI:        http://localhost:{args.port}")
    print(f"🔗 System prompt:    http://localhost:{args.port}/api/prompt?task_id=1")
    print(f"📈 Reset env:        POST http://localhost:{args.port}/api/reset")
    print(f"⚙️  Step:            POST http://localhost:{args.port}/api/step")
    print(f"📋 Grade:            GET  http://localhost:{args.port}/api/grade?task_id=1")
    print("\n💡 Press Ctrl+C to stop the server\n")
    
    # Create and launch Gradio interface
    interface = create_gradio_interface()
    
    try:
        interface.queue().launch(
            server_name="localhost" if args.localhost else "0.0.0.0",
            server_port=args.port,
            share=False,
            show_error=True,
        )
    except KeyboardInterrupt:
        print("\n\n✓ Server shutdown gracefully")
        sys.exit(0)
    except Exception as e:
        print(f"\n✗ Server error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
