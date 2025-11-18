# JSON Schema Formal Verification Engine

A powerful formal verification engine for JSON Schema that provides:

1. **Logical Consistency Analysis**: Detects hidden conflicts in schema constraints
2. **Cross-Version Semantic Analysis**: Analyzes schema changes between different JSON Schema versions
3. **Custom Rule Validation**: Enforces team or industry-specific schema guidelines

## Features

### 1. Single Schema Analysis
- Detects inconsistent constraints (e.g., conflicting allOf clauses)
- Identifies redundant constraints
- Checks for logical gaps in if-then-else structures
- Handles nested schemas and complex compositions

### 2. Cross-Version Analysis
- Supports JSON Schema Draft 7, 2019-09, and 2020-12
- Identifies semantic changes between versions
- Generates equivalence reports
- Handles keyword semantic shifts (e.g., exclusiveMinimum)

### 3. Custom Rule Validation
- Built-in rules for common best practices
- Extensible architecture for custom rules
- Model checking-based validation
- Supports recursive schema inspection

## Installation

```bash
pip install jsonschema[formal]
```

## Usage

### 1. Single Schema Consistency Analysis

```python
from jsonschema import analyze_schema_consistency

# Consistent schema
schema = {
    "type": "object",
    "properties": {
        "age": {"type": "integer", "minimum": 0, "maximum": 120}
    },
    "required": ["age"]
}

result = analyze_schema_consistency(schema, "draft7")
print(f"Consistent: {result['valid']}")
print(f"Issues: {result['consistency_issues']}")
print(f"Redundancies: {result['redundancies']}")
```

### 2. Inconsistent Schema Detection

```python
from jsonschema import analyze_schema_consistency

# Inconsistent schema with conflicting allOf clauses
schema = {
    "type": "object",
    "properties": {
        "age": {
            "allOf": [
                {"type": "integer", "minimum": 0},
                {"type": "integer", "maximum": 18},
                {"type": "integer", "minimum": 21}
            ]
        }
    }
}

result = analyze_schema_consistency(schema, "draft7")
print(f"Consistent: {result['valid']}")  # False
print(f"Issues: {result['consistency_issues']}")
# Output: ["Path []: Conflicting ranges - minimum 21 > maximum 18"]
```

### 3. Cross-Version Schema Analysis

```python
from jsonschema import analyze_schema_equivalence

# Draft 7 schema with boolean exclusiveMinimum
old_schema = {
    "type": "object",
    "properties": {
        "age": {
            "type": "number",
            "minimum": 18,
            "exclusiveMinimum": True
        }
    }
}

# Draft 2020-12 schema with numeric exclusiveMinimum
new_schema = {
    "type": "object",
    "properties": {
        "age": {
            "type": "number",
            "exclusiveMinimum": 18
        }
    }
}

result = analyze_schema_equivalence(old_schema, "draft7", new_schema, "draft2020-12")
print(f"Equivalent: {result['equivalence']}")  # non-equivalent
print(f"Changes: {result['semantic_changes']}")
```

### 4. Custom Rule Validation

```python
from jsonschema import validate_schema_rules

# Schema with a required field not in properties
schema = {
    "type": "object",
    "properties": {
        "name": {"type": "string"}
    },
    "required": ["name", "age"]  # age is missing from properties
}

rules = ["required_in_properties", "no_empty_allof"]
result = validate_schema_rules(schema, rules)
print(f"Valid: {result['valid']}")  # False
print(f"Violations: {result['violations']}")
# Output: ["Required fields not defined in properties: age"]
```

## Built-in Custom Rules

- `required_in_properties`: All required fields must be defined in properties
- `no_unevaluated_properties_conflict`: Avoid conflicts between unevaluatedProperties and additionalProperties
- `no_empty_allof`: No empty allOf clauses
- `no_duplicate_properties`: No duplicate property names
- `positive_maximum`: Maximum values should be positive (example rule)

## Architecture

The engine uses:

1. **Symbolic Execution**: For analyzing single schema consistency
2. **Semantic Mapping**: For cross-version schema analysis
3. **Model Checking**: For custom rule validation

### Symbolic Execution
- Traverses schema structure
- Builds logical constraints
- Detects conflicts and redundancies
- Handles recursive structures with state pruning

### Semantic Mapping
- Maintains version-specific keyword semantics
- Detects semantic shifts between versions
- Generates equivalence reports

### Model Checking
- Validates schema against formal rules
- Supports recursive schema inspection
- Provides clear violation messages

## Performance Optimization

- **State Pruning**: Avoids redundant symbolic states
- **Incremental Validation**: Only revalidate modified schema parts
- **Heuristic Analysis**: Prioritizes high-impact checks
- **Lazy Evaluation**: Defers complex checks when possible

## Future Enhancements

- Support for more JSON Schema keywords and versions
- Improved conflict detection algorithms
- Visualization of schema logic
- Integration with schema design tools
- Performance benchmarks and tuning
