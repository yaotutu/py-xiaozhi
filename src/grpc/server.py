#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
gRPC服务器管理

负责gRPC服务器的启动、停止和管理
"""

from typing import Optional

import grpc
from grpc import aio

from src.grpc.generated import voice_assistant_pb2_grpc
from src.grpc.service import VoiceAssistantServicer
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


class GRPCServer:
    """gRPC服务器管理类"""
    
    def __init__(self, application, host: str = "127.0.0.1", port: int = 50051):
        """
        初始化gRPC服务器
        
        Args:
            application: Application实例
            host: 监听主机地址
            port: 监听端口
        """
        self.app = application
        self.host = host
        self.port = port
        self.server: Optional[grpc.aio.Server] = None
        self.servicer: Optional[VoiceAssistantServicer] = None
        
    async def start(self):
        """启动gRPC服务器"""
        try:
            # 创建异步gRPC服务器
            self.server = grpc.aio.server()
            
            # 创建服务实现
            self.servicer = VoiceAssistantServicer(self.app)
            
            # 添加服务到服务器
            voice_assistant_pb2_grpc.add_VoiceAssistantServiceServicer_to_server(
                self.servicer, self.server
            )
            
            # 监听端口
            listen_addr = f'{self.host}:{self.port}'
            self.server.add_insecure_port(listen_addr)
            
            # 启动服务器
            await self.server.start()
            
            logger.info(f"✅ gRPC服务器已启动，监听地址: {listen_addr}")
            
            # 等待服务器关闭
            await self.server.wait_for_termination()
            
        except Exception as e:
            logger.error(f"gRPC服务器启动失败: {e}")
            raise
    
    async def stop(self):
        """停止gRPC服务器"""
        if self.server:
            logger.info("正在停止gRPC服务器...")
            await self.server.stop(grace=5.0)
            self.server = None
            self.servicer = None
            logger.info("gRPC服务器已停止")