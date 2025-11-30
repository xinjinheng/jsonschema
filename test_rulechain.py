"""
Simple test script for rule chain functionality.
"""
from jsonschema import validate, Draft202012Validator


# Test simple rule chain
rule_chain = {
    "steps": [
        {
            "name": "validate_type",
            "schema": {"type": "object"}
        },
        {
            "name": "validate_name",
            "schema": {"properties": {"name": {"type": "string"}}, "required": ["name"]}
        }
    ]
}

schema = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$ruleChain": rule_chain
}

# Test valid instance
try:
    valid_instance = {"name": "John"}
    validate(valid_instance, schema)
    print("Valid instance passed!")
except Exception as e:
    print(f"Valid instance failed: {e}")

# Test invalid instance
try:
    invalid_instance = {"age": 30}
    validate(invalid_instance, schema)
    print("Invalid instance passed (unexpected)!")
except Exception as e:
    print(f"Invalid instance failed as expected: {e}")
