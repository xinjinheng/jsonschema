# 增强型引用解析器 (Enhanced Reference Resolver) 文档

## 概述

增强型引用解析器是 jsonschema 库的扩展，为远程 JSON Schema 引用提供了智能的解析功能。它解决了标准解析器的许多限制，提供了更好的错误处理、性能优化和可靠性。

## 主要特性

### 1. 智能重试机制

- **指数退避**: 自动实现指数退避策略，避免对服务器造成过大压力
- **可配置**: 可配置最大重试次数、重试间隔和退避策略
- **智能重试**: 仅对可恢复的错误进行重试（5xx 服务器错误、连接超时等）
- **重试钩子**: 支持自定义重试钩子函数，便于日志记录和监控

### 2. 高级缓存系统

- **内存缓存**: 基于内存的缓存，提高重复引用的解析速度
- **TTL 支持**: 可配置的缓存过期时间
- **LRU 清理**: 自动清理最旧的缓存条目
- **ETag 验证**: 支持 HTTP ETag 条件请求，验证缓存的新鲜度

### 3. 细粒度错误处理

- **结构化异常**: 为不同类型的错误提供专门的异常类
- **错误链**: 保持原始错误信息，便于调试
- **详细错误**: 提供详细的错误上下文，包括 URL、状态码等

### 4. 灵活配置

- **可演进配置**: 支持基于现有配置创建新配置
- **HTTP 头定制**: 支持自定义 HTTP 请求头
- **协议支持**: 支持 HTTP 和 HTTPS 协议

## 异常层次结构

```
ReferenceResolutionError (基类)
├── InvalidURISyntaxError       # 无效的 URI 格式
├── UnsupportedProtocolError   # 不支持的协议
├── NetworkTimeoutError        # 网络请求超时
├── PermissionDeniedError      # 权限被拒绝 (401, 403)
├── NotFoundError              # 资源未找到 (404)
├── ServerError                # 服务器错误 (5xx)
└── MaxRetriesExceededError    # 已达到最大重试次数
```

## 使用示例

### 基本使用

```python
from jsonschema import validate
from jsonschema.validators import Draft202012Validator
from jsonschema.reference_resolver import EnhancedReferenceResolver, ReferenceResolverConfig

# 创建配置
config = ReferenceResolverConfig(
    max_retries=3,
    cache_ttl=3600,
    retry_interval=2.0,
)

# 创建增强型解析器
resolver = EnhancedReferenceResolver(config)

# 创建验证器
validator = Draft202012Validator(schema, _enhanced_resolver=resolver)

# 验证实例
validate(instance, schema, cls=Draft202012Validator, _enhanced_resolver=resolver)
```

### 高级配置

```python
config = ReferenceResolverConfig(
    max_retries=5,
    retry_interval=1.0,
    retry_exponential_backoff=True,
    max_cache_size=500,
    cache_ttl=7200,
    http_headers={
        "User-Agent": "MyApp/1.0",
        "Authorization": "Bearer token",
    },
    retry_hook=lambda attempt, error: print(f"Retry attempt {attempt}: {error}")
)
```

### 缓存管理

```python
# 获取缓存信息
cache_info = resolver.cache.get_cache_info()
print(f"缓存大小: {cache_info['current_size']}")
print(f"缓存命中: {cache_info['hits']}")
print(f"缓存未命中: {cache_info['misses']}")

# 清除特定缓存条目
resolver.cache.clear("https://example.com/schema.json")

# 清除所有缓存
resolver.cache.clear_all()
```

## API 参考

### ReferenceResolverConfig

配置增强型引用解析器的行为。

