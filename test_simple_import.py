#!/usr/bin/env python3
"""
Simple test to check if formal verification module can be imported
"""
import sys
import os

# Add the project root to Python path
sys.path.insert(0, os.path.abspath('.'))

print("Python version:", sys.version)
print()

try:
    print("Attempting to import from jsonschema...")
    from jsonschema import FormalVerificationEngine
    print("✓ Successfully imported FormalVerificationEngine")
    
    print("Attempting to import analyze_schema_consistency...")
    from jsonschema import analyze_schema_consistency
    print("✓ Successfully imported analyze_schema_consistency")
    
    print("Attempting to import ConstraintType...")
    from jsonschema.formal_verification import ConstraintType
    print("✓ Successfully imported ConstraintType")
    
    print()
    print("All imports successful!")
    
except Exception as e:
    print(f"✗ Error: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
