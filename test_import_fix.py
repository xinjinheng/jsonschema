import sys
import os

# Add the project root to Python path
sys.path.insert(0, os.path.abspath('.'))

try:
    from jsonschema.formal_verification.engine import FormalVerificationEngine
    print("Successfully imported FormalVerificationEngine from jsonschema.formal_verification.engine")

except Exception as e:
    print(f"Error: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
