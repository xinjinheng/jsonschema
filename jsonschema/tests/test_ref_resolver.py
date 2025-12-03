"""Test cases for the enhanced reference resolver."""

import unittest
import time
from unittest.mock import patch, MagicMock

from jsonschema.ref_resolver import (
    EnhancedReferenceResolver,
    ReferenceResolverConfig,
    ReferenceCache,
)
from jsonschema.exceptions import (
    NetworkTimeoutError,
    InvalidURISyntaxError,
    PermissionDeniedError,
    ResourceNotFoundError,
    ServerError,
    ConnectionError,
    UnsupportedProtocolError,
)


class TestReferenceCache(unittest.TestCase):
    """Test cases for the ReferenceCache class."""
    
    def test_cache_set_and_get(self):
        """Test setting and getting a value from the cache."""
        cache = ReferenceCache(max_entries=10, default_ttl=60)
        
        # Set a value in the cache
        cache.set("key1", "value1")
        
        # Get the value back from the cache
        self.assertEqual(cache.get("key1"), "value1")
    
    def test_cache_eviction(self):
        """Test that the cache evicts the oldest entry when it reaches max capacity."""
        cache = ReferenceCache(max_entries=3, default_ttl=60)
        
        # Add 4 entries to the cache (max capacity is 3)
        cache.set("key1", "value1")
        time.sleep(0.001)  # Ensure a different timestamp
        cache.set("key2", "value2")
        time.sleep(0.001)  # Ensure a different timestamp
        cache.set("key3", "value3")
        time.sleep(0.001)  # Ensure a different timestamp
        cache.set("key4", "value4")
        
        # The oldest entry (key1) should have been evicted
        self.assertIsNone(cache.get("key1"))
        
        # The other entries should still be present
        self.assertEqual(cache.get("key2"), "value2")
        self.assertEqual(cache.get("key3"), "value3")
        self.assertEqual(cache.get("key4"), "value4")
    
    def test_cache_expiration(self):
        """Test that cache entries expire after their TTL."""
        cache = ReferenceCache(max_entries=10, default_ttl=1)  # 1 second TTL
        
        # Set a value in the cache
        cache.set("key1", "value1")
        
        # Get the value back immediately (should still be present)
        self.assertEqual(cache.get("key1"), "value1")
        
        # Wait for the TTL to expire
        time.sleep(1.1)
        
        # The value should now be expired and not retrievable
        self.assertIsNone(cache.get("key1"))
    
    def test_cache_clear(self):
        """Test clearing all entries from the cache."""
        cache = ReferenceCache(max_entries=10, default_ttl=60)
        
        # Add some entries to the cache
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        
        # Clear the cache
        cache.clear()
        
        # All entries should now be gone
        self.assertIsNone(cache.get("key1"))
        self.assertIsNone(cache.get("key2"))
    
    def test_cache_status(self):
        """Test getting the cache status."""
        cache = ReferenceCache(max_entries=10, default_ttl=60)
        
        # Add some entries to the cache
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        
        # Get the cache status
        status = cache.get_status()
        
        # Verify the status information
        self.assertEqual(status["size"], 2)
        self.assertEqual(status["max_entries"], 10)
        self.assertEqual(status["default_ttl"], 60)


