#!/usr/bin/env python3
"""
Test script for the formal verification module
"""

import sys
import os

# Add the current directory to the path so we can import from jsonschema
sys.path.insert(0, os.path.abspath('.'))

print("Testing formal verification module import...")

try:
    from jsonschema.formal_verification import analyze_schema_consistency
    print("✓ Successfully imported analyze_schema_consistency")
except ImportError as e:
    print(f"✗ Failed to import analyze_schema_consistency: {e}")
    sys.exit(1)

try:
    from jsonschema.formal_verification import analyze_schema_equivalence
    print("✓ Successfully imported analyze_schema_equivalence")
except ImportError as e:
    print(f"✗ Failed to import analyze_schema_equivalence: {e}")
    sys.exit(1)

try:
    from jsonschema.formal_verification import validate_schema_rules
    print("✓ Successfully imported validate_schema_rules")
except ImportError as e:
    print(f"✗ Failed to import validate_schema_rules: {e}")
    sys.exit(1)

try:
    from jsonschema.formal_verification import FormalVerificationEngine
    print("✓ Successfully imported FormalVerificationEngine")
except ImportError as e:
    print(f"✗ Failed to import FormalVerificationEngine: {e}")
    sys.exit(1)

try:
    from jsonschema.formal_verification import SymbolicState
    print("✓ Successfully imported SymbolicState")
except ImportError as e:
    print(f"✗ Failed to import SymbolicState: {e}")
    sys.exit(1)

try:
    from jsonschema.formal_verification import ConstraintType
    print("✓ Successfully imported ConstraintType")
except ImportError as e:
    print(f"✗ Failed to import ConstraintType: {e}")
    sys.exit(1)

# Test with a simple schema
print("\nTesting formal verification functionality...")

try:
    schema = {
        "type": "object",
        "properties": {
            "age": {"type": "integer", "minimum": 0, "maximum": 120}
        },
        "required": ["age"]
    }
    result = analyze_schema_consistency(schema, "draft7")
    print(f"✓ Analyze schema consistency returned: {result}")
    if result["valid"]:
        print("  Schema is valid")
    else:
        print("  Schema is invalid")
except Exception as e:
    print(f"✗ Failed to run analyze_schema_consistency: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\nAll tests passed! ✅")
