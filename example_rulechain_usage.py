"""
Example usage of the rule chain extension for jsonschema.
"""
from jsonschema import validate, ValidationError


def example_simple_rule_chain():
    """Example of a simple rule chain."""
    print("=== Simple Rule Chain ===")
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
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
                        "required": ["name"],
                        "errorMessage": "Name is required and must be a string"
                    }
                },
                {
                    "name": "validate_age",
                    "schema": {"properties": {"age": {"type": "integer", "minimum": 0}}}
                }
            ]
        }
    }

    # Test valid data
    valid_data = {"name": "John Doe", "age": 30}
    try:
        validate(valid_data, schema)
        print("✓ Valid data passed")
    except ValidationError as e:
        print(f"✗ Valid data failed: {e}")

    # Test invalid data (missing name)
    invalid_data = {"age": 30}
    try:
        validate(invalid_data, schema)
        print("✗ Invalid data passed (unexpected)")
    except ValidationError as e:
        print(f"✓ Invalid data failed as expected: {e.message}")

    # Test invalid data (wrong type)
    invalid_data_2 = {"name": "John Doe", "age": "thirty"}
    try:
        validate(invalid_data_2, schema)
        print("✗ Invalid data 2 passed (unexpected)")
    except ValidationError as e:
        print(f"✓ Invalid data 2 failed as expected: {e.message}")

    print()


def example_condition_rule_chain():
    """Example of a rule chain with conditions."""
    print("=== Condition Rule Chain ===")
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$ruleChain": {
            "steps": [
                {
                    "name": "validate_type",
                    "schema": {"type": "object"}
                },
                {
                    "name": "check_age",
                    "condition": {"properties": {"age": {"minimum": 18}}},
                    "then": {
                        "schema": {"properties": {"driverLicense": {"type": "string"}}, "required": ["driverLicense"]}
                    },
                    "else": {
                        "schema": {"properties": {"parentConsent": {"type": "boolean"}}, "required": ["parentConsent"]}
                    }
                }
            ]
        }
    }

    # Test adult data
    adult_data = {"name": "John Doe", "age": 25, "driverLicense": "ABC123"}
    try:
        validate(adult_data, schema)
        print("✓ Adult data passed")
    except ValidationError as e:
        print(f"✗ Adult data failed: {e}")

    # Test minor data
    minor_data = {"name": "Jane Doe", "age": 16, "parentConsent": True}
    try:
        validate(minor_data, schema)
        print("✓ Minor data passed")
    except ValidationError as e:
        print(f"✗ Minor data failed: {e}")

    # Test minor without consent
    minor_no_consent = {"name": "Jane Doe", "age": 16}
    try:
        validate(minor_no_consent, schema)
        print("✗ Minor without consent passed (unexpected)")
    except ValidationError as e:
        print(f"✓ Minor without consent failed as expected: {e.message}")

    print()


def example_loop_rule_chain():
    """Example of a rule chain with loops."""
    print("=== Loop Rule Chain ===")
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$ruleChain": {
            "steps": [
                {
                    "name": "validate_type",
                    "schema": {"type": "object"}
                },
                {
                    "name": "validate_children",
                    "loop": {
                        "items": "children",
                        "each": {
                            "schema": {
                                "properties": {"name": {"type": "string"}, "age": {"type": "integer"}},
                                "required": ["name"],
                                "errorMessage": "Child must have a name"
                            }
                        }
                    }
                }
            ]
        }
    }

    # Test valid data
    valid_data = {
        "name": "John Doe",
        "children": [
            {"name": "Jane", "age": 10},
            {"name": "Jack", "age": 8}
        ]
    }
    try:
        validate(valid_data, schema)
        print("✓ Valid data passed")
    except ValidationError as e:
        print(f"✗ Valid data failed: {e}")

    # Test invalid data (child without name)
    invalid_data = {
        "name": "John Doe",
        "children": [
            {"age": 10},  # Missing name
            {"name": "Jack", "age": 8}
        ]
    }
    try:
        validate(invalid_data, schema)
        print("✗ Invalid data passed (unexpected)")
    except ValidationError as e:
        print(f"✓ Invalid data failed as expected: {e.message}")

    print()


def example_nested_rule_chain():
    """Example of a rule chain with nested chains."""
    print("=== Nested Rule Chain ===")
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$ruleChain": {
            "steps": [
                {
                    "name": "validate_person",
                    "ruleChain": {
                        "steps": [
                            {"name": "validate_name", "schema": {"properties": {"name": {"type": "string"}}, "required": ["name"]}},
                            {"name": "validate_age", "schema": {"properties": {"age": {"type": "integer", "minimum": 0}}}}
                        ]
                    }
                },
                {
                    "name": "validate_address",
                    "ruleChain": {
                        "steps": [
                            {"name": "validate_street", "schema": {"properties": {"street": {"type": "string"}}, "required": ["street"]}},
                            {"name": "validate_city", "schema": {"properties": {"city": {"type": "string"}}, "required": ["city"]}}
                        ]
                    }
                }
            ]
        }
    }

    # Test valid data
    valid_data = {
        "name": "John Doe",
        "age": 30,
        "street": "123 Main St",
        "city": "Anytown"
    }
    try:
        validate(valid_data, schema)
        print("✓ Valid data passed")
    except ValidationError as e:
        print(f"✗ Valid data failed: {e}")

    # Test invalid data (missing city)
    invalid_data = {
        "name": "John Doe",
        "age": 30,
        "street": "123 Main St"
    }
    try:
        validate(invalid_data, schema)
        print("✗ Invalid data passed (unexpected)")
    except ValidationError as e:
        print(f"✓ Invalid data failed as expected: {e.message}")

    print()


if __name__ == "__main__":
    print("Rule Chain Extension for jsonschema - Examples")
    print("=" * 50)
    print()

    example_simple_rule_chain()
    example_condition_rule_chain()
    example_loop_rule_chain()
    example_nested_rule_chain()

    print("All examples completed!")
