"""
Custom formal rules for JSON Schema validation
"""
from typing import Any, Dict, List


def _check_required_in_properties(schema: Dict[str, Any]) -> List[str]:
    """
    Check that all required fields are defined in properties.
    Rule ID: required_in_properties
    """
    violations = []

    if "required" in schema and "properties" in schema:
        required_fields = set(schema["required"])
        properties = set(schema["properties"].keys())
        missing = required_fields - properties
        if missing:
            violations.append(f"Required fields not defined in properties: {', '.join(missing)}")

    # Recursively check nested schemas
    if "properties" in schema:
        for prop, subschema in schema["properties"].items():
            if isinstance(subschema, dict):
                nested_violations = _check_required_in_properties(subschema)
                for violation in nested_violations:
                    violations.append(f"In property '{prop}': {violation}")

    if "items" in schema and isinstance(schema["items"], dict):
        nested_violations = _check_required_in_properties(schema["items"])
        for violation in nested_violations:
            violations.append(f"In items schema: {violation}")

    if "additionalProperties" in schema and isinstance(schema["additionalProperties"], dict):
        nested_violations = _check_required_in_properties(schema["additionalProperties"])
        for violation in nested_violations:
            violations.append(f"In additionalProperties schema: {violation}")

    return violations


def _check_no_unevaluated_properties_conflict(schema: Dict[str, Any]) -> List[str]:
    """
    Check for potential conflicts with unevaluatedProperties.
    Rule ID: no_unevaluated_properties_conflict
    """
    violations = []

    # Check if unevaluatedProperties is used with additionalProperties
    if "unevaluatedProperties" in schema and "additionalProperties" in schema:
        violations.append("Using both unevaluatedProperties and additionalProperties may cause unexpected behavior")

    # Recursively check nested schemas
    if "properties" in schema:
        for prop, subschema in schema["properties"].items():
            if isinstance(subschema, dict):
                nested_violations = _check_no_unevaluated_properties_conflict(subschema)
                for violation in nested_violations:
                    violations.append(f"In property '{prop}': {violation}")

    if "items" in schema and isinstance(schema["items"], dict):
        nested_violations = _check_no_unevaluated_properties_conflict(schema["items"])
        for violation in nested_violations:
            violations.append(f"In items schema: {violation}")

    return violations


def _check_no_empty_allof(schema: Dict[str, Any]) -> List[str]:
    """
    Check that allOf clauses are not empty.
    Rule ID: no_empty_allof
    """
    violations = []

    if "allOf" in schema:
        if not schema["allOf"]:
            violations.append("Empty allOf clause is redundant")
        else:
            for i, subschema in enumerate(schema["allOf"]):
                if not subschema:
                    violations.append(f"Empty subschema in allOf at index {i}")

    # Recursively check nested schemas
    if "properties" in schema:
        for prop, subschema in schema["properties"].items():
            if isinstance(subschema, dict):
                nested_violations = _check_no_empty_allof(subschema)
                for violation in nested_violations:
                    violations.append(f"In property '{prop}': {violation}")

    if "items" in schema and isinstance(schema["items"], dict):
        nested_violations = _check_no_empty_allof(schema["items"])
        for violation in nested_violations:
            violations.append(f"In items schema: {violation}")

    return violations


def _check_no_duplicate_properties(schema: Dict[str, Any]) -> List[str]:
    """
    Check that there are no duplicate property names in schema.
    Rule ID: no_duplicate_properties
    """
    violations = []

    if "properties" in schema:
        properties = schema["properties"]
        seen = set()
        for prop in properties:
            if prop in seen:
                violations.append(f"Duplicate property name: {prop}")
            seen.add(prop)

    # Recursively check nested schemas
    if "properties" in schema:
        for prop, subschema in schema["properties"].items():
            if isinstance(subschema, dict):
                nested_violations = _check_no_duplicate_properties(subschema)
                for violation in nested_violations:
                    violations.append(f"In property '{prop}': {violation}")

    return violations


def _check_positive_maximum(schema: Dict[str, Any]) -> List[str]:
    """
    Check that maximum values are positive when appropriate (example rule).
    Rule ID: positive_maximum
    """
    violations = []

    if "maximum" in schema and "type" in schema:
        if schema["type"] == "number" or schema["type"] == "integer":
            if schema["maximum"] <= 0:
                violations.append(f"Maximum value should be positive, found {schema['maximum']}")

    # Recursively check nested schemas
    if "properties" in schema:
        for prop, subschema in schema["properties"].items():
            if isinstance(subschema, dict):
                nested_violations = _check_positive_maximum(subschema)
                for violation in nested_violations:
                    violations.append(f"In property '{prop}': {violation}")

    return violations


CUSTOM_RULES = {
    "required_in_properties": _check_required_in_properties,
    "no_unevaluated_properties_conflict": _check_no_unevaluated_properties_conflict,
    "no_empty_allof": _check_no_empty_allof,
    "no_duplicate_properties": _check_no_duplicate_properties,
    "positive_maximum": _check_positive_maximum,
}
