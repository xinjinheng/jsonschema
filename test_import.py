import sys
print('Python version:', sys.version)
try:
    from jsonschema.validators import _RefResolver
    print('Successfully imported _RefResolver')
except Exception as e:
    print('Failed to import _RefResolver:', e)
    import traceback
    traceback.print_exc()

try:
    from jsonschema import exceptions
    print('Successfully imported exceptions module')
    print('Available exceptions:', [e for e in dir(exceptions) if e.endswith('Error')])
except Exception as e:
    print('Failed to import exceptions:', e)
    import traceback
    traceback.print_exc()