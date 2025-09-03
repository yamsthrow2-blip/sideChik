#!/usr/bin/env python3

try:
    exec(open('services/memory_service.py').read())
    print('File executed successfully')
except Exception as e:
    print(f'Error: {e}')
    import traceback
    traceback.print_exc()