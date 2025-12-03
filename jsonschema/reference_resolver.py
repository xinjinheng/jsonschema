import functools
import json
import time
from typing import (
    Any,
    Callable,
    Dict,
    Iterable,
    List,
    Mapping,
    Optional,
    Sequence,
    Tuple,
    Type,
    Union,
)

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .exceptions import (
    ReferenceResolutionError,
    NetworkTimeoutError,
    InvalidURISyntaxError,
    PermissionDeniedError,
    NotFoundError,
    ServerError,
    MaxRetriesExceededError,
    UnsupportedProtocolError,
    ValidationError,
)


class ReferenceResolverConfig:
    """
    配置类，用于控制引用解析的行为。
    """
    def __init__(
        self,
        max_retries: int = 3,
        retry_interval: float = 1.0,
        retry_exponential_backoff: bool = True,
        max_cache_size: int = 1000,
        cache_ttl: int = 3600,
        retry_on_exception_types: Sequence[Type[Exception]] = (
            NetworkTimeoutError,
            ServerError,
            requests.Timeout,
            requests.ConnectionError,
        ),
        retry_on_status_codes: Sequence[int] = (500, 502, 503, 504),
        http_headers: Optional[Dict[str, str]] = None,
        retry_hook: Optional[Callable[[int, Exception], None]] = None,
    ) -> None:
        self.max_retries = max_retries
        self.retry_interval = retry_interval
        self.retry_exponential_backoff = retry_exponential_backoff
        self.max_cache_size = max_cache_size
        self.cache_ttl = cache_ttl
        self.retry_on_exception_types = retry_on_exception_types
        self.retry_on_status_codes = retry_on_status_codes
        self.http_headers = http_headers or {}
        self.retry_hook = retry_hook

    def evolve(self, **kwargs: Any) -> "ReferenceResolverConfig":
        """
        创建一个新的配置实例，使用当前配置作为基础并应用给定的更改。
        """
        new_kwargs = self.__dict__.copy()
        new_kwargs.update(kwargs)
        return ReferenceResolverConfig(**new_kwargs)


class ReferenceCache:
    """
    引用缓存类，用于缓存已解析的引用结果。
    """
    def __init__(self, max_size: int = 1000, ttl: int = 3600) -> None:
        self.max_size = max_size
        self.ttl = ttl
        self.cache: Dict[str, Tuple[float, Any, Optional[str]]] = {}  # key: (timestamp, value, etag)
        self.eviction_queue: List[str] = []

    def get(self, key: str) -> Optional[Any]:
        """
        从缓存中获取指定键的值。
        """
        if key not in self.cache:
            return None

        timestamp, value, etag = self.cache[key]
        
        # 检查是否过期
        if time.time() - timestamp > self.ttl:
            del self.cache[key]
            if key in self.eviction_queue:
                self.eviction_queue.remove(key)
            return None

        # 更新驱逐队列位置
        if key in self.eviction_queue:
            self.eviction_queue.remove(key)
        self.eviction_queue.append(key)

        return value

    def get_etag(self, key: str) -> Optional[str]:
        """
        获取指定键的 ETag。
        """
        if key not in self.cache:
            return None
        return self.cache[key][2]

    def set(self, key: str, value: Any, etag: Optional[str] = None) -> None:
        """
        将值存入缓存。
        """
        if len(self.cache) >= self.max_size:
            # 逐出最旧的条目
            oldest_key = self.eviction_queue.pop(0)
            del self.cache[oldest_key]

        self.cache[key] = (time.time(), value, etag)
        if key in self.eviction_queue:
            self.eviction_queue.remove(key)
        self.eviction_queue.append(key)

    def clear(self, key: Optional[str] = None) -> None:
        """
        清除缓存中的一个或所有条目。
        """
        if key is None:
            self.cache.clear()
            self.eviction_queue.clear()
        elif key in self.cache:
            del self.cache[key]
            if key in self.eviction_queue:
                self.eviction_queue.remove(key)

    def get_cache_info(self) -> Dict[str, Any]:
        """
        获取缓存状态信息。
        """
        return {
            "current_size": len(self.cache),
            "max_size": self.max_size,
            "ttl": self.ttl,
            "eviction_queue_size": len(self.eviction_queue),
        }