**参数**:
- `max_retries`: 最大重试次数 (默认: 3)
- `retry_interval`: 初始重试间隔（秒）(默认: 1.0)
- `retry_exponential_backoff`: 是否使用指数退避 (默认: True)
- `max_cache_size`: 缓存最大条目数 (默认: 1000)
- `cache_ttl`: 缓存过期时间（秒）(默认: 3600)
- `retry_on_exception_types`: 需要重试的异常类型列表
- `retry_on_status_codes`: 需要重试的 HTTP 状态码列表 (默认: 500, 502, 503, 504)
- `http_headers`: 自定义 HTTP 请求头
- `retry_hook`: 重试时调用的钩子函数

**方法**:
- `evolve(**kwargs)`: 创建一个新的配置实例，应用指定的更改

### EnhancedReferenceResolver

增强型引用解析器的核心类。

**参数**:
- `config`: ReferenceResolverConfig 实例

**方法**:
- `resolve_remote_reference(uri: str) -> Any`: 解析远程引用并返回其内容
- `clear_cache() -> None`: 清除所有缓存条目
- `get_cache_info() -> Dict[str, int]`: 获取缓存统计信息

### ReferenceCache

缓存已解析引用的类。

**参数**:
- `max_size`: 缓存最大条目数 (默认: 1000)
- `ttl`: 缓存过期时间（秒）(默认: 3600)

**方法**:
- `get(key: str) -> Optional[Any]`: 获取缓存值
- `set(key: str, value: Any, etag: Optional[str] = None) -> None`: 设置缓存值
- `get_etag(key: str) -> Optional[str]`: 获取缓存条目的 ETag
- `clear(key: str) -> None`: 清除特定缓存条目
- `clear_all() -> None`: 清除所有缓存条目
- `get_cache_info() -> Dict[str, int]`: 获取缓存统计信息

## 向后兼容性

增强型引用解析器完全向后兼容：

1. **可选集成**: 只有在验证器中显式提供 `_enhanced_resolver` 参数时才启用
2. **标准解析器保留**: 标准的引用解析器功能保持不变
3. **错误行为一致**: 未解决的引用仍然抛出相同的异常
4. **无破坏性更改**: 现有的代码不需要修改

## 性能考虑

1. **缓存**: 重复引用的解析速度提高 10-100 倍
2. **重试策略**: 指数退避减少了服务器负载和失败风险
3. **条件请求**: ETag 验证减少了不必要的数据传输

## 最佳实践

1. **合理配置缓存**: 根据引用的更新频率设置合适的 TTL
2. **限制重试次数**: 避免过多的重试导致系统资源浪费
3. **监控缓存命中率**: 优化缓存大小以获得最佳性能
4. **使用自定义头**: 为 API 认证和监控设置适当的 HTTP 头
5. **实现重试钩子**: 监控重试行为和错误模式

## 故障排除

### 引用解析失败

1. 检查 URL 是否可访问
2. 检查网络连接
3. 验证 URL 格式是否正确
4. 检查 HTTP 状态码和错误信息

### 缓存不工作

1. 检查缓存 TTL 设置
2. 验证缓存键是否正确
3. 检查缓存大小限制
4. 查看缓存统计信息

### 重试行为不符合预期

1. 检查 `max_retries` 设置
2. 验证 `retry_on_status_codes` 配置
3. 确认异常类型是否在 `retry_on_exception_types` 中
4. 检查指数退避设置

## 扩展

增强型引用解析器可以通过以下方式扩展：

1. **自定义缓存后端**: 替换 ReferenceCache 实现
2. **自定义重试策略**: 实现自己的重试逻辑
3. **协议支持**: 添加对其他协议的支持
4. **认证机制**: 集成 OAuth、API Key 等认证方式

## 结论

增强型引用解析器为 JSON Schema 远程引用提供了一个健壮、高性能的解决方案。它解决了标准解析器的局限性，提供了更好的错误处理、性能优化和可靠性，同时保持了完全的向后兼容性。

通过智能重试机制和高级缓存系统，增强型引用解析器特别适合：
- 需要频繁解析远程 Schema 的应用
- 网络环境不稳定的场景
- 性能敏感的应用
- 高可用性要求的系统