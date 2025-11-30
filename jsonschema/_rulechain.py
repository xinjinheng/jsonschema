"""
Rule chain extension for jsonschema library.
"""
from __future__ import annotations

import json
import logging
import re
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Literal, TypeVar

from jsonschema import exceptions, _utils
from jsonschema.protocols import Validator

# Configure logger
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Create formatter
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')

# Create console handler and set level to debug
ch = logging.StreamHandler()
ch.setLevel(logging.DEBUG)
ch.setFormatter(formatter)

# Add ch to logger
logger.addHandler(ch)


RuleChain = Mapping[str, Any]
ValidationResult = tuple[bool, list[exceptions.ValidationError]]


class RuleChainExecutionContext:
    """
    Context for executing rule chains.
    """
    def __init__(
        self,
        validator: Validator,
        instance: Any,
        schema: Mapping[str, Any],
        variables: Mapping[str, Any] | None = None,
    ):
        self.validator = validator
        self.instance = instance
        self.schema = schema
        self.variables = variables or {}
        self.execution_trace: list[dict[str, Any]] = []
        
    def add_trace(self, step_name: str, input: Any, output: Any, success: bool) -> None:
        """Add a step to the execution trace."""
        self.execution_trace.append({
            "step_name": step_name,
            "input": input,
            "output": output,
            "success": success,
        })