class TestEnhancedReferenceResolver(unittest.TestCase):
    """Test cases for the EnhancedReferenceResolver class."""
    
    def setUp(self):
        """Set up test resources before each test."""
        self.config = ReferenceResolverConfig()
        self.config.retry_enabled = False  # Disable retries for most tests
        self.config.cache_enabled = False  # Disable cache for most tests
        self.resolver = EnhancedReferenceResolver(self.config)
    
    def test_invalid_uri_syntax(self):
        """Test that an invalid URI syntax raises InvalidURISyntaxError."""
        with self.assertRaises(InvalidURISyntaxError):
            self.resolver.resolve("invalid://uri")
    
    def test_unsupported_protocol(self):
        """Test that an unsupported protocol raises UnsupportedProtocolError."""
        with self.assertRaises(UnsupportedProtocolError):
            self.resolver.resolve("ftp://example.com/schema.json")
    
    @patch("requests.get")
    def test_network_timeout(self, mock_get):
        """Test that a network timeout raises NetworkTimeoutError."""
        from requests.exceptions import Timeout
        mock_get.side_effect = Timeout()
        
        with self.assertRaises(NetworkTimeoutError):
            self.resolver.resolve("http://example.com/schema.json")
    
    @patch("requests.get")
    def test_resource_not_found(self, mock_get):
        """Test that a 404 error raises ResourceNotFoundError."""
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_get.return_value = mock_response
        
        with self.assertRaises(ResourceNotFoundError):
            self.resolver.resolve("http://example.com/schema.json")
    
    @patch("requests.get")
    def test_permission_denied(self, mock_get):
        """Test that a 403 error raises PermissionDeniedError."""
        mock_response = MagicMock()
        mock_response.status_code = 403
        mock_get.return_value = mock_response
        
        with self.assertRaises(PermissionDeniedError):
            self.resolver.resolve("http://example.com/schema.json")
    
    @patch("requests.get")
    def test_server_error(self, mock_get):
        """Test that a 5xx error raises ServerError."""
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_get.return_value = mock_response
        
        with self.assertRaises(ServerError):
            self.resolver.resolve("http://example.com/schema.json")
    
    @patch("requests.get")
    def test_connection_error(self, mock_get):
        """Test that a connection error raises ConnectionError."""
        from requests.exceptions import ConnectionError as RequestsConnectionError
        mock_get.side_effect = RequestsConnectionError()
        
        with self.assertRaises(ConnectionError):
            self.resolver.resolve("http://example.com/schema.json")
    
    @patch("requests.get")
    def test_successful_resolution(self, mock_get):
        """Test that a successful request returns the expected data."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"type": "object"}
        mock_get.return_value = mock_response
        
        result = self.resolver.resolve("http://example.com/schema.json")
        
        self.assertEqual(result, {"type": "object"})
    
    @patch("requests.get")
    def test_retry_mechanism(self, mock_get):
        """Test that the retry mechanism retries on retryable exceptions."""
        from requests.exceptions import ConnectionError as RequestsConnectionError
        
        # Configure the resolver to enable retries
        self.config.retry_enabled = True
        self.config.retry_max_attempts = 3
        self.resolver = EnhancedReferenceResolver(self.config)
        
        # Make the first two requests fail with a retryable exception, and the third succeed
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"type": "object"}
        mock_get.side_effect = [
            RequestsConnectionError(),  # First attempt fails
            RequestsConnectionError(),  # Second attempt fails
            mock_response,               # Third attempt succeeds
        ]
        
        result = self.resolver.resolve("http://example.com/schema.json")
        
        # Verify that the request was retried 3 times
        self.assertEqual(mock_get.call_count, 3)
        
        # Verify that the result is correct
        self.assertEqual(result, {"type": "object"})
    
    @patch("requests.get")
    def test_cache_mechanism(self, mock_get):
        """Test that the cache mechanism caches successful responses."""
        # Configure the resolver to enable cache
        self.config.cache_enabled = True
        self.resolver = EnhancedReferenceResolver(self.config)
        
        # Make the first request succeed and return some data
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"type": "object"}
        mock_get.return_value = mock_response
        
        # First resolve - should make a request and cache the result
        result1 = self.resolver.resolve("http://example.com/schema.json")
        self.assertEqual(mock_get.call_count, 1)
        self.assertEqual(result1, {"type": "object"})
        
        # Second resolve - should use the cache and not make a request
        result2 = self.resolver.resolve("http://example.com/schema.json")
        self.assertEqual(mock_get.call_count, 1)  # Call count should still be 1
        self.assertEqual(result2, {"type": "object"})

    @patch("os.path.exists")
    @patch("os.path.isfile")
    @patch("os.access")
    @patch("builtins.open")
    def test_file_protocol_success(self, mock_open, mock_access, mock_isfile, mock_exists):
        """Test that resolving a file URI with file:// protocol succeeds."""
        import json
        
        # Mock the file system operations
        mock_exists.return_value = True
        mock_isfile.return_value = True
        mock_access.return_value = True
        
        # Mock the file content
        mock_file = MagicMock()
        mock_file.read.return_value = json.dumps({"type": "object"})
        mock_open.return_value.__enter__.return_value = mock_file
        
        # Resolve the file URI
        result = self.resolver.resolve("file:///path/to/schema.json")
        
        # Verify the result
        self.assertEqual(result, {"type": "object"})

    @patch("os.path.exists")
    def test_file_protocol_not_found(self, mock_exists):
        """Test that resolving a non-existent file raises ResourceNotFoundError."""
        # Mock the file system operations
        mock_exists.return_value = False
        
        # Resolve the file URI - should raise an exception
        with self.assertRaises(ResourceNotFoundError):
            self.resolver.resolve("file:///path/to/nonexistent.json")


if __name__ == "__main__":
    unittest.main()
