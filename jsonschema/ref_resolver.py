"""Enhanced reference resolver with retry and cache mechanisms."""

import time
import urllib.parse
import os
import json
from typing import Callable, Dict, List, Optional, Any
import requests

from .exceptions import (
    NetworkTimeoutError,
    InvalidURISyntaxError,
    PermissionDeniedError,
    ResourceNotFoundError,
    ServerError,
    ConnectionError,
    UnsupportedProtocolError,
)


class ReferenceResolverConfig:
    """Configuration for the enhanced reference resolver."""
    
    def __init__(self):
        # Retry configuration
        self.retry_enabled = True
        self.retry_max_attempts = 3
        self.retry_initial_delay = 1.0  # seconds
        self.retry_backoff_factor = 2.0
        self.retry_retryable_exceptions = (
            NetworkTimeoutError,
            ServerError,
            ConnectionError,
        )
        self.retry_hook = None  # Callable[[int, Exception], None]
        
        # Cache configuration
        self.cache_enabled = True
        self.cache_max_entries = 1000
        self.cache_default_ttl = 3600  # seconds
        
        # HTTP configuration
        self.http_headers = {
            "User-Agent": "python-jsonschema-enhanced/1.0",
        }
        self.http_timeout = 10.0  # seconds
        
        # Error handling
        self.custom_error_handlers = {}  # Dict[type, Callable[[Exception], Exception]]


class ReferenceCache:
    """Memory cache for reference resolution results."""
    
    def __init__(self, max_entries: int = 1000, default_ttl: int = 3600):
        self.max_entries = max_entries
        self.default_ttl = default_ttl
        self._cache: Dict[str, Dict] = {}
        
    def get(self, key: str) -> Optional[Any]:
        """Retrieve a value from the cache."""
        if key not in self._cache:
            return None
        
        entry = self._cache[key]
        if time.time() > entry["expiration"]:
            del self._cache[key]
            return None
        
        return entry["value"]
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None):
        """Add a value to the cache."""
        expiration = time.time() + (ttl or self.default_ttl)
        
        if len(self._cache) >= self.max_entries:
            # Evict the oldest entry
            oldest_key = min(self._cache.keys(), key=lambda k: self._cache[k]["expiration"])
            del self._cache[oldest_key]
        
        self._cache[key] = {
            "value": value,
            "expiration": expiration,
        }
    
    def clear(self):
        """Clear all entries from the cache."""
        self._cache.clear()
    
    def get_status(self) -> Dict:
        """Get the current status of the cache."""
        return {
            "size": len(self._cache),
            "max_entries": self.max_entries,
            "default_ttl": self.default_ttl,
        }


