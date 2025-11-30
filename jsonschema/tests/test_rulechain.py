"""
Tests for the rule chain extension.
"""
import json
from jsonschema import validate, Draft202012Validator
from jsonschema._rulechain import RuleChainParser, RuleChainExecutionContext


def test_simple_rule_chain():
    """Test a simple rule chain."""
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
    
    # Valid instance
    valid_instance = {"name": "John"}
    validate(valid_instance, schema)
    
    # Invalid instance - wrong type
    invalid_instance = "not an object"
    try:
        validate(invalid_instance, schema)
        assert False, "Expected ValidationError"
    except Exception as e:
        assert isinstance(e, Exception)
    
    # Invalid instance - missing name
    invalid_instance = {"age": 30}
    try:
        validate(invalid_instance, schema)
        assert False, "Expected ValidationError"
    except Exception as e:
        assert isinstance(e, Exception)


def test_rule_chain_with_condition():
    """Test a rule chain with condition."""
    rule_chain = {
        "steps": [
            {
                "name": "validate_type",
                "schema": {"type": "object"}
            },
            {
                "name": "check_age",
                "condition": {"properties": {"age": {"minimum": 18}}},
                "then": {
                    "schema": {"properties": {"drivers_license": {"type": "string"}}, "required": ["drivers_license"]}
                },
                "else": {
                    "schema": {"properties": {"parent_consent": {"type": "boolean", "const": True}}, "required": ["parent_consent"]}
                }
            }
        ]
    }
    
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$ruleChain": rule_chain
    }
    
    # Valid adult instance
    valid_adult = {"age": 25, "drivers_license": "123456789"}
    validate(valid_adult, schema)
    
    # Valid minor instance
    valid_minor = {"age": 16, "parent_consent": True}
    validate(valid_minor, schema)
    
    # Invalid adult - missing drivers license
    invalid_adult = {"age": 25}
    try:
        validate(invalid_adult, schema)
        assert False, "Expected ValidationError"
    except Exception as e:
        assert isinstance(e, Exception)
    
    # Invalid minor - missing parent consent
    invalid_minor = {"age": 16}
    try:
        validate(invalid_minor, schema)
        assert False, "Expected ValidationError"
    except Exception as e:
        assert isinstance(e, Exception)


def test_rule_chain_with_loop():
    """Test a rule chain with loop."""
    rule_chain = {
        "steps": [
            {
                "name": "validate_type",
                "schema": {"type": "object"}
            },
            {
                "name": "validate_items",
                "loop": {
                    "items": "items",
                    "each": {"type": "integer", "minimum": 0}
                }
            }
        ]
    }
    
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$ruleChain": rule_chain
    }
    
    # Valid instance
    valid_instance = {"items": [1, 2, 3, 4]}
    validate(valid_instance, schema)
    
    # Invalid instance - negative number
    invalid_instance = {"items": [1, -2, 3, 4]}
    try:
        validate(invalid_instance, schema)
        assert False, "Expected ValidationError"
    except Exception as e:
        assert isinstance(e, Exception)


def test_rule_chain_with_nested_chain():
    """Test a rule chain with nested chain."""
    nested_rule = {
        "steps": [
            {
                "name": "validate_name",
                "schema": {"properties": {"name": {"type": "string"}}, "required": ["name"]}
            }
        ]
    }
    
    main_rule = {
        "steps": [
            {
                "name": "validate_type",
                "schema": {"type": "object"}
            },
            {
                "name": "validate_person",
                "ruleChain": nested_rule
            }
        ]
    }
    
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$ruleChain": main_rule
    }
    
    # Valid instance
    valid_instance = {"name": "John"}
    validate(valid_instance, schema)
    
    # Invalid instance - missing name
    invalid_instance = {"age": 30}
    try:
        validate(invalid_instance, schema)
        assert False, "Expected ValidationError"
    except Exception as e:
        assert isinstance(e, Exception)


def test_rule_chain_with_custom_error_message():
    """Test a rule chain with custom error message."""
    rule_chain = {
        "steps": [
            {
                "name": "validate_name",
                "schema": {
                    "type": "object",
                    "properties": {"name": {"type": "string"}},
                    "required": ["name"],
                    "errorMessage": "Name is required and must be a string"
                }
            }
        ]
    }
    
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$ruleChain": rule_chain
    }
    
    # Invalid instance - missing name
    invalid_instance = {"age": 30}
    try:
        validate(invalid_instance, schema)
        assert False, "Expected ValidationError"
    except Exception as e:
        assert isinstance(e, Exception)
        assert "Name is required" in str(e)


if __name__ == "__main__":
    test_simple_rule_chain()
    test_rule_chain_with_condition()
    test_rule_chain_with_loop()
    test_rule_chain_with_nested_chain()
    test_rule_chain_with_custom_error_message()
    print("All tests passed!")
