"""
Symbolic execution for JSON Schema with proper logical constraint representation.
"""
import copy
from typing import Any, Dict, List, Set, Union, Optional
from dataclasses import dataclass
from enum import Enum


class ConstraintType(Enum):
    """Types of logical constraints."""
    EQUAL = "="
    NOT_EQUAL = "!="
    LESS_THAN = "<"
    LESS_EQUAL = "<="
    GREATER_THAN = ">"
    GREATER_EQUAL = ">="
    TYPE_CHECK = "type"
    REQUIRED = "required"
    PATTERN = "pattern"
    FORMAT = "format"
    ENUM = "enum"
    PROPERTIES = "properties"
    ADDITIONAL_PROPERTIES = "additionalProperties"
    ITEMS = "items"
    CONTAINS = "contains"
    ALL_OF = "allOf"
    ANY_OF = "anyOf"
    ONE_OF = "oneOf"
    IF_THEN_ELSE = "ifThenElse"


@dataclass
class Constraint:
    """Represents a single logical constraint."""
    type: ConstraintType
    path: List[Union[str, int]]
    left: Any
    right: Any = None
    operator: str = None
    description: str = None
    version: str = None

    def __str__(self):
        """Convert constraint to a readable string."""
        path_str = "[" + ".".join(map(str, self.path)) + "]"
        if self.type == ConstraintType.TYPE_CHECK:
            return f"{path_str}: type({self.left}) = {self.right}"
        elif self.type == ConstraintType.REQUIRED:
            return f"{path_str}: {self.left} is required"
        elif self.type in (ConstraintType.LESS_THAN, ConstraintType.LESS_EQUAL, 
                         ConstraintType.GREATER_THAN, ConstraintType.GREATER_EQUAL):
            return f"{path_str}: {self.left} {self.type.value} {self.right}"
        elif self.type == ConstraintType.EQUAL:
            return f"{path_str}: {self.left} == {self.right}"
        elif self.type == ConstraintType.NOT_EQUAL:
            return f"{path_str}: {self.left} != {self.right}"
        elif self.type == ConstraintType.ENUM:
            return f"{path_str}: {self.left} in {self.right}"
        elif self.type == ConstraintType.ALL_OF:
            return f"{path_str}: allOf({self.left})"
        elif self.type == ConstraintType.ANY_OF:
            return f"{path_str}: anyOf({self.left})"
        elif self.type == ConstraintType.ONE_OF:
            return f"{path_str}: oneOf({self.left})"
        else:
            return f"{path_str}: {self.type.value}({self.left}, {self.right})"


class SymbolicState:
    """
    Represents a symbolic state during execution of JSON Schema constraints.
    Tracks all logical constraints, path, and validity.
    """
    def __init__(self):
        self.path: List[Union[str, int]] = []  # Current path in the schema/instance
        self.constraints: List[Constraint] = []  # Collected logical constraints
        self.is_valid: bool = True  # Whether the current path is still logically consistent
        self.visited_refs: Set[str] = set()  # Track visited references to avoid loops
        self.schema_version: Optional[str] = None  # JSON Schema version
        self.variable_stack: List[str] = []  # Stack of current symbolic variables

    def copy(self) -> "SymbolicState":
        """Create a deep copy of the state."""
        new_state = SymbolicState()
        new_state.path = list(self.path)
        new_state.constraints = copy.deepcopy(self.constraints)
        new_state.is_valid = self.is_valid
        new_state.visited_refs = set(self.visited_refs)
        new_state.schema_version = self.schema_version
        new_state.variable_stack = list(self.variable_stack)
        return new_state

    def push_path(self, element: Union[str, int]) -> None:
        """Push a new element to the current path."""
        self.path.append(element)

    def pop_path(self) -> None:
        """Pop the last element from the current path."""
        if self.path:
            self.path.pop()

    def add_constraint(self, constraint: Constraint) -> None:
        """Add a new constraint to the state."""
        if self.is_valid:
            constraint.path = list(self.path)
            constraint.version = self.schema_version
            self.constraints.append(constraint)

    def mark_invalid(self, reason: str = None) -> None:
        """Mark the state as invalid."""
        self.is_valid = False

    def has_visited_ref(self, ref: str) -> bool:
        """Check if a reference has been visited."""
        return ref in self.visited_refs

    def mark_ref_visited(self, ref: str) -> None:
        """Mark a reference as visited."""
        self.visited_refs.add(ref)

    def get_current_variable(self) -> str:
        """Get the current variable at the end of the path."""
        if self.path:
            return ".".join(map(str, self.path))
        return "$"

    def __str__(self):
        """String representation of the state."""
        valid_str = "VALID" if self.is_valid else "INVALID"
        path_str = "." + ".".join(map(str, self.path))
        constraints_str = "\n  ".join(str(c) for c in self.constraints)
        return f"State {valid_str}{path_str}:\n  {constraints_str}"