class EnhancedReferenceResolver:
    """
    增强型引用解析器，支持重试机制、缓存和详细的错误处理。
    """
    def __init__(self, config: Optional[ReferenceResolverConfig] = None) -> None:
        self.config = config or ReferenceResolverConfig()
        self.cache = ReferenceCache(self.config.max_cache_size, self.config.cache_ttl)
        self._session: Optional[requests.Session] = None

    @property
    def session(self) -> requests.Session:
        """
        获取或创建一个配置好的 requests Session。
        """
        if self._session is None:
            self._session = requests.Session()
            
            # 配置重试策略
            retry = Retry(
                total=self.config.max_retries,
                backoff_factor=self.config.retry_interval,
                status_forcelist=list(self.config.retry_on_status_codes),
                allowed_methods=["GET", "HEAD"],
            )
            adapter = HTTPAdapter(max_retries=retry)
            self._session.mount("http://", adapter)
            self._session.mount("https://", adapter)
            
            # 设置默认头
            if self.config.http_headers:
                self._session.headers.update(self.config.http_headers)

        return self._session

    def resolve_remote_reference(
        self,
        uri: str,
        ref_chain: Optional[List[str]] = None,
        attempted_paths: Optional[List[str]] = None,
    ) -> Any:
        """
        解析远程引用，支持重试和缓存。
        """
        if ref_chain is None:
            ref_chain = []
        if attempted_paths is None:
            attempted_paths = []
            
        ref_chain.append(uri)
        attempted_paths.append(uri)

        try:
            # 检查缓存
            cached_response = self.cache.get(uri)
            etag = self.cache.get_etag(uri)
            headers = {}
            
            if etag:
                headers["If-None-Match"] = etag

            if cached_response is not None:
                # 返回缓存的响应，但发送条件请求检查是否更新
                try:
                    response = self.session.head(uri, headers=headers, timeout=30)
                    if response.status_code == 304:
                        # 未修改，使用缓存
                        return cached_response
                except Exception:
                    # 如果条件请求失败，继续使用缓存
                    return cached_response

            # 进行实际的请求
            response = self._make_request_with_retry(uri, headers, ref_chain, attempted_paths)
            
            # 检查响应状态
            response.raise_for_status()
            
            # 解析响应内容
            content_type = response.headers.get("content-type", "").lower()
            if "json" in content_type:
                try:
                    result = response.json()
                except json.JSONDecodeError as e:
                    raise ServerError(
                        ref=uri,
                        ref_chain=ref_chain,
                        attempted_paths=attempted_paths,
                        message=f"Invalid JSON response from server: {e}",
                        status_code=response.status_code,
                        server_response=response.text[:200],
                    ) from e
            else:
                # 尝试将内容解析为 JSON，即使没有 Content-Type 头
                try:
                    result = json.loads(response.text)
                except json.JSONDecodeError as e:
                    raise ServerError(
                        ref=uri,
                        ref_chain=ref_chain,
                        attempted_paths=attempted_paths,
                        message=f"Response is not valid JSON: {e}",
                        status_code=response.status_code,
                        server_response=response.text[:200],
                    ) from e

            # 更新缓存
            new_etag = response.headers.get("ETag")
            self.cache.set(uri, result, new_etag)

            return result

        except requests.RequestException as e:
            self._handle_request_exception(e, uri, ref_chain, attempted_paths)
        except Exception as e:
            # 如果不是请求异常但仍失败，封装为通用错误
            raise ReferenceResolutionError(
                ref=uri,
                ref_chain=ref_chain,
                attempted_paths=attempted_paths,
                message=f"Failed to resolve reference: {e}",
                cause=e,
            ) from e
        finally:
            # 清理引用链
            if ref_chain and ref_chain[-1] == uri:
                ref_chain.pop()
            if attempted_paths and attempted_paths[-1] == uri:
                attempted_paths.pop()

    def _make_request_with_retry(
        self,
        uri: str,
        headers: Dict[str, str],
        ref_chain: List[str],
        attempted_paths: List[str],
    ) -> requests.Response:
        """
        执行带重试机制的请求。
        """
        for attempt in range(self.config.max_retries + 1):
            try:
                response = self.session.get(uri, headers=headers, timeout=30)
                
                # 检查是否需要重试基于状态码
                if (attempt < self.config.max_retries and 
                    response.status_code in self.config.retry_on_status_codes):
                    if self.config.retry_hook:
                        self.config.retry_hook(attempt, Exception(
                            f"Status code {response.status_code}, retry attempt {attempt + 1}"
                        ))
                    self._wait_for_retry(attempt)
                    continue
                    
                return response
                
            except Exception as e:
                # 检查是否需要重试基于异常类型
                if (attempt < self.config.max_retries and 
                    isinstance(e, tuple(self.config.retry_on_exception_types))):
                    if self.config.retry_hook:
                        self.config.retry_hook(attempt, e)
                    self._wait_for_retry(attempt)
                    continue
                    
                # 不重试，重新抛出异常
                raise

        # 如果所有重试都失败
        raise MaxRetriesExceededError(
            ref=uri,
            ref_chain=ref_chain,
            attempted_paths=attempted_paths,
            message=f"Max retries ({self.config.max_retries}) exceeded",
        )

    def _wait_for_retry(self, attempt: int) -> None:
        """
        根据配置等待重试间隔，支持指数退避。
        """
        if self.config.retry_exponential_backoff:
            delay = self.config.retry_interval * (2 ** attempt)
        else:
            delay = self.config.retry_interval
            
        time.sleep(delay)

    def _handle_request_exception(
        self,
        e: requests.RequestException,
        uri: str,
        ref_chain: List[str],
        attempted_paths: List[str],
    ) -> None:
        """
        处理请求异常，转换为适当的引用解析异常。
        """
        if isinstance(e, requests.Timeout):
            raise NetworkTimeoutError(
                ref=uri,
                ref_chain=ref_chain,
                attempted_paths=attempted_paths,
                message="Request timed out",
                cause=e,
            ) from e
        elif isinstance(e, requests.ConnectionError):
            raise NetworkTimeoutError(
                ref=uri,
                ref_chain=ref_chain,
                attempted_paths=attempted_paths,
                message="Connection error",
                cause=e,
            ) from e
        elif isinstance(e, requests.HTTPError):
            response = e.response
            status_code = response.status_code if response else 0
            
            if status_code == 400:
                raise InvalidURISyntaxError(
                    ref=uri,
                    ref_chain=ref_chain,
                    attempted_paths=attempted_paths,
                    message="Bad request",
                    status_code=status_code,
                    server_response=response.text[:200] if response else None,
                ) from e
            elif status_code == 401 or status_code == 403:
                raise PermissionDeniedError(
                    ref=uri,
                    ref_chain=ref_chain,
                    attempted_paths=attempted_paths,
                    message="Permission denied",
                    status_code=status_code,
                    server_response=response.text[:200] if response else None,
                ) from e
            elif status_code == 404:
                raise NotFoundError(
                    ref=uri,
                    ref_chain=ref_chain,
                    attempted_paths=attempted_paths,
                    message="Resource not found",
                    status_code=status_code,
                    server_response=response.text[:200] if response else None,
                ) from e
            elif 500 <= status_code < 600:
                raise ServerError(
                    ref=uri,
                    ref_chain=ref_chain,
                    attempted_paths=attempted_paths,
                    message=f"Server error: {status_code}",
                    status_code=status_code,
                    server_response=response.text[:200] if response else None,
                ) from e
            else:
                raise ReferenceResolutionError(
                    ref=uri,
                    ref_chain=ref_chain,
                    attempted_paths=attempted_paths,
                    message=f"HTTP error: {status_code}",
                    status_code=status_code,
                    cause=e,
                ) from e
        elif isinstance(e, requests.URLRequired):
            raise InvalidURISyntaxError(
                ref=uri,
                ref_chain=ref_chain,
                attempted_paths=attempted_paths,
                message="Invalid URL syntax",
                cause=e,
            ) from e
        elif isinstance(e, requests.TooManyRedirects):
            raise ReferenceResolutionError(
                ref=uri,
                ref_chain=ref_chain,
                attempted_paths=attempted_paths,
                message="Too many redirects",
                cause=e,
            ) from e
        else:
            raise ReferenceResolutionError(
                ref=uri,
                ref_chain=ref_chain,
                attempted_paths=attempted_paths,
                message=f"Request failed: {e}",
                cause=e,
            ) from e

    def clear_cache(self, key: Optional[str] = None) -> None:
        """
        清除缓存中的一个或所有条目。
        """
        self.cache.clear(key)

    def get_cache_info(self) -> Dict[str, Any]:
        """
        获取缓存状态信息。
        """
        return self.cache.get_cache_info()


# 全局解析器实例，用于向后兼容性
_global_resolver = EnhancedReferenceResolver()


def resolve_remote_reference(
    uri: str,
    ref_chain: Optional[List[str]] = None,
    attempted_paths: Optional[List[str]] = None,
) -> Any:
    """
    全局引用解析函数，使用全局解析器实例。
    """
    return _global_resolver.resolve_remote_reference(uri, ref_chain, attempted_paths)


def configure_reference_resolver(config: ReferenceResolverConfig) -> None:
    """
    配置全局引用解析器。
    """
    global _global_resolver
    _global_resolver = EnhancedReferenceResolver(config)