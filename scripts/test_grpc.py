#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
gRPC功能测试启动脚本

这个脚本用于快速测试gRPC服务集成：
1. 启动主应用程序（启用gRPC服务器）
2. 在另一个终端窗口运行测试客户端
"""

import asyncio
import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.grpc.test_client import main as test_client_main


async def main():
    """主测试入口"""
    print("gRPC功能集成测试")
    print("=" * 50)
    
    if len(sys.argv) > 1 and sys.argv[1] == "client":
        print("启动gRPC测试客户端...")
        # 清除命令行参数，避免传递给test_client
        original_argv = sys.argv.copy()
        sys.argv = [sys.argv[0]]  # 只保留脚本名
        try:
            await test_client_main()
        finally:
            sys.argv = original_argv  # 恢复原始参数
    else:
        print("使用说明:")
        print("1. 启动主应用程序（确保config.json中GRPC_SERVER.ENABLED=true）:")
        print("   python main.py")
        print("")
        print("2. 在另一个终端窗口运行测试客户端:")
        print("   python test_grpc.py client")
        print("")
        print("   或者直接运行:")
        print("   python src/grpc/test_client.py")
        print("")
        print("注意: 确保已安装gRPC依赖:")
        print("   pip install grpcio grpcio-tools")


if __name__ == "__main__":
    asyncio.run(main())