#!/usr/bin/env python3
"""
Test import and basic functionality of the formal verification engine
"""
import sys
import os

# Add the project root to Python path
sys.path.insert(0, os.path.abspath('.'))

print("Testing import of formal verification module...")
try:
    from jsonschema import analyze_schema_consistency
    print("✓ Successfully imported analyze_schema_consistency")
    
    # Test with a simple schema
    schema = {
        "type": "object",
        "properties": {
            "age": {"type": "integer", "minimum": 0, "maximum": 120}
        },
        "required": ["age"]
    }
    
    print("Testing analyze_schema_consistency...")
    result = analyze_schema_consistency(schema, "draft7")
    print(f"Result: {result}")
    print("✓ Test completed successfully")
    
except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()
