"""
Main formal verification engine
"""
import copy
import itertools
from typing import Any, Dict, List, Set, Tuple, Union

from jsonschema import _keywords, exceptions, validators
from jsonschema._utils import Unset

from .symbolic import SymbolicState
from .semantic_mappings import SEMANTIC_MAPPINGS
from .custom_rules import CUSTOM_RULES


class FormalVerificationEngine:
    """
    Main engine for formal verification of JSON Schema.
    """
    def __init__(self):
        self.validator_registry = {
            "draft3": validators.Draft3Validator,
            "draft4": validators.Draft4Validator,
            "draft6": validators.Draft6Validator,
            "draft7": validators.Draft7Validator,
            "draft2019-09": validators.Draft201909Validator,
            "draft2020-12": validators.Draft202012Validator,
        }
        self.semantic_mappings = SEMANTIC_MAPPINGS
        self.custom_rules = CUSTOM_RULES

    def analyze_single_schema(self, schema: Dict[str, Any], version: str = "draft7") -> Dict[str, Any]:
        """
        Analyze a single schema for logical consistency using symbolic execution.
        """
        if version not in self.validator_registry:
            raise ValueError(f"Unsupported version: {version}")

        # Validate schema first
        validator_cls = self.validator_registry[version]
        try:
            validator_cls.check_schema(schema)
        except exceptions.SchemaError as e:
            return {
                "valid": False,
                "errors": [f"Invalid schema: {e}"],
                "consistency_issues": [],
                "redundancies": []
            }

        # Perform symbolic execution
        initial_state = SymbolicState()
        states = self._symbolic_execute(schema, initial_state, version)

        # Analyze results
        consistency_issues = self._detect_consistency_issues(states)
        redundancies = self._detect_redundancies(schema)

        return {
            "valid": True,
            "errors": [],
            "consistency_issues": consistency_issues,
            "redundancies": redundancies
        }

    def _symbolic_execute(self, schema: Dict[str, Any], state: SymbolicState, version: str) -> List[SymbolicState]:
        """
        Perform symbolic execution of the schema with proper logical constraint building.
        """
        from collections import deque

        state.schema_version = version
        states = []
        queue = deque([(schema, state)])

        while queue:
            current_schema, current_state = queue.popleft()

            if not current_state.is_valid:
                states.append(current_state)
                continue

            # Handle boolean schema
            if isinstance(current_schema, bool):
                if not current_schema:
                    current_state.mark_invalid("False schema")
                states.append(current_state)
                continue

            # Handle type constraint
            if "type" in current_schema:
                var = current_state.get_current_variable()
                type_val = current_schema["type"]
                if isinstance(type_val, list):
                    # AnyOf for multiple types
                    for t in type_val:
                        new_state = current_state.copy()
                        new_state.add_constraint(
                            Constraint(ConstraintType.TYPE_CHECK, [], var, t)
                        )
                        queue.append((current_schema, new_state))
                    continue  # Process other keywords in new states
                else:
                    # Single type check
                    current_state.add_constraint(
                        Constraint(ConstraintType.TYPE_CHECK, [], var, type_val)
                    )

            # Handle numeric constraints
            if "type" in current_schema and current_schema["type"] in ("number", "integer"):
                var = current_state.get_current_variable()
                numeric_constraints = []
                
                # Minimum constraints
                if "minimum" in current_schema:
                    min_val = current_schema["minimum"]
                    if "exclusiveMinimum" in current_schema:
                        ex_min = current_schema["exclusiveMinimum"]
                        if isinstance(ex_min, bool) and ex_min:
                            numeric_constraints.append(Constraint(ConstraintType.GREATER_THAN, [], var, min_val))
                        elif isinstance(ex_min, (int, float)):
                            numeric_constraints.append(Constraint(ConstraintType.GREATER_THAN, [], var, ex_min))
                    else:
                        numeric_constraints.append(Constraint(ConstraintType.GREATER_EQUAL, [], var, min_val))
                
                # Maximum constraints
                if "maximum" in current_schema:
                    max_val = current_schema["maximum"]
                    if "exclusiveMaximum" in current_schema:
                        ex_max = current_schema["exclusiveMaximum"]
                        if isinstance(ex_max, bool) and ex_max:
                            numeric_constraints.append(Constraint(ConstraintType.LESS_THAN, [], var, max_val))
                        elif isinstance(ex_max, (int, float)):
                            numeric_constraints.append(Constraint(ConstraintType.LESS_THAN, [], var, ex_max))
                    else:
                        numeric_constraints.append(Constraint(ConstraintType.LESS_EQUAL, [], var, max_val))
                
                # Add all numeric constraints to current state
                for constraint in numeric_constraints:
                    current_state.add_constraint(constraint)

            # Handle string constraints
            if "type" in current_schema and current_schema["type"] == "string":
                var = current_state.get_current_variable()
                if "minLength" in current_schema:
                    current_state.add_constraint(
                        Constraint(ConstraintType.GREATER_EQUAL, [], f"len({var})", current_schema["minLength"])
                    )
                if "maxLength" in current_schema:
                    current_state.add_constraint(
                        Constraint(ConstraintType.LESS_EQUAL, [], f"len({var})", current_schema["maxLength"])
                    )
                if "pattern" in current_schema:
                    current_state.add_constraint(
                        Constraint(ConstraintType.PATTERN, [], var, current_schema["pattern"])
                    )

            # Handle properties
            if "properties" in current_schema:
                for prop_name, prop_schema in current_schema["properties"].items():
                    new_state = current_state.copy()
                    new_state.push_path(prop_name)
                    queue.append((prop_schema, new_state))
                    new_state.pop_path()

            # Handle required properties
            if "required" in current_schema:
                for prop_name in current_schema["required"]:
                    current_state.add_constraint(
                        Constraint(ConstraintType.REQUIRED, [], prop_name)
                    )

            # Handle allOf
            if "allOf" in current_schema:
                # For allOf, we need to combine all constraints
                combined_state = current_state.copy()
                all_valid = True
                
                for subschema in current_schema["allOf"]:
                    sub_states = self._symbolic_execute(subschema, combined_state.copy(), version)
                    valid_sub_states = [s for s in sub_states if s.is_valid]
                    
                    if not valid_sub_states:
                        all_valid = False
                        break
                    
                    # Merge constraints from the first valid sub-state
                    combined_state.constraints = valid_sub_states[0].constraints
                
                if all_valid:
                    states.append(combined_state)
                else:
                    invalid_state = combined_state.copy()
                    invalid_state.mark_invalid("allOf constraints conflict")
                    states.append(invalid_state)
                
                continue  # allOf already processed all subschemas

            # Handle anyOf
            if "anyOf" in current_schema:
                # For anyOf, each subschema creates a separate state
                for subschema in current_schema["anyOf"]:
                    sub_states = self._symbolic_execute(subschema, current_state.copy(), version)
                    states.extend(sub_states)
                continue

            # Handle oneOf
            if "oneOf" in current_schema:
                # For oneOf, each subschema must be valid on its own, but only one
                # This requires more complex analysis in consistency detection
                for i, subschema in enumerate(current_schema["oneOf"]):
                    new_state = current_state.copy()
                    new_state.add_constraint(
                        Constraint(ConstraintType.ONE_OF, [], i)
                    )
                    sub_states = self._symbolic_execute(subschema, new_state.copy(), version)
                    states.extend(sub_states)
                continue

            # Handle if-then-else
            if "if" in current_schema:
                # Create two branches: if true and if false
                if_schema = current_schema["if"]
                then_schema = current_schema.get("then", {})
                else_schema = current_schema.get("else", {})
                
                # True branch (if condition is met)
                true_state = current_state.copy()
                if_sub_states = self._symbolic_execute(if_schema, true_state.copy(), version)
                for state_after_if in if_sub_states:
                    if state_after_if.is_valid and then_schema:
                        then_sub_states = self._symbolic_execute(then_schema, state_after_if.copy(), version)
                        states.extend(then_sub_states)
                    elif state_after_if.is_valid:
                        states.append(state_after_if)
                
                # False branch (if condition is not met)
                false_state = current_state.copy()
                # Create a negated if condition (simplified)
                negated_state = false_state.copy()
                negated_state.add_constraint(
                    Constraint(ConstraintType.IF_THEN_ELSE, [], "if_false")
                )
                
                if else_schema:
                    else_sub_states = self._symbolic_execute(else_schema, negated_state.copy(), version)
                    states.extend(else_sub_states)
                else:
                    states.append(negated_state)
                
                continue

            # Handle enum
            if "enum" in current_schema:
                var = current_state.get_current_variable()
                current_state.add_constraint(
                    Constraint(ConstraintType.ENUM, [], var, current_schema["enum"])
                )

            # Handle array constraints
            if "type" in current_schema and current_schema["type"] == "array":
                var = current_state.get_current_variable()
                if "minItems" in current_schema:
                    current_state.add_constraint(
                        Constraint(ConstraintType.GREATER_EQUAL, [], f"len({var})", current_schema["minItems"])
                    )
                if "maxItems" in current_schema:
                    current_state.add_constraint(
                        Constraint(ConstraintType.LESS_EQUAL, [], f"len({var})", current_schema["maxItems"])
                    )
                if "items" in current_schema:
                    new_state = current_state.copy()
                    new_state.push_path(0)  # Symbolically represent first item
                    queue.append((current_schema["items"], new_state))
                    new_state.pop_path()

            # No more keywords to process, add final state
            states.append(current_state)

        return states

    def _schema_to_logic(self, schema: Dict[str, Any]) -> str:
        """
        Convert a schema fragment to a logical expression string.
        """
        if not schema:
            return "true"

        parts = []
        for keyword, value in schema.items():
            if keyword == "type":
                if isinstance(value, list):
                    parts.append(f"type in {{{', '.join(repr(t) for t in value)}}}")
                else:
                    parts.append(f"type == {repr(value)}")
            elif keyword == "minimum":
                parts.append(f"value >= {value}")
            elif keyword == "maximum":
                parts.append(f"value <= {value}")
            elif keyword == "exclusiveMinimum":
                parts.append(f"value > {value}")
            elif keyword == "exclusiveMaximum":
                parts.append(f"value < {value}")
            elif keyword == "enum":
                parts.append(f"value in {{{', '.join(repr(v) for v in value)}}}")
            elif keyword == "const":
                parts.append(f"value == {repr(value)}")
            elif keyword == "minLength":
                parts.append(f"length >= {value}")
            elif keyword == "maxLength":
                parts.append(f"length <= {value}")
            elif keyword == "pattern":
                parts.append(f"matches_pattern({repr(value)})")

        if not parts:
            return "true"
        return " && ".join(parts)

    def _detect_consistency_issues(self, states: List[SymbolicState]) -> List[str]:
        """
        Detect logical consistency issues from symbolic execution states.
        """
        issues = []
        
        for state in states:
            if not state.is_valid:
                issues.append(f"Path {state.path!r}: Inconsistent constraints detected")
                continue
            
            # Group constraints by type and variable
            num_constraints = []
            type_constraints = []
            enum_constraints = []
            
            for constraint in state.constraints:
                if constraint.type in (ConstraintType.GREATER_THAN, ConstraintType.GREATER_EQUAL,
                                      ConstraintType.LESS_THAN, ConstraintType.LESS_EQUAL):
                    num_constraints.append(constraint)
                elif constraint.type == ConstraintType.TYPE_CHECK:
                    type_constraints.append(constraint)
                elif constraint.type == ConstraintType.ENUM:
                    enum_constraints.append(constraint)
            
            # Check for numeric range conflicts
            if num_constraints:
                numeric_issues = self._check_numeric_conflicts(num_constraints, state.path)
                if numeric_issues:
                    issues.extend(numeric_issues)
            
            # Check for type conflicts
            if type_constraints:
                type_issues = self._check_type_conflicts(type_constraints, state.path)
                if type_issues:
                    issues.extend(type_issues)
            
            # Check for enum conflicts
            if enum_constraints:
                enum_issues = self._check_enum_conflicts(enum_constraints, state.path)
                if enum_issues:
                    issues.extend(enum_issues)
        
        return issues
    
    def _check_numeric_conflicts(self, constraints: List[Constraint], path) -> List[str]:
        """
        Check for conflicts in numeric constraints.
        """
        issues = []
        
        # Check for conflicts
        max_lower = -float('inf')  # The highest minimum constraint
        min_upper = float('inf')    # The lowest maximum constraint
        
        for constraint in constraints:
            if constraint.type in (ConstraintType.GREATER_THAN, ConstraintType.GREATER_EQUAL):
                if constraint.type == ConstraintType.GREATER_THAN:
                    bound = float(constraint.right) + 1e-9  # Add epsilon for exclusive
                else:
                    bound = float(constraint.right)
                if bound > max_lower:
                    max_lower = bound
            elif constraint.type in (ConstraintType.LESS_THAN, ConstraintType.LESS_EQUAL):
                if constraint.type == ConstraintType.LESS_THAN:
                    bound = float(constraint.right) - 1e-9  # Subtract epsilon for exclusive
                else:
                    bound = float(constraint.right)
                if bound < min_upper:
                    min_upper = bound
        
        if max_lower > min_upper:
            issues.append(f"Path {path!r}: Conflicting numeric ranges - no valid values exist")
        
        return issues
    
    def _check_type_conflicts(self, constraints: List[Constraint], path) -> List[str]:
        """
        Check for conflicts in type constraints.
        """
        issues = []
        
        types = {c.right for c in constraints}
        if len(types) > 1:
            issues.append(f"Path {path!r}: Conflicting type constraints - {types}")
        
        return issues
    
    def _check_enum_conflicts(self, constraints: List[Constraint], path) -> List[str]:
        """
        Check for conflicts in enum constraints.
        """
        issues = []
        
        if len(constraints) > 1:
            enum_sets = [set(c.right) for c in constraints]
            common_values = set.intersection(*enum_sets)
            if not common_values:
                issues.append(f"Path {path!r}: Conflicting enum constraints - no common values")
        
        return issues

    def _detect_redundancies(self, schema: Dict[str, Any]) -> List[str]:
        """
        Detect redundant constraints in the schema.
        """
        redundancies = []

        # Check for redundant allOf clauses
        if "allOf" in schema:
            allof = schema["allOf"]
            for i, subschema1 in enumerate(allof):
                for j, subschema2 in enumerate(allof):
                    if i >= j:
                        continue
                    # Simplified check: if one subschema is a subset of another
                    if self._is_subschema(subschema1, subschema2):
                        redundancies.append(f"Redundant allOf clause at index {j} (subset of index {i})")
                    elif self._is_subschema(subschema2, subschema1):
                        redundancies.append(f"Redundant allOf clause at index {i} (subset of index {j})")

        # Check for redundant type constraints
        if "type" in schema:
            type_val = schema["type"]
            if isinstance(type_val, list) and len(type_val) > 1:
                # Check if any type is redundant
                for i, t1 in enumerate(type_val):
                    for j, t2 in enumerate(type_val):
                        if i != j and t1 == t2:
                            redundancies.append(f"Redundant type {repr(t1)} in type list")

        return redundancies

    def _is_subschema(self, subschema1: Dict[str, Any], subschema2: Dict[str, Any]) -> bool:
        """
        Check if subschema1 is a subset of subschema2 (all constraints in 1 are satisfied by 2).
        """
        # Simplified implementation
        for key, value1 in subschema1.items():
            if key not in subschema2:
                continue
            value2 = subschema2[key]

            if key == "type":
                if isinstance(value1, list):
                    if not isinstance(value2, list):
                        value2 = [value2]
                    if not set(value1).issubset(set(value2)):
                        return False
                else:
                    if isinstance(value2, list):
                        if value1 not in value2:
                            return False
                    elif value1 != value2:
                        return False
            elif key == "minimum":
                if value1 > value2:
                    return False
            elif key == "exclusiveMinimum":
                if value1 >= value2:
                    return False
            elif key == "maximum":
                if value1 < value2:
                    return False
            elif key == "exclusiveMaximum":
                if value1 <= value2:
                    return False
            elif key == "minLength":
                if value1 > value2:
                    return False
            elif key == "maxLength":
                if value1 < value2:
                    return False

        return True

    def analyze_cross_version(self, old_schema: Dict[str, Any], old_version: str, new_schema: Dict[str, Any], new_version: str) -> Dict[str, Any]:
        """
        Analyze cross-version schema changes and generate semantic equivalence report.
        """
        # Validate both schemas
        for schema, version in [(old_schema, old_version), (new_schema, new_version)]:
            if version not in self.validator_registry:
                raise ValueError(f"Unsupported version: {version}")
            validator_cls = self.validator_registry[version]
            try:
                validator_cls.check_schema(schema)
            except exceptions.SchemaError as e:
                return {
                    "valid": False,
                    "errors": [f"Invalid schema for version {version}: {e}"],
                    "semantic_changes": [],
                    "equivalence": "unknown"
                }

        # Analyze semantic changes
        semantic_changes = self._detect_semantic_changes(old_schema, old_version, new_schema, new_version)

        # Determine equivalence
        equivalence = "equivalent"
        if semantic_changes:
            equivalence = "non-equivalent"

        return {
            "valid": True,
            "errors": [],
            "semantic_changes": semantic_changes,
            "equivalence": equivalence
        }

    def _detect_semantic_changes(self, old_schema: Dict[str, Any], old_version: str, new_schema: Dict[str, Any], new_version: str) -> List[str]:
        """
        Detect semantic changes between two versions of a schema.
        """
        changes = []

        # Normalize schemas (remove non-semantic fields)
        def normalize(schema: Dict[str, Any]) -> Dict[str, Any]:
            return {
                k: v for k, v in schema.items()
                if k not in ["$schema", "title", "description", "examples", "$id", "definitions"]
            }

        old_normalized = normalize(old_schema)
        new_normalized = normalize(new_schema)

        # Check for added/removed keywords
        old_keywords = set(old_normalized.keys())
        new_keywords = set(new_normalized.keys())

        added_keywords = new_keywords - old_keywords
        removed_keywords = old_keywords - new_keywords

        if added_keywords:
            changes.append(f"Added keywords: {', '.join(added_keywords)}")
        if removed_keywords:
            changes.append(f"Removed keywords: {', '.join(removed_keywords)}")

        # Check for keyword semantic changes
        common_keywords = old_keywords & new_keywords
        for keyword in common_keywords:
            old_value = old_normalized[keyword]
            new_value = new_normalized[keyword]

            if keyword in self.semantic_mappings:
                mapping = self.semantic_mappings[keyword]
                if old_version in mapping and new_version in mapping:
                    if mapping[old_version] != mapping[new_version]:
                        changes.append(f"Keyword '{keyword}' has semantic changes: {mapping['description']}")

            # Check for value changes
            if old_value != new_value:
                changes.append(f"Keyword '{keyword}' value changed: {old_value!r} -> {new_value!r}")

        return changes

    def validate_custom_rules(self, schema: Dict[str, Any], rules: List[str]) -> Dict[str, Any]:
        """
        Validate schema against custom formal rules using model checking.
        """
        violations = []

        for rule in rules:
            if rule not in self.custom_rules:
                raise ValueError(f"Unknown custom rule: {rule}")
            
            # Get the rule function and execute it
            rule_func = self.custom_rules[rule]
            violations.extend(rule_func(schema))

        return {
            "valid": len(violations) == 0,
            "violations": violations
        }


def analyze_schema_consistency(schema: Dict[str, Any], version: str = "draft7") -> Dict[str, Any]:
    """
    Convenience function for single schema consistency analysis.
    """
    engine = FormalVerificationEngine()
    return engine.analyze_single_schema(schema, version)


def analyze_schema_equivalence(old_schema: Dict[str, Any], old_version: str, new_schema: Dict[str, Any], new_version: str) -> Dict[str, Any]:
    """
    Convenience function for cross-version schema equivalence analysis.
    """
    engine = FormalVerificationEngine()
    return engine.analyze_cross_version(old_schema, old_version, new_schema, new_version)


def validate_schema_rules(schema: Dict[str, Any], rules: List[str]) -> Dict[str, Any]:
    """
    Convenience function for custom rule validation.
    """
    engine = FormalVerificationEngine()
    return engine.validate_custom_rules(schema, rules)
