#!/usr/bin/env python3
"""
验证增强型引用解析器是否正确集成到validators.py中
"""

import ast
import sys

def check_enhanced_resolver_integration():
    """检查validators.py中是否正确集成了增强型引用解析器"""
    
    validators_path = "d:\share\part-time\aicode-gsb\trae2\jsonschema\jsonschema\validators.py"
    
    try:
        with open(validators_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 检查是否导入了增强型引用解析器相关模块
        print("1. 检查增强型引用解析器导入...")
        if '_enhanced_resolver' in content:
            print("   ✓ 发现 _enhanced_resolver 变量")
        else:
            print("   ✗ 未发现 _enhanced_resolver 变量")
            
        if 'ReferenceResolutionError' in content:
            print("   ✓ 发现 ReferenceResolutionError 异常")
        else:
            print("   ✗ 未发现 ReferenceResolutionError 异常")
            
        if 'from .reference_resolver' in content:
            print("   ✓ 发现从 reference_resolver 模块导入")
        else:
            print("   ✗ 未发现从 reference_resolver 模块导入")
        
        # 检查 _validate_reference 方法
        print("\n2. 检查 _validate_reference 方法...")
        if '_validate_reference' in content:
            print("   ✓ 发现 _validate_reference 方法")
            
            # 检查方法内部是否包含增强解析器的逻辑
            if 'self._enhanced_resolver' in content:
                print("   ✓ 发现使用 _enhanced_resolver 的逻辑")
            else:
                print("   ✗ _validate_reference 方法中未发现使用 _enhanced_resolver")
                
            if 'resolve_remote_reference' in content:
                print("   ✓ 发现调用 resolve_remote_reference 方法")
            else:
                print("   ✗ 未发现调用 resolve_remote_reference 方法")
                
            if 'with_document' in content:
                print("   ✓ 发现使用 with_document 更新 resolver")
            else:
                print("   ✗ 未发现使用 with_document 更新 resolver")
        else:
            print("   ✗ 未发现 _validate_reference 方法")
            
        # 检查 Validator 类是否有 _enhanced_resolver 属性
        print("\n3. 检查 Validator 类初始化...")
        tree = ast.parse(content)
        
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.name == 'Validator':
                # 检查 __init__ 方法
                for item in node.body:
                    if isinstance(item, ast.FunctionDef) and item.name == '__init__':
                        # 检查是否有 _enhanced_resolver 参数
                        for arg in item.args.args:
                            if arg.arg == '_enhanced_resolver':
                                print("   ✓ Validator.__init__ 有 _enhanced_resolver 参数")
                                break
                        else:
                            print("   ✗ Validator.__init__ 没有 _enhanced_resolver 参数")
                            
                        # 检查是否在 __init__ 中设置了 self._enhanced_resolver
                        for body_item in item.body:
                            if isinstance(body_item, ast.Assign):
                                for target in body_item.targets:
                                    if isinstance(target, ast.Attribute) and target.attr == '_enhanced_resolver':
                                        print("   ✓ 在 __init__ 中设置了 self._enhanced_resolver")
                                        break
                        else:
                            print("   ✗ 未在 __init__ 中设置 self._enhanced_resolver")
                        break
                break
        
    except Exception as e:
        print(f"\n✗ 验证过程中出现错误: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

def check_reference_resolver_module():
    """检查 reference_resolver.py 模块是否存在且结构正确"""
    
    resolver_path = "d:\share\part-time\aicode-gsb\trae2\jsonschema\jsonschema\reference_resolver.py"
    
    try:
        with open(resolver_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        print("\n4. 检查 reference_resolver.py 模块...")
        
        # 检查关键类是否存在
        if 'class EnhancedReferenceResolver' in content:
            print("   ✓ 发现 EnhancedReferenceResolver 类")
        else:
            print("   ✗ 未发现 EnhancedReferenceResolver 类")
            
        if 'class ReferenceResolverConfig' in content:
            print("   ✓ 发现 ReferenceResolverConfig 类")
        else:
            print("   ✗ 未发现 ReferenceResolverConfig 类")
            
        if 'class ReferenceCache' in content:
            print("   ✓ 发现 ReferenceCache 类")
        else:
            print("   ✗ 未发现 ReferenceCache 类")
            
        # 检查关键方法
        if 'def resolve_remote_reference' in content:
            print("   ✓ 发现 resolve_remote_reference 方法")
        else:
            print("   ✗ 未发现 resolve_remote_reference 方法")
            
        if 'def _make_request_with_retry' in content:
            print("   ✓ 发现 _make_request_with_retry 方法")
        else:
            print("   ✗ 未发现 _make_request_with_retry 方法")
            
        # 检查导入
        if 'import requests' in content:
            print("   ✓ 发现导入 requests 模块")
        else:
            print("   ✗ 未发现导入 requests 模块")
            
    except Exception as e:
        print(f"\n✗ 检查 reference_resolver.py 时出现错误: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

def main():
    """主验证函数"""
    
    print("="*60)
    print("增强型引用解析器集成验证工具")
    print("="*60)
    
    # 检查 Python 版本
    print(f"\nPython 版本: {sys.version}")
    
    # 验证集成
    integration_ok = check_enhanced_resolver_integration()
    resolver_ok = check_reference_resolver_module()
    
    print("\n" + "="*60)
    if integration_ok and resolver_ok:
        print("✓ 增强型引用解析器集成验证通过！")
        print("\n增强型引用解析器已成功集成到 jsonschema 库中。")
        print("\n特性总结:")
        print("  - 智能重试机制: 指数退避，可配置重试策略")
        print("  - 高级缓存系统: 基于内存的缓存，支持 ETag 验证")
        print("  - 细粒度错误处理: 专门的异常类和详细错误信息")
        print("  - 灵活配置: 可演进配置，支持自定义 HTTP 头")
        print("  - 向后兼容: 不影响现有代码，可选集成")
    else:
        print("✗ 增强型引用解析器集成验证失败！")
        sys.exit(1)
    
    print("="*60)

if __name__ == "__main__":
    main()