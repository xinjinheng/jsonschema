#!/usr/bin/env python3
"""
增强型引用解析器演示脚本

本脚本展示了增强型引用解析器如何处理远程引用解析，特别是在不稳定网络环境下的重试机制。
"""

import time
import json
import random
from typing import Dict, Any
from jsonschema.validators import Draft202012Validator
from jsonschema import exceptions
from jsonschema.reference_resolver import ReferenceResolverConfig

def create_test_schema() -> Dict[str, Any]:
    """创建测试 schema，包含远程引用"""
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "properties": {
            "user": {
                "$ref": "https://json-schema.org/draft/2020-12/meta/properties"
            },
            "product": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "name": {"type": "string"},
                    "price": {"type": "number", "minimum": 0}
                },
                "required": ["id", "name", "price"]
            }
        },
        "required": ["product"]
    }

def test_basic_resolution():
    """测试基本引用解析"""
    print("=== 测试 1: 基本引用解析 ===")
    schema = create_test_schema()
    
    # 标准验证器（可能失败，取决于网络）
    try:
        standard_validator = Draft202012Validator(schema)
        print("✓ 标准验证器创建成功")
    except Exception as e:
        print(f"✗ 标准验证器创建失败: {e}")
    
    # 增强型验证器
    try:
        enhanced_validator = Draft202012Validator(
            schema,
            enable_enhanced_resolver=True
        )
        print("✓ 增强型验证器创建成功")
        
        # 验证数据
        test_data = {
            "product": {
                "id": "P123",
                "name": "Test Product",
                "price": 9.99
            }
        }
        
        start_time = time.time()
        enhanced_validator.validate(test_data)
        end_time = time.time()
        print(f"✓ 数据验证成功（耗时: {end_time - start_time:.2f}秒）")
        
        # 检查缓存
        if hasattr(enhanced_validator, '_enhanced_resolver'):
            cache_info = enhanced_validator._enhanced_resolver.get_cache_info()
            print(f"  缓存状态: {cache_info['current_size']}/{cache_info['max_size']} 项")
            
    except Exception as e:
        print(f"✗ 增强型验证器失败: {e}")
        if hasattr(e, 'ref_chain'):
            print(f"  引用链: {e.ref_chain}")
    
    print()

def test_error_handling():
    """测试错误处理"""
    print("=== 测试 2: 错误处理展示 ===")
    
    # 创建一个无效的 schema
    invalid_schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$ref": "https://example.com/non/existent/schema.json"
    }
    
    try:
        validator = Draft202012Validator(
            invalid_schema,
            enable_enhanced_resolver=True,
            resolver_config={"max_retries": 2}
        )
        validator.validate({"test": "data"})
    except exceptions.ReferenceResolutionError as e:
        print(f"✗ 引用解析失败（正确处理）")
        print(f"  错误类型: {type(e).__name__}")
        print(f"  错误信息: {e}")
        print(f"  引用链: {e.ref_chain}")
        print(f"  尝试路径: {e.attempted_paths}")
        if hasattr(e, 'status_code'):
            print(f"  HTTP 状态码: {e.status_code}")
    
    print()

def test_cache_mechanism():
    """测试缓存机制"""
    print("=== 测试 3: 缓存机制 ===")
    schema = create_test_schema()
    
    validator = Draft202012Validator(
        schema,
        enable_enhanced_resolver=True,
        resolver_config={"cache_ttl": 60}
    )
    
    test_data = {
        "product": {
            "id": "P123",
            "name": "Test Product",
            "price": 9.99
        }
    }
    
    # 第一次验证（可能较慢，需要网络请求）
    print("  第一次验证...")
    start_time = time.time()
    validator.validate(test_data)
    end_time = time.time()
    print(f"  耗时: {end_time - start_time:.4f}秒")
    
    # 第二次验证（应该更快，使用缓存）
    print("  第二次验证（使用缓存）...")
    start_time = time.time()
    validator.validate(test_data)
    end_time = time.time()
    print(f"  耗时: {end_time - start_time:.4f}秒")
    
    # 查看缓存状态
    if hasattr(validator, '_enhanced_resolver'):
        cache_info = validator._enhanced_resolver.get_cache_info()
        print(f"  缓存: {cache_info['current_size']} 项，TTL: {cache_info['ttl']}秒")
        
        # 清除缓存
        print("  清除缓存...")
        validator._enhanced_resolver.clear_cache()
        
        # 第三次验证（再次需要网络请求）
        print("  第三次验证（清除缓存后）...")
        start_time = time.time()
        validator.validate(test_data)
        end_time = time.time()
        print(f"  耗时: {end_time - start_time:.4f}秒")
    
    print()

