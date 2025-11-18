"""
Semantic mapping rules between JSON Schema versions
"""

SEMANTIC_MAPPINGS = {
    "draft7": {
        "exclusiveMinimum": {
            "type": "boolean",
            "description": "Whether the minimum value is exclusive (only boolean type in Draft 7)"
        },
        "exclusiveMaximum": {
            "type": "boolean",
            "description": "Whether the maximum value is exclusive (only boolean type in Draft 7)"
        },
        "$ref": {
            "description": "References another schema, which is merged with the current schema"
        },
        "contains": {
            "description": "Validates that at least one item in the array matches the schema"
        },
        "unevaluatedProperties": {
            "description": "Not supported in Draft 7",
            "supported": False
        },
        "dynamicRef": {
            "description": "Not supported in Draft 7",
            "supported": False
        },
        "if": {
            "description": "Condition schema for then/else",
            "type": "object"
        },
        "then": {
            "description": "Schema to use if 'if' is valid",
            "type": "object"
        },
        "else": {
            "description": "Schema to use if 'if' is invalid",
            "type": "object"
        },
        "allOf": {
            "description": "All schemas must be valid (logical AND)",
            "type": "array"
        },
        "anyOf": {
            "description": "At least one schema must be valid (logical OR)",
            "type": "array"
        },
        "oneOf": {
            "description": "Exactly one schema must be valid",
            "type": "array"
        },
        "properties": {
            "description": "Defines the properties allowed in an object",
            "type": "object"
        },
        "required": {
            "description": "List of required properties in an object",
            "type": "array"
        },
        "minimum": {
            "description": "Minimum numeric value",
            "type": ["number", "integer"]
        },
        "maximum": {
            "description": "Maximum numeric value",
            "type": ["number", "integer"]
        },
        "type": {
            "description": "Data type constraint",
            "type": ["string", "array"]
        },
        "items": {
            "description": "Schema for array items",
            "type": ["object", "array"]
        }
    },
    "draft2019-09": {
        "exclusiveMinimum": {
            "type": ["boolean", "number"],
            "description": "Either boolean or numeric value for exclusive minimum"
        },
        "exclusiveMaximum": {
            "type": ["boolean", "number"],
            "description": "Either boolean or numeric value for exclusive maximum"
        },
        "$ref": {
            "description": "References another schema, which is merged with the current schema"
        },
        "contains": {
            "description": "Validates that at least one item in the array matches the schema",
            "minContains": 1
        },
        "unevaluatedProperties": {
            "description": "Validates properties not evaluated by other keywords",
            "type": "object",
            "supported": True
        },
        "dynamicRef": {
            "description": "References another schema dynamically",
            "type": "string",
            "supported": True
        },
        "if": {
            "description": "Condition schema for then/else",
            "type": "object"
        },
        "then": {
            "description": "Schema to use if 'if' is valid",
            "type": "object"
        },
        "else": {
            "description": "Schema to use if 'if' is invalid",
            "type": "object"
        },
        "allOf": {
            "description": "All schemas must be valid (logical AND)",
            "type": "array"
        },
        "anyOf": {
            "description": "At least one schema must be valid (logical OR)",
            "type": "array"
        },
        "oneOf": {
            "description": "Exactly one schema must be valid",
            "type": "array"
        },
        "properties": {
            "description": "Defines the properties allowed in an object",
            "type": "object"
        },
        "required": {
            "description": "List of required properties in an object",
            "type": "array"
        },
        "minimum": {
            "description": "Minimum numeric value",
            "type": ["number", "integer"]
        },
        "maximum": {
            "description": "Maximum numeric value",
            "type": ["number", "integer"]
        },
        "type": {
            "description": "Data type constraint",
            "type": ["string", "array"]
        },
        "items": {
            "description": "Schema for array items",
            "type": ["object", "array"]
        },
        "minContains": {
            "description": "Minimum number of items that must match contains schema",
            "type": "integer"
        }
    },
    "draft2020-12": {
        "exclusiveMinimum": {
            "type": "number",
            "description": "Numeric value for exclusive minimum (boolean deprecated in Draft 2020-12)",
            "deprecated": ["boolean"]
        },
        "exclusiveMaximum": {
            "type": "number",
            "description": "Numeric value for exclusive maximum (boolean deprecated in Draft 2020-12)",
            "deprecated": ["boolean"]
        },
        "$ref": {
            "description": "References another schema, which is merged with the current schema"
        },
        "contains": {
            "description": "Validates that at least 'minContains' items and at most 'maxContains' items match",
            "minContains": 1,
            "maxContains": None
        },
        "unevaluatedProperties": {
            "description": "Validates properties not evaluated by other keywords",
            "type": "object",
            "supported": True
        },
        "dynamicRef": {
            "description": "References another schema dynamically",
            "type": "string",
            "supported": True
        },
        "if": {
            "description": "Condition schema for then/else",
            "type": "object"
        },
        "then": {
            "description": "Schema to use if 'if' is valid",
            "type": "object"
        },
        "else": {
            "description": "Schema to use if 'if' is invalid",
            "type": "object"
        },
        "allOf": {
            "description": "All schemas must be valid (logical AND)",
            "type": "array"
        },
        "anyOf": {
            "description": "At least one schema must be valid (logical OR)",
            "type": "array"
        },
        "oneOf": {
            "description": "Exactly one schema must be valid",
            "type": "array"
        },
        "properties": {
            "description": "Defines the properties allowed in an object",
            "type": "object"
        },
        "required": {
            "description": "List of required properties in an object",
            "type": "array"
        },
        "minimum": {
            "description": "Minimum numeric value",
            "type": ["number", "integer"]
        },
        "maximum": {
            "description": "Maximum numeric value",
            "type": ["number", "integer"]
        },
        "type": {
            "description": "Data type constraint",
            "type": ["string", "array"]
        },
        "items": {
            "description": "Schema for array items",
            "type": ["object", "array"]
        },
        "minContains": {
            "description": "Minimum number of items that must match contains schema",
            "type": "integer"
        },
        "maxContains": {
            "description": "Maximum number of items that must match contains schema",
            "type": "integer"
        },
        "unevaluatedItems": {
            "description": "Validates items not evaluated by other keywords",
            "type": "object",
            "supported": True
        }
    }
}
