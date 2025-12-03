#!/usr/bin/env python3
"""
测试增强型引用解析器的基本功能
"""

import json
from unittest.mock import Mock, patch

# 测试引用解析器模块
print("1. 测试引用解析器模块导入...")
try:
    from jsonschema.reference_resolver import (
        EnhancedReferenceResolver,
        ReferenceResolverConfig,
        ReferenceCache,
    )
    print("   ✓ 模块导入成功")
except Exception as e:
    print(f"   ✗ 模块导入失败: {e}")
    exit(1)

# 测试异常类
print("\n2. 测试异常类导入...")
try:
    from jsonschema.exceptions import (
        ReferenceResolutionError,
        NetworkTimeoutError,
        InvalidURISyntaxError,
        PermissionDeniedError,
        NotFoundError,
        ServerError,
        MaxRetriesExceededError,
        UnsupportedProtocolError,
    )
    print("   ✓ 异常类导入成功")
except Exception as e:
    print(f"   ✗ 异常类导入失败: {e}")
    exit(1)

# 测试缓存功能
print("\n3. 测试缓存功能...")
try:
    cache = ReferenceCache(max_size=100, ttl=3600)
    
    # 设置缓存
    cache.set("test_key", "test_value", "test_etag")
    
    # 获取缓存
    value = cache.get("test_key")
    if value == "test_value":
        print("   ✓ 缓存获取成功")
    else:
        print(f"   ✗ 缓存获取失败: 期望 'test_value', 得到 {value}")
    
    # 获取 ETag
    etag = cache.get_etag("test_key")
    if etag == "test_etag":
        print("   ✓ ETag 获取成功")
    else:
        print(f"   ✗ ETag 获取失败: 期望 'test_etag', 得到 {etag}")
    
    # 测试缓存信息
    cache_info = cache.get_cache_info()
    if cache_info["current_size"] == 1:
        print("   ✓ 缓存信息获取成功")
    else:
        print(f"   ✗ 缓存信息获取失败: {cache_info}")
    
except Exception as e:
    print(f"   ✗ 缓存功能测试失败: {e}")
    import traceback
    traceback.print_exc()

# 测试配置类
print("\n4. 测试配置类...")
try:
    config = ReferenceResolverConfig(
        max_retries=5,
        retry_interval=2.0,
        cache_ttl=7200
    )
    
    if config.max_retries == 5:
        print("   ✓ 配置初始化成功")
    
    # 测试配置演进
    new_config = config.evolve(max_retries=3, cache_ttl=3600)
    if new_config.max_retries == 3 and new_config.cache_ttl == 3600:
        print("   ✓ 配置演进成功")
    else:
        print("   ✗ 配置演进失败")
        
except Exception as e:
    print(f"   ✗ 配置类测试失败: {e}")

# 测试解析器初始化
print("\n5. 测试解析器初始化...")
try:
    config = ReferenceResolverConfig()
    resolver = EnhancedReferenceResolver(config)
    
    if hasattr(resolver, 'session') and hasattr(resolver, 'cache'):
        print("   ✓ 解析器初始化成功")
    else:
        print("   ✗ 解析器初始化失败")
        
except Exception as e:
    print(f"   ✗ 解析器初始化失败: {e}")
    import traceback
    traceback.print_exc()

# 测试 requests 模块集成
print("\n6. 测试 requests 模块集成...")
try:
    import requests
    print("   ✓ requests 模块存在")
    
    # 测试 session 创建
    config = ReferenceResolverConfig()
    resolver = EnhancedReferenceResolver(config)
    session = resolver.session
    
    if session:
        print("   ✓ Session 创建成功")
        
except Exception as e:
    print(f"   ✗ requests 模块集成测试失败: {e}")

# 测试模拟请求
print("\n7. 测试模拟请求处理...")
try:
    config = ReferenceResolverConfig(max_retries=1)
    resolver = EnhancedReferenceResolver(config)
    
    # Mock 响应
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.headers = {"Content-Type": "application/json"}
    mock_response.json.return_value = {"type": "string"}
    mock_response.text = '{"type": "string"}'
    
    # Mock session.get
    with patch.object(resolver.session, 'get') as mock_get:
        mock_get.return_value = mock_response
        
        # 测试解析
        result = resolver.resolve_remote_reference("https://example.com/schema.json")
        
        if result == {"type": "string"}:
            print("   ✓ 模拟请求解析成功")
        else:
            print(f"   ✗ 模拟请求解析失败: {result}")
    
except Exception as e:
    print(f"   ✗ 模拟请求处理测试失败: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "="*50)
print("基础功能测试完成！")
print("请运行 demo_enhanced_resolver.py 查看完整演示")