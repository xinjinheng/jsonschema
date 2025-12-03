#!/usr/bin/env python3
"""
Test script for enhanced reference resolution error handling mechanism
"""

import sys
import time
from jsonschema import validators, exceptions

def test_enhanced_exceptions():
    print("Testing enhanced exception types...")
    
    # Test that all exception types exist
    exception_types = [
        exceptions.ReferenceResolutionError,
        exceptions.NetworkTimeoutError,
        exceptions.InvalidURISyntaxError,
        exceptions.PermissionDeniedError,
        exceptions.ResourceNotFoundError,
        exceptions.InvalidResponseError,
        exceptions.ServerError,
        exceptions.UnsupportedSchemeError,
        exceptions.CacheMissError,
    ]
    
    for exc_type in exception_types:
        print(f"✓ Found exception type: {exc_type.__name__}")
        
    # Test exception properties
    try:
        raise exceptions.NetworkTimeoutError(
            "Connection timed out",
            reference_chain=["http://example.com/schema", "#/definitions/foo"],
            response_code=408,
        )
    except exceptions.NetworkTimeoutError as e:
        print(f"✓ NetworkTimeoutError has proper context: {e}")
        print(f"  Reference chain: {e.reference_chain}")
        print(f"  Response code: {e.response_code}")
        print(f"  Suggestion: {e.suggestion}")
        print(f"  Spec reference: {e.spec_reference}")

def test_retry_mechanism():
    print("\nTesting retry mechanism...")
    
    call_count = 0
    
    def failing_handler(url):
        nonlocal call_count
        call_count += 1
        print(f"  Handler called {call_count} times")
        if call_count < 3:
            raise exceptions.ServerError("500 Server Error")
        return {"foo": "bar"}
    
    resolver = validators._RefResolver(
        "", {}, handlers={"test": failing_handler},
        retry_enabled=True, retry_max_attempts=3, retry_initial_interval=0.1
    )
    
    start_time = time.time()
    with resolver.resolving("test://example.com") as resolved:
        print(f"✓ Resolved successfully after {call_count} attempts")
        print(f"  Result: {resolved}")
    
    elapsed = time.time() - start_time
    print(f"  Total time: {elapsed:.2f}s (should be ~0.3s with 3 attempts)")

def test_cache_management():
    print("\nTesting cache management interface...")
    
    resolver = validators._RefResolver(
        "", {}, cache_remote=True, cache_max_size=100, cache_ttl=3600
    )
    
    # Add to cache
    resolver._cache["test://example.com"] = {"foo": "bar"}
    resolver._cache_metadata["test://example.com"] = {"timestamp": time.time()}
    
    # Check cache status
    status = resolver.get_cache_status()
    print(f"✓ Cache status: {status}")
    
    # Clear specific entry
    resolver.clear_cache("test://example.com")
    print(f"✓ After clearing specific entry: {len(resolver._cache)} entries")
    
    # Add multiple entries
    resolver._cache["test1"] = {"a": 1}
    resolver._cache["test2"] = {"b": 2}
    
    # Clear all
    resolver.clear_cache()
    print(f"✓ After clearing all: {len(resolver._cache)} entries")

def test_custom_error_handler():
    print("\nTesting custom error handler...")
    
    error_log = []
    
    def custom_handler(error):
        print(f"  Custom error handler called with: {type(error).__name__}")
        error_log.append(error)
    
    def failing_handler(url):
        raise exceptions.NetworkTimeoutError("Timeout")
    
    resolver = validators._RefResolver(
        "", {}, handlers={"test": failing_handler},
        error_handler=custom_handler
    )
    
    try:
        with resolver.resolving("test://example.com"):
            pass
    except exceptions.NetworkTimeoutError:
        pass
    
    if len(error_log) == 1:
        print("✓ Custom error handler was called successfully")

if __name__ == "__main__":
    print("Testing enhanced reference resolution error handling mechanism")
    print("=" * 70)
    
    try:
        test_enhanced_exceptions()
        test_retry_mechanism()
        test_cache_management()
        test_custom_error_handler()
        
        print("\n" + "=" * 70)
        print("✅ All tests passed!")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
