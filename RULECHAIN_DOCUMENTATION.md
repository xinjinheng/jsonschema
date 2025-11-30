# Rule Chain Extension for jsonschema

## Overview
The rule chain extension allows you to define complex validation logic as a sequence of steps, with support for conditions, loops, and nested chains.

## Usage
### Simple Rule Chain
```python
from jsonschema import validate

# Define a schema with a rule chain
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
            }
        ]
    }
}

# Test with valid data
valid_data = {"name": "John Doe"}
validate(valid_data, schema)  # Passes

# Test with invalid data
invalid_data = {"age": 30}
validate(invalid_data, schema)  # Raises ValidationError with "Name is required and must be a string"
```

### Condition Steps
```python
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
                "then": {"schema": {"properties": {"driverLicense": {"type": "string"}}, "required": ["driverLicense"]}},
                "else": {"schema": {"properties": {"parentConsent": {"type": "boolean"}}, "required": ["parentConsent"]}}
            }
        ]
    }
}
```

### Loop Steps
```python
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
                    "each": {"schema": {"properties": {"name": {"type": "string"}, "age": {"type": "integer"}}, "required": ["name"]}}
                }
            }
        ]
    }
}
```

### Nested Rule Chains
```python
schema = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$ruleChain": {
        "steps": [
            {
                "name": "validate_type",
                "schema": {"type": "object"}
            },
            {
                "name": "validate_person",
                "ruleChain": {
                    "steps": [
                        {"name": "validate_name", "schema": {"properties": {"name": {"type": "string"}}, "required": ["name"]}},
                        {"name": "validate_age", "schema": {"properties": {"age": {"type": "integer", "minimum": 0}}}},
                    ]
                }
            }
        ]
    }
}
```

## Configuration
### Step Types
1. **Schema Step**: Validates the instance against a JSON schema
2. **Condition Step**: Executes different steps based on a condition
3. **Loop Step**: Iterates over items and validates each
4. **Nested Rule Chain Step**: Executes a nested rule chain

### Step Options
- `name`: Optional name for the step
- `continueOnFailure`: If True, continues execution even if the step fails (default: False)
- `errorMessage`: Custom error message for schema validation steps

### Loop Options
- `items`: Path to the items to loop over (default: the instance itself)
- `breakOnFailure`: If True, breaks the loop on first failure (default: False)

## Implementation
The extension is implemented in `<mcfile name="_rulechain.py" path="d:\share\part-time\aicode-gsb\trae\jsonschema\jsonschema\_rulechain.py"></mcfile>` and integrated into the validators in `<mcfile name="validators.py" path="d:\share\part-time\aicode-gsb\trae\jsonschema\jsonschema\validators.py"></mcfile>`.

## Testing
Tests are available in `<mcfile name="test_rulechain.py" path="d:\share\part-time\aicode-gsb\trae\jsonschema\jsonschema\tests\test_rulechain.py"></mcfile>` and can be run with:
```bash
python -m pytest jsonschema/tests/test_rulechain.py -v
```
