# 增强型引用解析器 (Enhanced Reference Resolver)

## 概述

增强型引用解析器是 jsonschema 库的扩展功能，提供了更强大的远程引用解析能力，包括：

- **智能重试机制**：自动处理临时故障，支持指数退避
- **缓存支持**：减少重复网络请求，提高性能
- **细粒度错误处理**：提供详细的错误信息和上下文
- **灵活配置**：可定制的解析策略

## 特性

### 1. 智能重试机制

- 支持最大重试次数配置
- 支持固定间隔和指数退避两种重试策略
- 可配置需要重试的异常类型和 HTTP 状态码
- 提供重试钩子，便于日志记录和监控

### 2. 缓存系统

- 基于时间的缓存过期（TTL）
- 支持缓存大小限制和自动逐出
- 智能缓存验证（使用 ETag 和 If-None-Match 头）
- 提供缓存状态查询和清除功能

### 3. 细粒度错误处理

所有引用解析错误现在都包含详细的上下文信息：

- `ref_chain`: 引用链，显示解析过程
- `attempted_paths`: 尝试过的所有路径
- `status_code`: HTTP 状态码（如适用）
- `server_response`: 服务器响应片段（如适用）
- `cause`: 原始异常（如果有）

支持的错误类型：

- `ReferenceResolutionError`: 通用引用解析错误
- `NetworkTimeoutError`: 网络超时错误
- `InvalidURISyntaxError`: URI 语法无效
- `PermissionDeniedError`: 权限被拒绝
- `NotFoundError`: 资源未找到
- `ServerError`: 服务器错误
- `MaxRetriesExceededError`: 超过最大重试次数
- `UnsupportedProtocolError`: 不支持的协议

## 使用方法

### 1. 基本使用

```python
from jsonschema.validators import Draft202012Validator

# 创建 schema，包含远程引用
schema = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$ref": "https://json-schema.org/draft/2020-12/schema",
    "properties": {
        "name": {"type": "string"},
        "age": {"type": "integer", "minimum": 0}
    },
    "required": ["name"]
}

# 使用启用了增强型解析器的验证器
validator = Draft202012Validator(
    schema,
    enable_enhanced_resolver=True
)

# 验证数据
valid_data = {"name": "John", "age": 30}
validator.validate(valid_data)
```

### 2. 自定义配置

```python
from jsonschema.validators import Draft202012Validator
from jsonschema.reference_resolver import ReferenceResolverConfig

# 创建自定义配置
config = ReferenceResolverConfig(
    max_retries=5,
    retry_interval=2.0,
    retry_exponential_backoff=True,  # 指数退避
    max_cache_size=2000,
    cache_ttl=7200,  # 2小时缓存
    retry_on_status_codes=(500, 502, 503, 504, 429),  # 包括429（请求限制）
    http_headers={"User-Agent": "MyApp/1.0"}
)

# 使用自定义配置
validator = Draft202012Validator(
    schema,
    enable_enhanced_resolver=True,
    resolver_config=config
)
```

### 3. 字典形式的配置

```python
# 也可以直接使用字典配置
validator = Draft202012Validator(
    schema,
    enable_enhanced_resolver=True,
    resolver_config={
        "max_retries": 3,
        "retry_interval": 1.0,
        "cache_ttl": 300  # 5分钟缓存
    }
)
```

### 4. 全局配置

```python
from jsonschema.reference_resolver import configure_reference_resolver

# 全局配置增强型引用解析器
global_config = ReferenceResolverConfig(
    max_retries=3,
    retry_interval=1.0,
    cache_ttl=3600
)

configure_reference_resolver(global_config)

# 后续创建的验证器都会使用全局配置
validator = Draft202012Validator(schema)
```

## 缓存操作

### 查看缓存状态

```python
if hasattr(validator, '_enhanced_resolver'):
    cache_info = validator._enhanced_resolver.get_cache_info()
    print(cache_info)
    # 输出示例: {
    #     "current_size": 5,
    #     "max_size": 1000,
    #     "ttl": 3600,
    #     "eviction_queue_size": 5
    # }
```

### 清除缓存