class RuleChainParser:
    """
    Parser for rule chain configurations.
    """
    @staticmethod
    def parse(rule_chain_config: RuleChain) -> Callable[[RuleChainExecutionContext], ValidationResult]:
        """Parse a rule chain configuration into an executable function."""
        logger.debug(f"Parsing rule chain: {rule_chain_config}")
        
        # Parse the main rule steps
        if "steps" not in rule_chain_config:
            raise ValueError("Rule chain must contain 'steps' field")
        
        steps = rule_chain_config["steps"]
        if not isinstance(steps, Sequence):
            raise ValueError("'steps' must be a sequence")
        
        # Create executable function
        def execute_rule_chain(context: RuleChainExecutionContext) -> ValidationResult:
            logger.debug(f"Executing rule chain with instance: {context.instance}")
            errors = []
            
            for step in steps:
                step_name = step.get("name", f"step_{len(context.execution_trace) + 1}")
                logger.debug(f"Executing step: {step_name}")
                
                # Handle different step types
                if "schema" in step:
                    # Schema validation step
                    result, step_errors = RuleChainParser._execute_schema_step(
                        context, step_name, step["schema"]
                    )
                elif "condition" in step:
                    # Condition step
                    result, step_errors = RuleChainParser._execute_condition_step(
                        context, step_name, step
                    )
                elif "loop" in step:
                    # Loop step
                    result, step_errors = RuleChainParser._execute_loop_step(
                        context, step_name, step["loop"]
                    )
                elif "ruleChain" in step:
                    # Nested rule chain step
                    result, step_errors = RuleChainParser._execute_nested_rule_chain_step(
                        context, step_name, step["ruleChain"]
                    )
                else:
                    raise ValueError(f"Unknown step type: {step}")
                
                errors.extend(step_errors)
                
                # Add to trace
                context.add_trace(
                    step_name=step_name,
                    input=context.instance,
                    output=step_errors,
                    success=result
                )
                
                # Stop on failure if "continueOnFailure" is False or not specified
                if not step.get("continueOnFailure", False) and not result:
                    logger.debug(f"Step {step_name} failed, stopping execution")
                    break
            
            return len(errors) == 0, errors
        
        return execute_rule_chain
    
    @staticmethod
    def _execute_schema_step(
        context: RuleChainExecutionContext,
        step_name: str,
        schema: Mapping[str, Any]
    ) -> ValidationResult:
        """Execute a schema validation step."""
        logger.debug(f"Executing schema validation step: {step_name}")
        errors = list(context.validator.iter_errors(context.instance, schema))
        
        # Apply custom error message if provided
        if "errorMessage" in schema:
            for i, error in enumerate(errors):
                error.message = RuleChainParser._replace_variables(
                    schema["errorMessage"], context.variables
                )
        
        return len(errors) == 0, errors
    
    @staticmethod
    def _execute_condition_step(
        context: RuleChainExecutionContext,
        step_name: str,
        step: Mapping[str, Any]
    ) -> ValidationResult:
        """Execute a condition step."""
        logger.debug(f"Executing condition step: {step_name}")
        
        condition = step["condition"]
        if not isinstance(condition, Mapping):
            raise ValueError("Condition must be a schema")
        
        # Evaluate condition
        condition_errors = list(context.validator.iter_errors(context.instance, condition))
        condition_met = len(condition_errors) == 0
        
        # Execute appropriate branch
        errors = []
        if condition_met and "then" in step:
            logger.debug(f"Condition met, executing 'then' branch")
            then_step = step["then"]
            result, then_errors = RuleChainParser._execute_step(
                context, f"{step_name}_then", then_step
            )
            errors.extend(then_errors)
        elif not condition_met and "else" in step:
            logger.debug(f"Condition not met, executing 'else' branch")
            else_step = step["else"]
            result, else_errors = RuleChainParser._execute_step(
                context, f"{step_name}_else", else_step
            )
            errors.extend(else_errors)
        else:
            # No branch to execute
            result = True
        
        return result, errors
    
    @staticmethod
    def _execute_loop_step(
        context: RuleChainExecutionContext,
        step_name: str,
        loop_config: Mapping[str, Any]
    ) -> ValidationResult:
        """Execute a loop step."""
        logger.debug(f"Executing loop step: {step_name}")
        
        if "each" not in loop_config:
            raise ValueError("Loop must contain 'each' field")
        
        each_schema = loop_config["each"]
        if not isinstance(each_schema, Mapping):
            raise ValueError("'each' must be a schema")
        
        # Get the items to loop over
        if "items" in loop_config:
            items = RuleChainParser._get_value_from_path(context.instance, loop_config["items"])
        else:
            items = context.instance
        
        if not isinstance(items, Sequence):
            logger.debug(f"Items is not a sequence, skipping loop")
            return True, []
        
        errors = []
        for i, item in enumerate(items):
            logger.debug(f"Executing loop iteration {i}")
            
            # Create sub-context for the item
            sub_context = RuleChainExecutionContext(
                validator=context.validator,
                instance=item,
                schema=context.schema,
                variables=context.variables.copy()
            )
            sub_context.variables["index"] = i
            
            result, item_errors = RuleChainParser._execute_step(
                sub_context, f"{step_name}_iter_{i}", each_schema
            )
            errors.extend(item_errors)
            
            # Stop loop on failure if "breakOnFailure" is True
            if loop_config.get("breakOnFailure", False) and not result:
                logger.debug(f"Loop iteration {i} failed, breaking loop")
                break
        
        return len(errors) == 0, errors
    
    @staticmethod
    def _execute_nested_rule_chain_step(
        context: RuleChainExecutionContext,
        step_name: str,
        nested_rule_chain: RuleChain
    ) -> ValidationResult:
        """Execute a nested rule chain step."""
        logger.debug(f"Executing nested rule chain step: {step_name}")
        
        # Parse and execute the nested rule chain
        nested_executor = RuleChainParser.parse(nested_rule_chain)
        result, errors = nested_executor(context)
        
        return result, errors
    
    @staticmethod
    def _execute_step(
        context: RuleChainExecutionContext,
        step_name: str,
        step: Any
    ) -> ValidationResult:
        """Execute a single step."""
        if isinstance(step, Mapping):
            if "steps" in step:
                # It's a rule chain
                return RuleChainParser._execute_nested_rule_chain_step(
                    context, step_name, step
                )
            else:
                # It's a schema
                return RuleChainParser._execute_schema_step(
                    context, step_name, step
                )
        else:
            raise ValueError(f"Unknown step type: {step}")
    
    @staticmethod
    def _get_value_from_path(instance: Any, path: str) -> Any:
        """Get a value from an instance using a path."""
        parts = path.split(".")
        value = instance
        
        for part in parts:
            if isinstance(value, Mapping) and part in value:
                value = value[part]
            elif isinstance(value, Sequence) and part.isdigit():
                index = int(part)
                if 0 <= index < len(value):
                    value = value[index]
                else:
                    return None
            else:
                return None
        
        return value
    
    @staticmethod
    def _replace_variables(template: str, variables: Mapping[str, Any]) -> str:
        """Replace variables in a template string."""
        pattern = r"\$\{([^}]+)}"
        return re.sub(pattern, lambda m: str(variables.get(m.group(1), m.group(0))), template)


def rule_chain(validator: Validator, rule_chain_config: RuleChain, instance: Any, schema: Mapping[str, Any]) -> None:
    """
    Validate an instance using a rule chain.
    """
    logger.debug(f"Validating instance with rule chain: {instance}")
    
    # Parse the rule chain
    try:
        executor = RuleChainParser.parse(rule_chain_config)
    except ValueError as e:
        raise exceptions.ValidationError(f"Invalid rule chain configuration: {e}") from e
    
    # Create execution context
    context = RuleChainExecutionContext(
        validator=validator,
        instance=instance,
        schema=schema
    )
    
    # Execute the rule chain
    success, errors = executor(context)
    
    # Log execution trace
    logger.debug(f"Execution trace: {context.execution_trace}")
    
    # Yield errors
    for error in errors:
        yield error
