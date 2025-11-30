"""
Simple test script to verify the rule chain extension is working.
"""
import jsonschema

# Test the extension with a simple schema
schema = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "$ruleChain": {
        "steps": [
            {
                "name": "validate_type",
                "schema": {"type": "object"}
            },
            {
                "name": "validate_name",
                "schema": {
                    "properties": {"name": {"type": "string"}},
                    "required": ["name"]
                }
            }
        ]
    }
}

# Test with valid data
data = {"name": "John Doe"}
try:
    jsonschema.validate(data, schema)
    print("✓ Valid data passed")
except Exception as e:
    print(f"✗ Valid data failed: {e}")

# Test with invalid data
data = {"age": 30}
try:
    jsonschema.validate(data, schema)
    print("✗ Invalid data passed (unexpected)")
except Exception as e:
    print(f"✓ Invalid data failed as expected: {e}")
