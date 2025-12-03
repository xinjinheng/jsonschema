#!/usr/bin/env python3
"""
增强型引用解析器的单元测试
"""

import unittest
import json
import time
import requests
from unittest.mock import Mock, patch, MagicMock

from jsonschema.reference_resolver import (
    EnhancedReferenceResolver,
    ReferenceResolverConfig,
    ReferenceCache,
)
from jsonschema.exceptions import (
    NetworkTimeoutError,
    MaxRetriesExceededError,
    NotFoundError,
    ServerError,
)


class TestReferenceCache(unittest.TestCase):
    """测试引用缓存类"""
    
    def test_cache_get_and_set(self):
        """测试缓存的基本获取和设置功能"""
        cache = ReferenceCache(max_size=100, ttl=3600)
        
        # 设置缓存
        cache.set("test_key", "test_value", "test_etag")
        
        # 获取缓存
        value = cache.get("test_key")
        self.assertEqual(value, "test_value")
        
        # 获取 ETag
        etag = cache.get_etag("test_key")
        self.assertEqual(etag, "test_etag")
    
    def test_cache_expiration(self):
        """测试缓存过期"""
        cache = ReferenceCache(max_size=100, ttl=0.1)  # 100ms TTL
        
        cache.set("test_key", "test_value")
        self.assertEqual(cache.get("test_key"), "test_value")
        
        # 等待缓存过期
        time.sleep(0.2)
        self.assertIsNone(cache.get("test_key"))
    
    def test_cache_eviction(self):
        """测试缓存逐出"""
        cache = ReferenceCache(max_size=2, ttl=3600)
        
        # 填充缓存
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        self.assertEqual(cache.get_cache_info()["current_size"], 2)
        
        # 添加第三个键，应该逐出最早的键1
        cache.set("key3", "value3")
        self.assertEqual(cache.get_cache_info()["current_size"], 2)
        self.assertIsNone(cache.get("key1"))  # 已被逐出
        self.assertIsNotNone(cache.get("key2"))  # 仍在
        self.assertIsNotNone(cache.get("key3"))  # 新添加的
    
    def test_cache_clear(self):
        """测试清除缓存"""
        cache = ReferenceCache()
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        
        # 清除特定键
        cache.clear("key1")
        self.assertIsNone(cache.get("key1"))
        self.assertIsNotNone(cache.get("key2"))
        
        # 清除所有键
        cache.clear()
        self.assertIsNone(cache.get("key2"))