class EnhancedReferenceResolver:
    """Enhanced reference resolver with retry and cache mechanisms."""
    
    def __init__(self, config: Optional[ReferenceResolverConfig] = None):
        self.config = config or ReferenceResolverConfig()
        self.cache = ReferenceCache(
            max_entries=self.config.cache_max_entries,
            default_ttl=self.config.cache_default_ttl,
        )
    
    def resolve(self, ref: str, ref_chain: Optional[List[str]] = None) -> Any:
        """Resolve a JSON reference with retry and cache mechanisms."""
        ref_chain = ref_chain or []
        ref_chain.append(ref)
        
        # Check cache first if enabled
        if self.config.cache_enabled:
            cached_result = self.cache.get(ref)
            if cached_result is not None:
                return cached_result
        
        # Parse the reference URI
        try:
            parsed = urllib.parse.urlparse(ref)
        except Exception as e:
            raise InvalidURISyntaxError(f"Invalid URI syntax: {ref}", ref_chain=ref_chain) from e
        
        # Check if the protocol is supported
        if parsed.scheme not in ["http", "https", "file"]:
            raise UnsupportedProtocolError(f"Unsupported protocol: {parsed.scheme}", ref_chain=ref_chain)
        
        # Attempt to resolve the reference with retries if enabled
        if self.config.retry_enabled:
            result = self._resolve_with_retries(ref, ref_chain)
        else:
            result = self._resolve_once(ref, ref_chain)
        
        # Cache the result if enabled
        if self.config.cache_enabled:
            self.cache.set(ref, result)
        
        return result
    
    def _resolve_with_retries(self, ref: str, ref_chain: List[str]) -> Any:
        """Resolve a reference with retry logic."""
        last_exception = None
        
        for attempt in range(self.config.retry_max_attempts):
            try:
                return self._resolve_once(ref, ref_chain)
            except Exception as e:
                last_exception = e
                
                # Check if this exception is retryable
                if not isinstance(e, self.config.retry_retryable_exceptions):
                    raise self._handle_custom_error(e) from e
                
                # Call the retry hook if set
                if self.config.retry_hook:
                    self.config.retry_hook(attempt + 1, e)
                
                # Calculate the delay for the next retry
                delay = self.config.retry_initial_delay * (self.config.retry_backoff_factor ** attempt)
                time.sleep(delay)
        
        # If all retries failed, raise the last exception
        raise self._handle_custom_error(last_exception) from last_exception
    
    def _resolve_once(self, ref: str, ref_chain: List[str]) -> Any:
        """Resolve a reference once without retries."""
        try:
            if ref.startswith("http://") or ref.startswith("https://"):
                response = requests.get(
                    ref,
                    headers=self.config.http_headers,
                    timeout=self.config.http_timeout,
                )
                
                # Raise an exception for 4xx and 5xx status codes
                if response.status_code >= 400:
                    if response.status_code == 404:
                        raise ResourceNotFoundError(
                            f"Resource not found: {ref}",
                            ref_chain=ref_chain,
                            response_code=response.status_code,
                        )
                    elif response.status_code == 403:
                        raise PermissionDeniedError(
                            f"Permission denied: {ref}",
                            ref_chain=ref_chain,
                            response_code=response.status_code,
                        )
                    elif 500 <= response.status_code < 600:
                        raise ServerError(
                            f"Server error ({response.status_code}): {ref}",
                            ref_chain=ref_chain,
                            response_code=response.status_code,
                        )
                    else:
                        raise ConnectionError(
                            f"HTTP error ({response.status_code}): {ref}",
                            ref_chain=ref_chain,
                            response_code=response.status_code,
                        )

                # Parse the JSON response
                return response.json()

            elif ref.startswith("file://"):
                # Handle file protocol
                
                # Convert file URI to absolute path
                file_path = urllib.parse.unquote(urllib.parse.urlparse(ref).path)
                
                # On Windows, remove the leading slash if present
                if os.name == 'nt' and file_path.startswith('/'):
                    file_path = file_path[1:]
                
                # Check if the file exists and is readable
                if not os.path.exists(file_path):
                    raise ResourceNotFoundError(f"File not found: {file_path}", ref_chain=ref_chain)
                
                if not os.path.isfile(file_path):
                    raise ConnectionError(f"Not a file: {file_path}", ref_chain=ref_chain)
                
                if not os.access(file_path, os.R_OK):
                    raise PermissionDeniedError(f"Permission denied: {file_path}", ref_chain=ref_chain)
                
                # Read and parse the JSON file
                with open(file_path, 'r', encoding='utf-8') as f:
                    return json.load(f)

            else:
                raise UnsupportedProtocolError(f"Unsupported protocol: {ref}", ref_chain=ref_chain)

        except requests.exceptions.Timeout as e:
            raise NetworkTimeoutError(f"Network timeout when resolving: {ref}", ref_chain=ref_chain) from e
        except requests.exceptions.ConnectionError as e:
            raise ConnectionError(f"Connection error when resolving: {ref}", ref_chain=ref_chain) from e
        except requests.exceptions.RequestException as e:
            raise ConnectionError(f"Request error when resolving: {ref}", ref_chain=ref_chain) from e
        except json.JSONDecodeError as e:
            raise ConnectionError(f"Invalid JSON in response: {ref}", ref_chain=ref_chain) from e

    def _handle_custom_error(self, exception: Exception) -> Exception:
        """Handle custom errors using the configured error handlers."""
        if exception.__class__ in self.config.custom_error_handlers:
            handler = self.config.custom_error_handlers[exception.__class__]
            return handler(exception)
        return exception


# Global resolver instance with default configuration
global_resolver = EnhancedReferenceResolver()
