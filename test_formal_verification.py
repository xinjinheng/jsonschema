#!/usr/bin/env python3
"""
Test suite for the formal verification engine
"""
import json
import unittest

from jsonschema import analyze_schema_consistency, analyze_schema_equivalence, validate_schema_rules


class TestFormalVerification(unittest.TestCase):
    """Test formal verification engine functionality"""

    def test_consistent_schema(self):
        """Test that a consistent schema passes analysis"""
        schema = {
            "type": "object",
            "properties": {
                "age": {"type": "integer", "minimum": 0, "maximum": 120}
            },
            "required": ["age"]
        }

        result = analyze_schema_consistency(schema, "draft7")
        self.assertTrue(result["valid"])
        self.assertEqual(len(result["consistency_issues"]), 0)
        self.assertEqual(len(result["redundancies"]), 0)

    def test_inconsistent_allof(self):
        """Test detection of inconsistent allOf clauses"""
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
        self.assertTrue(result["valid"])
        self.assertGreater(len(result["consistency_issues"]), 0)

    def test_redundant_allof(self):
        """Test detection of redundant allOf clauses"""
        schema = {
            "type": "object",
            "properties": {
                "age": {
                    "allOf": [
                        {"type": "integer"},
                        {"type": "integer", "minimum": 0},
                        {"type": "integer", "minimum": 0, "maximum": 120}
                    ]
                }
            }
        }

        result = analyze_schema_consistency(schema, "draft7")
        self.assertTrue(result["valid"])
        self.assertGreater(len(result["redundancies"]), 0)

    def test_inconsistent_ifthenelse(self):
        """Test detection of inconsistent if-then-else"""
        schema = {
            "type": "object",
            "properties": {
                "age": {"type": "integer"}
            },
            "if": {"properties": {"age": {"minimum": 18}}},
            "then": {"properties": {"age": {"maximum": 21}}},
            "else": {"properties": {"age": {"minimum": 22}}}
        }

        result = analyze_schema_consistency(schema, "draft7")
        self.assertTrue(result["valid"])
        # The engine should detect potential issues here

    def test_cross_version_equivalence(self):
        """Test cross-version schema equivalence"""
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
        self.assertTrue(result["valid"])
        self.assertGreater(len(result["semantic_changes"]), 0)
        self.assertEqual(result["equivalence"], "non-equivalent")

    def test_custom_rule_validation(self):
        """Test custom rule validation"""
        schema = {
            "type": "object",
            "properties": {
                "name": {"type": "string"}
            },
            "required": ["name", "age"]  # age is not in properties
        }

        rules = ["required_in_properties"]
        result = validate_schema_rules(schema, rules)
        self.assertFalse(result["valid"])
        self.assertGreater(len(result["violations"]), 0)

    def test_custom_rule_validation_pass(self):
        """Test custom rule validation passes when schema is correct"""
        schema = {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "age": {"type": "integer"}
            },
            "required": ["name", "age"]
        }

        rules = ["required_in_properties"]
        result = validate_schema_rules(schema, rules)
        self.assertTrue(result["valid"])
        self.assertEqual(len(result["violations"]), 0)


if __name__ == "__main__":
    unittest.main()
