"""
调试模式功能测试脚本
运行此脚本验证调试模式是否正常工作
"""
import os
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))


def test_debug_mode():
    """测试调试模式配置"""
    print("\n" + "="*60)
    print("🧪 调试模式功能测试")
    print("="*60 + "\n")
    
    # 测试1: 检查环境变量
    print("测试 1: 检查环境变量")
    print("-" * 60)
    
    os.environ['DEBUG'] = 'true'
    os.environ['RELOAD'] = 'true'
    
    from src.core.config import get_settings
    
    settings = get_settings()
    
    print(f"✓ DEBUG 设置: {settings.debug}")
    print(f"✓ RELOAD 设置: {settings.reload}")
    print(f"✓ Host: {settings.host}:{settings.port}")
    print()
    
    # 测试2: 检查日志级别
    print("测试 2: 检查日志配置")
    print("-" * 60)
    
    from loguru import logger
    
    if settings.debug:
        print("✓ 日志级别: DEBUG (详细模式)")
    else:
        print("✓ 日志级别: INFO (标准模式)")
    print()
    
    # 测试3: 测试日志输出
    print("测试 3: 测试日志输出")
    print("-" * 60)
    
    logger.debug("这是一条 DEBUG 级别的日志")
    logger.info("这是一条 INFO 级别的日志")
    logger.warning("这是一条 WARNING 级别的日志")
    print()
    
    # 测试4: 显示可用端点
    print("测试 4: 可用的调试端点")
    print("-" * 60)
    print(f"✓ 健康检查: http://{settings.host}:{settings.port}/api/health")
    if settings.debug:
        print(f"✓ 调试信息: http://{settings.host}:{settings.port}/api/debug/info")
    else:
        print(f"✗ 调试信息端点已禁用 (DEBUG=false)")
    print()
    
    # 测试5: 启动脚本检查
    print("测试 5: 启动脚本检查")
    print("-" * 60)
    
    debug_script = Path("start-debug.ps1")
    prod_script = Path("start-prod.ps1")
    
    if debug_script.exists():
        print(f"✓ 调试模式启动脚本存在: {debug_script}")
    else:
        print(f"✗ 调试模式启动脚本不存在")
    
    if prod_script.exists():
        print(f"✓ 生产模式启动脚本存在: {prod_script}")
    else:
        print(f"✗ 生产模式启动脚本不存在")
    print()
    
    # 总结
    print("="*60)
    print("✅ 所有测试完成!")
    print("="*60)
    print("\n💡 提示:")
    print("   - 使用 .\\start-debug.ps1 启动调试模式")
    print("   - 使用 .\\start-prod.ps1 启动生产模式")
    print("   - 或直接修改 .env 文件中的 DEBUG 和 RELOAD 配置\n")


if __name__ == "__main__":
    try:
        test_debug_mode()
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