class TestEnhancedReferenceResolver(unittest.TestCase):
    """测试增强型引用解析器"""
    
    def setUp(self):
        """测试设置"""
        self.config = ReferenceResolverConfig(
            max_retries=2,
            retry_interval=0.01,  # 使用非常小的间隔进行测试
            retry_exponential_backoff=False,
            cache_ttl=3600
        )
        self.resolver = EnhancedReferenceResolver(self.config)
    
    @patch('requests.Session.get')
    def test_resolve_remote_reference_success(self, mock_get):
        """测试成功解析远程引用"""
        # 模拟响应
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.headers = {"Content-Type": "application/json"}
        mock_response.json.return_value = {"type": "object", "properties": {}}
        
        mock_get.return_value = mock_response
        
        # 测试解析
        result = self.resolver.resolve_remote_reference("https://example.com/schema.json")
        self.assertEqual(result, {"type": "object", "properties": {}})
        mock_get.assert_called_once()
    
    @patch('requests.Session.get')
    def test_resolve_remote_reference_retry_success(self, mock_get):
        """测试重试机制 - 最终成功"""
        # 模拟前两次失败，第三次成功
        mock_response1 = Mock()
        mock_response1.status_code = 500
        
        mock_response2 = Mock()
        mock_response2.status_code = 200
        mock_response2.headers = {"Content-Type": "application/json"}
        mock_response2.json.return_value = {"type": "object"}
        
        mock_get.side_effect = [mock_response1, mock_response2]
        
        # 测试解析
        result = self.resolver.resolve_remote_reference("https://example.com/schema.json")
        self.assertEqual(result, {"type": "object"})
        self.assertEqual(mock_get.call_count, 2)  # 第一次失败，第二次成功
    
    @patch('requests.Session.get')
    def test_resolve_remote_reference_max_retries_exceeded(self, mock_get):
        """测试重试机制 - 超过最大重试次数"""
        # 模拟所有请求都失败
        mock_response = Mock()
        mock_response.status_code = 500
        
        mock_get.return_value = mock_response
        
        # 测试应该抛出 MaxRetriesExceededError
        with self.assertRaises(MaxRetriesExceededError):
            self.resolver.resolve_remote_reference("https://example.com/schema.json")
        
        # 应该尝试了 max_retries + 1 次
        self.assertEqual(mock_get.call_count, self.config.max_retries + 1)
    
    @patch('requests.Session.get')
    def test_resolve_remote_reference_network_timeout(self, mock_get):
        """测试网络超时错误"""
        mock_get.side_effect = requests.Timeout()
        
        with self.assertRaises(NetworkTimeoutError):
            self.resolver.resolve_remote_reference("https://example.com/schema.json")
    
    @patch('requests.Session.get')
    def test_resolve_remote_reference_not_found(self, mock_get):
        """测试资源未找到错误"""
        mock_response = Mock()
        mock_response.status_code = 404
        mock_response.raise_for_status.side_effect = requests.HTTPError()
        
        mock_get.return_value = mock_response
        
        with self.assertRaises(NotFoundError):
            self.resolver.resolve_remote_reference("https://example.com/schema.json")
    
    @patch('requests.Session.get')
    def test_resolve_remote_reference_server_error(self, mock_get):
        """测试服务器错误"""
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.raise_for_status.side_effect = requests.HTTPError()
        
        mock_get.return_value = mock_response
        
        with self.assertRaises(ServerError):
            self.resolver.resolve_remote_reference("https://example.com/schema.json")
    
    @patch('requests.Session.get')
    @patch('requests.Session.head')
    def test_resolve_remote_reference_cache_hit(self, mock_head, mock_get):
        """测试缓存命中"""
        # 模拟初始获取
        mock_response_get = Mock()
        mock_response_get.status_code = 200
        mock_response_get.headers = {"Content-Type": "application/json", "ETag": "test_etag"}
        mock_response_get.json.return_value = {"type": "object"}
        
        # 模拟后续的 HEAD 请求（304 未修改）
        mock_response_head = Mock()
        mock_response_head.status_code = 304
        
        mock_get.return_value = mock_response_get
        mock_head.return_value = mock_response_head
        
        # 第一次请求（缓存未命中）
        result1 = self.resolver.resolve_remote_reference("https://example.com/schema.json")
        self.assertEqual(mock_get.call_count, 1)
        self.assertEqual(mock_head.call_count, 0)
        
        # 第二次请求（缓存命中）
        result2 = self.resolver.resolve_remote_reference("https://example.com/schema.json")
        self.assertEqual(result1, result2)
        self.assertEqual(mock_get.call_count, 1)  # 没有新的 GET 请求
        self.assertEqual(mock_head.call_count, 1)  # 有 HEAD 请求检查更新
    
    def test_resolver_config_evolution(self):
        """测试配置的演进"""
        config = ReferenceResolverConfig(max_retries=3, retry_interval=1.0)
        
        # 创建新配置，只修改某些参数
        new_config = config.evolve(max_retries=5, cache_ttl=7200)
        
        self.assertEqual(new_config.max_retries, 5)
        self.assertEqual(new_config.retry_interval, 1.0)  # 未修改的参数保持不变
        self.assertEqual(new_config.cache_ttl, 7200)


class TestIntegrationWithValidators(unittest.TestCase):
    """测试与现有验证器的集成"""
    
    def setUp(self):
        """测试设置"""
        self.schema = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "age": {"type": "integer", "minimum": 0}
            },
            "required": ["name"]
        }
    
    @patch('jsonschema.validators.Validator')
    def test_validator_with_enhanced_resolver(self, mock_validator_class):
        """测试验证器使用增强型解析器"""
        from jsonschema.validators import Draft202012Validator
        
        # 创建一个 mock 验证器实例
        mock_validator = Mock()
        mock_validator_class.return_value = mock_validator
        
        # 调用 Draft202012Validator，启用增强型解析器
        Draft202012Validator(
            self.schema,
            enable_enhanced_resolver=True,
            resolver_config={"max_retries": 3}
        )
        
        # 验证 Validator 被正确调用
        args, kwargs = mock_validator_class.call_args
        self.assertIn('enable_enhanced_resolver', kwargs)
        self.assertTrue(kwargs['enable_enhanced_resolver'])
        self.assertIn('resolver_config', kwargs)
        self.assertEqual(kwargs['resolver_config']['max_retries'], 3)


if __name__ == '__main__':
    unittest.main()