def test_retry_mechanism():
    """测试重试机制"""
    print("=== 测试 4: 重试机制 ===")
    
    # 模拟不稳定的远程引用解析
    # 注意：实际运行时可能不会失败，取决于网络状况
    
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$ref": "https://json-schema.org/draft/2020-12/schema"
    }
    
    def retry_callback(attempt: int, exception: Exception) -> None:
        print(f"  重试尝试 {attempt + 1}: {exception}")
    
    try:
        validator = Draft202012Validator(
            schema,
            enable_enhanced_resolver=True,
            resolver_config={
                "max_retries": 3,
                "retry_interval": 0.5,
                "retry_exponential_backoff": False,
                "retry_hook": retry_callback
            }
        )
        validator.validate({})
        print("✓ 解析成功")
    except exceptions.ReferenceResolutionError as e:
        print(f"✗ 解析失败: {e}")
    
    print()

def test_config_options():
    """测试配置选项"""
    print("=== 测试 5: 配置选项 ===")
    
    schema = create_test_schema()
    
    # 快速重试配置
    fast_retry_config = ReferenceResolverConfig(
        max_retries=2,
        retry_interval=0.2,
        retry_exponential_backoff=True,
        cache_ttl=30
    )
    
    # 长缓存配置
    long_cache_config = ReferenceResolverConfig(
        max_retries=1,
        retry_interval=2.0,
        cache_ttl=3600
    )
    
    test_data = {
        "product": {
            "id": "P456",
            "name": "Another Product",
            "price": 19.99
        }
    }
    
    # 快速重试验证器
    print("  快速重试验证器...")
    validator1 = Draft202012Validator(
        schema, enable_enhanced_resolver=True, resolver_config=fast_retry_config
    )
    validator1.validate(test_data)
    print("  ✓ 完成")
    
    # 长缓存验证器
    print("  长缓存验证器...")
    validator2 = Draft202012Validator(
        schema, enable_enhanced_resolver=True, resolver_config=long_cache_config
    )
    validator2.validate(test_data)
    print("  ✓ 完成")
    
    # 检查不同配置的缓存
    if hasattr(validator1, '_enhanced_resolver') and hasattr(validator2, '_enhanced_resolver'):
        cache_info1 = validator1._enhanced_resolver.get_cache_info()
        cache_info2 = validator2._enhanced_resolver.get_cache_info()
        print(f"  快速重试缓存 TTL: {cache_info1['ttl']}秒")
        print(f"  长缓存配置 TTL: {cache_info2['ttl']}秒")
    
    print()

def main():
    """主函数"""
    print("增强型引用解析器演示脚本")
    print("=" * 40)
    
    try:
        test_basic_resolution()
        test_error_handling()
        test_cache_mechanism()
        test_retry_mechanism()
        test_config_options()
        
        print("=" * 40)
        print("演示完成！")
        print("\n总结:")
        print("- 增强型解析器在远程引用解析失败时会自动重试")
        print("- 缓存机制可以显著提高重复解析的性能")
        print("- 详细的错误信息有助于调试引用问题")
        print("- 灵活的配置可以适应不同的使用场景")
        
    except KeyboardInterrupt:
        print("\n演示被用户中断")
    except Exception as e:
        print(f"\n演示过程中发生错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()