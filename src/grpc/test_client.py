#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
gRPC测试客户端

用于测试语音助手gRPC服务的录制控制功能
"""

import asyncio
import sys
from typing import Optional

import grpc
from grpc import aio

from src.grpc.generated import voice_assistant_pb2
from src.grpc.generated import voice_assistant_pb2_grpc


class VoiceAssistantTestClient:
    """语音助手gRPC测试客户端"""
    
    def __init__(self, server_address: str = "127.0.0.1:50051"):
        """
        初始化测试客户端
        
        Args:
            server_address: gRPC服务器地址
        """
        self.server_address = server_address
        self.channel: Optional[grpc.aio.Channel] = None
        self.stub: Optional[voice_assistant_pb2_grpc.VoiceAssistantServiceStub] = None
        
    async def connect(self):
        """连接到gRPC服务器"""
        try:
            print(f"正在连接到 gRPC 服务器: {self.server_address}")
            self.channel = grpc.aio.insecure_channel(self.server_address)
            self.stub = voice_assistant_pb2_grpc.VoiceAssistantServiceStub(self.channel)
            
            # 测试连接
            await self._test_connection()
            print("✅ 成功连接到 gRPC 服务器")
            
        except Exception as e:
            print(f"❌ 连接失败: {e}")
            raise
    
    async def _test_connection(self):
        """测试连接是否正常"""
        # 尝试调用StartRecording来测试连接
        try:
            request = voice_assistant_pb2.StartRecordingRequest()
            response = await self.stub.StartRecording(request, timeout=5.0)
            # 连接测试成功，不论录制是否真的开始了
            print(f"连接测试响应: {response.message}")
        except grpc.RpcError as e:
            if e.code() != grpc.StatusCode.UNIMPLEMENTED:
                raise e
    
    async def test_recording_control(self):
        """测试录制控制功能"""
        print("\n=== 测试录制控制功能 ===")
        
        # 测试开始录制
        print("1. 测试开始录制...")
        try:
            request = voice_assistant_pb2.StartRecordingRequest()
            response = await self.stub.StartRecording(request, timeout=10.0)
            print(f"开始录制响应: success={response.success}, message={response.message}")
        except Exception as e:
            print(f"开始录制失败: {e}")
            return False
        
        # 等待一段时间
        print("等待 3 秒...")
        await asyncio.sleep(3.0)
        
        # 测试停止录制
        print("2. 测试停止录制...")
        try:
            request = voice_assistant_pb2.StopRecordingRequest()
            response = await self.stub.StopRecording(request, timeout=10.0)
            print(f"停止录制响应: success={response.success}, message={response.message}")
        except Exception as e:
            print(f"停止录制失败: {e}")
            return False
        
        return True
    
    async def interactive_test(self):
        """交互式测试模式"""
        print("\n=== 交互式测试模式 ===")
        print("命令:")
        print("  r  - 开始录制")
        print("  s  - 停止录制") 
        print("  q  - 退出")
        
        while True:
            try:
                command = input("\n请输入命令: ").strip().lower()
                
                if command == 'q':
                    break
                elif command == 'r':
                    print("正在开始录制...")
                    request = voice_assistant_pb2.StartRecordingRequest()
                    response = await self.stub.StartRecording(request)
                    print(f"结果: {response.message}")
                elif command == 's':
                    print("正在停止录制...")
                    request = voice_assistant_pb2.StopRecordingRequest()
                    response = await self.stub.StopRecording(request)
                    print(f"结果: {response.message}")
                else:
                    print("无效命令")
                    
            except KeyboardInterrupt:
                print("\n退出交互模式")
                break
            except Exception as e:
                print(f"命令执行失败: {e}")
    
    async def close(self):
        """关闭连接"""
        if self.channel:
            await self.channel.close()
            print("连接已关闭")


async def main():
    """主测试函数"""
    # 解析命令行参数
    server_address = "127.0.0.1:50051"
    if len(sys.argv) > 1:
        server_address = sys.argv[1]
    
    client = VoiceAssistantTestClient(server_address)
    
    try:
        # 连接服务器
        await client.connect()
        
        # 基本功能测试
        print("\n开始基本功能测试...")
        await client.test_recording_control()
        
        # 交互式测试
        await client.interactive_test()
        
    except KeyboardInterrupt:
        print("\n测试被用户中断")
    except Exception as e:
        print(f"测试失败: {e}")
    finally:
        await client.close()


if __name__ == "__main__":
    print("语音助手 gRPC 测试客户端")
    print("用法: python test_client.py [服务器地址:端口]")
    print("默认连接: 127.0.0.1:50051")
    
    asyncio.run(main())