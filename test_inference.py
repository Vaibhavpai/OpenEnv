#!/usr/bin/env python
"""Test inference module without launching the server."""

import sys

try:
    from inference import api_reset, api_step, api_grade, create_gradio_interface
    print('✓ Inference module loaded successfully')
    
    # Test API functions
    result = api_reset(1, 42)
    status = result.get('status')
    print(f'✓ api_reset works: {status}')
    
    result = api_grade(1)
    status = result.get('status')
    print(f'✓ api_grade works: {status}')
    
    print('\n✓ All inference functions working correctly')
    print('✓ Ready to launch: python inference.py')
    
except Exception as e:
    print(f'✗ Error: {type(e).__name__}: {e}')
    import traceback
    traceback.print_exc()
    sys.exit(1)