```python
if hasattr(validator, '_enhanced_resolver'):
    # 清除特定缓存项
    validator._enhanced_resolver.clear_cache("https://example.com/schema.json")
    
    # 清除所有缓存项
    validator._enhanced_resolver.clear_cache()
```

## 错误处理

```python
from jsonschema import exceptions

try:
    validator.validate(invalid_data)
except exceptions.ReferenceResolutionError as e:
    print(f"错误类型: {type(e).__name__}")
    print(f"错误信息: {e}")
    print(f"引用链: {e.ref_chain}")
    print(f"尝试路径: {e.attempted_paths}")
    if hasattr(e, 'status_code'):
        print(f"HTTP 状态码: {e.status_code}")
    if hasattr(e, 'server_response'):
        print(f"服务器响应: {e.server_response}")
```

## 高级功能

### 重试钩子

```python
def retry_hook(attempt: int, exception: Exception) -> None:
    """自定义重试钩子，用于日志记录"""
    print(f"重试尝试 {attempt + 1}: {exception}")

config = ReferenceResolverConfig(
    max_retries=3,
    retry_hook=retry_hook
)
```

### 自定义 HTTP 头

```python
config = ReferenceResolverConfig(
    http_headers={
        "User-Agent": "MyApp/1.0",
        "Authorization": "Bearer token123",
        "Accept": "application/json"
    }
)
```

## 与现有代码的兼容性

增强型引用解析器是完全向后兼容的：

- 默认情况下不启用
- 启用后，只有远程引用（以 http:// 或 https:// 开头）会使用增强型解析器
- 本地引用继续使用原有逻辑
- 如果增强型解析器初始化失败，会自动回退到默认行为

## 性能优化

### 缓存建议

- 对于频繁使用的 schema，增加缓存 TTL
- 对于资源受限的环境，减小最大缓存大小
- 对于开发环境，可以设置较短的 TTL 或禁用缓存

### 重试建议

- 对于不稳定的网络，增加最大重试次数
- 对于 API 有速率限制的服务，使用指数退避
- 对于时间敏感的应用，减小重试间隔

## 测试

```bash
# 运行单元测试
python -m pytest test_enhanced_resolver.py -v

# 运行示例
python example_enhanced_resolver.py
```

## API 参考

### ReferenceResolverConfig

配置类的参数：

- `max_retries`: 最大重试次数 (默认: 3)
- `retry_interval`: 重试间隔（秒）(默认: 1.0)
- `retry_exponential_backoff`: 是否使用指数退避 (默认: True)
- `max_cache_size`: 最大缓存大小 (默认: 1000)
- `cache_ttl`: 缓存 TTL（秒）(默认: 3600)
- `retry_on_exception_types`: 需要重试的异常类型 (默认: NetworkTimeoutError, ServerError, requests.Timeout, requests.ConnectionError)
- `retry_on_status_codes`: 需要重试的 HTTP 状态码 (默认: 500, 502, 503, 504)
- `http_headers`: HTTP 请求头 (默认: {})
- `retry_hook`: 重试钩子函数 (默认: None)

### EnhancedReferenceResolver

主要方法：

- `resolve_remote_reference(uri: str, ref_chain: Optional[List[str]] = None, attempted_paths: Optional[List[str]] = None) -> Any`: 解析远程引用
- `clear_cache(key: Optional[str] = None) -> None`: 清除缓存
- `get_cache_info() -> Dict[str, Any]`: 获取缓存信息

## 常见问题

### Q: 如何禁用缓存？

A: 设置 `cache_ttl=0` 或 `max_cache_size=0`。

### Q: 如何只对特定的 schema 使用增强型解析器？

A: 在创建验证器实例时只对需要的 schema 启用 `enable_enhanced_resolver=True`。

### Q: 增强型解析器是否支持代理服务器？

A: 是的，可以通过配置 `http_headers` 来设置代理相关的头信息。

### Q: 如何处理需要认证的远程 schema？

A: 在 `http_headers` 中添加认证头，如 `Authorization: Bearer token123`。

## 许可证

与 jsonschema 库相同的 MIT 许可证。