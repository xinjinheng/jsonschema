"""
Formal Verification Engine for JSON Schema

This module provides formal verification capabilities for JSON Schema, including:
1. Logical consistency analysis for single schemas using symbolic execution
2. Semantic mapping and equivalence analysis for cross-version schemas
3. Custom rule validation using model checking
"""
from jsonschema.formal_verification.engine import (
    FormalVerificationEngine,
    SymbolicState,
    analyze_schema_consistency,
    analyze_schema_equivalence,
    validate_schema_rules,
)
from jsonschema.formal_verification.symbolic import ConstraintType

__all__ = [
    "FormalVerificationEngine",
    "SymbolicState",
    "ConstraintType",
    "analyze_schema_consistency",
    "analyze_schema_equivalence",
    "validate_schema_rules",
]
