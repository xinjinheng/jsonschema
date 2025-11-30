"""
Test script to capture error message.
"""
import sys
import traceback


try:
    from jsonschema import validate, Draft202012Validator
    from jsonschema._rulechain import RuleChainParser, RuleChainExecutionContext
    print("Imports successful!")
except Exception as e:
    print(f"Error: {e}")
    traceback.print_exc()
