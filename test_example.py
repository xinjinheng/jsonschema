#!/usr/bin/env python3
"""
Test example for formal verification engine
"""
import sys
import os

# Add the project root to Python path
sys.path.insert(0, os.path.abspath('.'))

from jsonschema.formal_verification.engine import FormalVerificationEngine

def test_consistent_schema():
    print("Testing consistent schema...")
    schema = {
        "type": "object",
        "properties": {
            "age": {"type": "integer", "minimum": 0, "maximum": 120}
        },
        "required": ["age"]
    }

    engine = FormalVerificationEngine()
    result = engine.analyze_single_schema(schema, "draft7")
    print(f"Valid: {result['valid']}")
    print(f"Consistency issues: {result['consistency_issues']}")
    print(f"Redundancies: {result['redundancies']}")
    print()


def test_inconsistent_allof():
    print("Testing inconsistent allOf...")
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

    engine = FormalVerificationEngine()
    result = engine.analyze_single_schema(schema, "draft7")
    print(f"Valid: {result['valid']}")
    print(f"Consistency issues: {result['consistency_issues']}")
    print(f"Redundancies: {result['redundancies']}")
    print()


def test_cross_version():
    print("Testing cross-version equivalence...")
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

    new_schema = {
        "type": "object",
        "properties": {
            "age": {
                "type": "number",
                "exclusiveMinimum": 18
            }
        }
    }

    engine = FormalVerificationEngine()
    result = engine.analyze_cross_version(old_schema, "draft7", new_schema, "draft2020-12")
    print(f"Valid: {result['valid']}")
    print(f"Semantic changes: {result['semantic_changes']}")
    print(f"Equivalence: {result['equivalence']}")
    print()


def test_custom_rules():
    print("Testing custom rules...")
    schema = {
        "type": "object",
        "properties": {
            "name": {"type": "string"}
        },
        "required": ["name", "age"]
    }

    engine = FormalVerificationEngine()
    result = engine.validate_custom_rules(schema, ["required_in_properties"])
    print(f"Valid: {result['valid']}")
    print(f"Violations: {result['violations']}")
    print()


if __name__ == "__main__":
    test_consistent_schema()
    test_inconsistent_allof()
    test_cross_version()
    test_custom_rules()
    print("All tests completed!")
