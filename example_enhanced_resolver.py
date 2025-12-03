#!/usr/bin/env python3
"""
示例：使用增强型引用解析器进行引用解析

这个示例展示了如何使用新的增强型引用解析器，它支持重试机制、缓存和详细的错误处理。
"""

import json
import time
from jsonschema.validators import Draft202012Validator
from jsonschema.reference_resolver import ReferenceResolverConfig, EnhancedReferenceResolver
from jsonschema import exceptions


def example_1_simple_usage():
    """示例1：基本使用增强型引用解析器"""
    print("=== 示例1：基本使用增强型引用解析器 ===")
    
    # 创建一个包含远程引用的 schema
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$ref": "https://json-schema.org/draft/2020-12/schema",
        "title": "使用远程元 schema 的示例",
        "properties": {
            "name": {"type": "string"},
            "age": {"type": "integer", "minimum": 0}
        },
        "required": ["name"]
    }
    
    try:
        # 使用启用了增强型解析器的验证器
        validator = Draft202012Validator(
            schema,
            enable_enhanced_resolver=True,
            resolver_config={
                "max_retries": 3,
                "retry_interval": 1.0,
                "cache_ttl": 300  # 5分钟缓存
            }
        )
        
        # 验证数据
        valid_data = {"name": "John", "age": 30}
        validator.validate(valid_data)
        print("数据验证通过！")
        
        # 检查缓存信息
        if hasattr(validator, '_enhanced_resolver'):
            cache_info = validator._enhanced_resolver.get_cache_info()
            print(f"缓存信息: {cache_info}")
            
    except Exception as e:
        print(f"错误: {e}")
    print()


def example_2_custom_config():
    """示例2：自定义配置的增强型引用解析器"""
    print("=== 示例2：自定义配置的增强型引用解析器 ===")
    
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
    
    # 使用自定义配置的解析器
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$ref": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "properties": {
            "url": {"format": "uri"}
        }
    }
    
    try:
        validator = Draft202012Validator(
            schema,
            enable_enhanced_resolver=True,
            resolver_config=config
        )
        
        valid_data = {"url": "https://example.com"}
        validator.validate(valid_data)
        print("数据验证通过！")
        
    except Exception as e:
        print(f"错误: {e}")
    print()


def example_3_error_handling():
    """示例3：错误处理和重试演示"""
    print("=== 示例3：错误处理和重试演示 ===")
    
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$ref": "https://non-existent-server.example.com/schema.json"
    }
    
    start_time = time.time()
    
    try:
        validator = Draft202012Validator(
            schema,
            enable_enhanced_resolver=True,
            resolver_config={
                "max_retries": 2,
                "retry_interval": 1.0,
                "retry_exponential_backoff": False
            }
        )
        
        validator.validate({})
        
    except exceptions.ReferenceResolutionError as e:
        elapsed_time = time.time() - start_time
        print(f"引用解析失败，符合预期！")
        print(f"错误类型: {type(e).__name__}")
        print(f"错误信息: {e}")
        print(f"引用链: {e.ref_chain}")
        print(f"尝试路径: {e.attempted_paths}")
        print(f"耗时: {elapsed_time:.2f}秒（包含重试时间）")
    except Exception as e:
        print(f"其他错误: {e}")
    print()


def example_4_global_config():
    """示例4：全局配置增强型引用解析器"""
    print("=== 示例4：全局配置增强型引用解析器 ===")
    
    from jsonschema.reference_resolver import configure_reference_resolver
    
    # 全局配置
    global_config = ReferenceResolverConfig(
        max_retries=3,
        retry_interval=1.0,
        cache_ttl=3600
    )
    
    configure_reference_resolver(global_config)
    
    # 使用全局配置的解析器
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$ref": "https://json-schema.org/draft/2020-12/schema"
    }
    
    try:
        # 不需要额外参数，使用全局配置
        validator = Draft202012Validator(schema)
        
        # 验证数据
        validator.validate({})
        print("数据验证通过！")
        
    except Exception as e:
        print(f"错误: {e}")
    print()


def example_5_clearing_cache():
    """示例5：清除缓存"""
    print("=== 示例5：清除缓存 ===")
    
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$ref": "https://json-schema.org/draft/2020-12/schema"
    }
    
    try:
        validator = Draft202012Validator(
            schema,
            enable_enhanced_resolver=True
        )
        
        # 第一次验证（会缓存）
        validator.validate({})
        if hasattr(validator, '_enhanced_resolver'):
            cache_info = validator._enhanced_resolver.get_cache_info()
            print(f"第一次验证后缓存大小: {cache_info['current_size']}")
        
        # 清除特定缓存项
        if hasattr(validator, '_enhanced_resolver'):
            validator._enhanced_resolver.clear_cache("https://json-schema.org/draft/2020-12/schema")
            cache_info = validator._enhanced_resolver.get_cache_info()
            print(f"清除特定缓存后大小: {cache_info['current_size']}")
        
        # 第二次验证（会重新缓存）
        validator.validate({})
        if hasattr(validator, '_enhanced_resolver'):
            cache_info = validator._enhanced_resolver.get_cache_info()
            print(f"第二次验证后缓存大小: {cache_info['current_size']}")
        
    except Exception as e:
        print(f"错误: {e}")
    print()


if __name__ == "__main__":
    example_1_simple_usage()
    example_2_custom_config()
    example_3_error_handling()
    example_4_global_config()
    example_5_clearing_cache()
    print("所有示例完成！")