# Enhanced Reference Resolution Error Handling for jsonschema

This document describes the enhanced reference resolution error handling mechanism implemented for the jsonschema library.

## Overview

The enhanced reference resolution system provides:
1.  **Granular exception types** for specific error scenarios
2.  **Configurable retry mechanism** with exponential backoff and jitter
3.  **Enhanced caching system** with ETag support and TTL management
4.  **Structured error context** with reference chains, tried paths, and actionable suggestions
5.  **Custom error handling** hooks for integration with logging or monitoring systems

## New Exception Types

A comprehensive set of exception types have been added to provide specific error information:

### ReferenceResolutionError (Base Class)
Base class for all reference resolution errors, providing:
- `reference_chain`: Complete chain of references being resolved
- `tried_paths`: List of paths attempted during resolution
- `response_code`: HTTP response code if applicable
- `suggestion`: Actionable suggestion for fixing the error
- `spec_reference`: Link to relevant JSON Schema specification section

### NetworkTimeoutError
Raised when a remote reference request times out (HTTP 408).

### InvalidURISyntaxError
Raised when a reference URI has invalid syntax (violates RFC 3986).

### PermissionDeniedError
Raised when access to a remote reference is denied (HTTP 403).

### ResourceNotFoundError
Raised when a remote reference resource is not found (HTTP 404).

### InvalidResponseError
Raised when a remote reference returns an invalid response (non-JSON or invalid schema).

### ServerError
Raised when a remote reference returns a server error (HTTP 5xx status codes).

### UnsupportedSchemeError
Raised when a reference uses an unsupported URI scheme (e.g., ftp://, s3:// without custom handlers).

### CacheMissError
Raised when a requested resource is not found in cache and cache-only mode is enabled.

## Configuration Options

### Retry Mechanism Configuration

```python
from jsonschema import RefResolver

resolver = RefResolver(
    base_uri="",
    referrer={},
    retry_enabled=True,
    retry_max_attempts=5,
    retry_initial_interval=0.5,
    retry_retry_on_exceptions=[NetworkTimeoutError, ServerError],
    retry_hook=lambda attempt, exc, delay: print(f"Retrying in {delay}s (attempt {attempt}) after {type(exc).__name__}"),
)
```

#### Retry Parameters
- `retry_enabled`: Enable/disable retry mechanism (default: True)
- `retry_max_attempts`: Maximum number of retry attempts (default: 3)
- `retry_initial_interval`: Initial retry interval in seconds (default: 1.0)
- `retry_retry_on_exceptions`: List of exception types that should trigger retries
- `retry_hook`: Hook function called before each retry attempt

### Cache Configuration

```python
resolver = RefResolver(
    base_uri="",
    referrer={},
    cache_remote=True,
    cache_max_size=2048,
    cache_ttl=7200,
    cache_use_etag=True,
)
```

#### Cache Parameters
- `cache_remote`: Enable/disable remote reference caching (default: True)
- `cache_max_size`: Maximum number of cache entries (default: 1024)
- `cache_ttl`: Time-to-live for cache entries in seconds (default: 3600)
- `cache_use_etag`: Enable ETag-based cache revalidation (default: True)

### HTTP Configuration

```python
resolver = RefResolver(
    base_uri="",
    referrer={},
    http_headers={
        "Authorization": "Bearer your_token_here",
        "User-Agent": "MyApp/1.0",
    },
)
```

#### HTTP Parameters
- `http_headers`: Custom HTTP headers to include in all remote requests

### Custom Error Handler

```python
def custom_error_handler(error):
    import logging
    logger = logging.getLogger("jsonschema")
    logger.error(f"Reference resolution failed: {error}", extra={
        "reference_chain": error.reference_chain,
        "response_code": error.response_code,
    })

resolver = RefResolver(
    base_uri="",
    referrer={},
    error_handler=custom_error_handler,
)
```

## Usage Examples

### Basic Usage with Enhanced Error Handling

```python
from jsonschema import RefResolver, exceptions

try:
    resolver = RefResolver("", {})
    schema = resolver.resolve("http://example.com/schema.json")
except exceptions.NetworkTimeoutError as e:
    print(f"Timeout error: {e}")
    print(f"Suggestion: {e.suggestion}")
except exceptions.ResourceNotFoundError as e:
    print(f"Resource not found: {e}")
    print(f"Reference chain: {' -> '.join(e.reference_chain)}")
except exceptions.ReferenceResolutionError as e:
    print(f"Reference resolution failed: {e}")
```

### Using Cache Management Interface

```python
# Clear specific cache entry
resolver.clear_cache("http://example.com/schema.json")

# Clear all cache entries
resolver.clear_cache()

# Get cache status
status = resolver.get_cache_status()
print(f"Cache entries: {status['entries']}")
print(f"Cache size: {status['size']} bytes")
print(f"Max cache size: {status['max_size']}")
```

### Retry Mechanism in Action

```python
# This will automatically retry on server errors with exponential backoff
resolver = RefResolver(
    "", {},
    retry_enabled=True,
    retry_max_attempts=3,
    retry_initial_interval=1.0
)

try:
    schema = resolver.resolve("http://unstable-api.example.com/schema.json")
except exceptions.ServerError as e:
    print(f"All retry attempts failed: {e}")
```

## Error Formatting

All enhanced exceptions provide detailed, human-readable error messages:

```
Connection timed out while fetching http://example.com/schema.json
Reference chain: http://example.com/main.json -> #/definitions/user
Tried paths: http://example.com/schema.json, http://backup.example.com/schema.json
Response code: 408
Suggestion: Increase timeout settings or check network connectivity.
Spec reference: https://json-schema.org/draft/2020-12/json-schema-core.html#section-8.3
```

## Integration with Existing Code

The enhanced system maintains full backward compatibility. Existing code will continue to work without modification, but can now catch specific exception types:

```python
# Legacy code still works
try:
    resolver.resolve("http://example.com/schema.json")
except exceptions.RefResolutionError as e:
    # This will catch all reference resolution errors
    pass

# New code can catch specific errors
try:
    resolver.resolve("http://example.com/schema.json")
except exceptions.PermissionDeniedError as e:
    # Handle authentication errors specifically
    pass
except exceptions.NetworkTimeoutError as e:
    # Handle timeout errors specifically
    pass
```

## Best Practices

1.  **Use specific exception types** to handle different error scenarios appropriately
2.  **Enable retries** for unstable network environments or unreliable APIs
3.  **Use custom HTTP headers** for authenticated APIs
4.  **Implement error handlers** to integrate with your application's logging system
5.  **Monitor cache status** to optimize cache settings for your use case
6.  **Follow JSON Schema specifications** when creating reference URIs

## Troubleshooting

### Common Issues

1.  **InvalidURISyntaxError**: Ensure URIs are properly URL-encoded and follow RFC 3986
2.  **PermissionDeniedError**: Verify authentication credentials and access permissions
3.  **ResourceNotFoundError**: Check that the resource exists at the specified URI
4.  **NetworkTimeoutError**: Increase retry interval or check network connectivity
5.  **ServerError**: The remote server is experiencing issues - try again later

### Debugging Tips

- Use the `reference_chain` attribute to trace the complete resolution path
- Check the `tried_paths` attribute to see all attempted resolution locations
- Implement a custom `error_handler` to log detailed error information
- Use the `retry_hook` to monitor retry attempts and delays
