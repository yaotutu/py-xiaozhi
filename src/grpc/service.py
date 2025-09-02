#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
gRPC服务实现

实现语音助手的gRPC服务业务逻辑 - 录制控制功能
"""

from src.grpc.generated import voice_assistant_pb2
from src.grpc.generated import voice_assistant_pb2_grpc
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


class VoiceAssistantServicer(voice_assistant_pb2_grpc.VoiceAssistantServiceServicer):
    """语音助手gRPC服务实现 - 录制控制"""
    
    def __init__(self, application):
        """
        初始化gRPC服务
        
        Args:
            application: Application实例，用于调用录制功能
        """
        self.app = application
        logger.info("语音助手gRPC服务初始化完成（录制控制）")
    
    async def StartRecording(self, request, context):
        """开始录制（对应b键功能）"""
        logger.info("gRPC请求：开始录制")
        
        try:
            # 调用Application的手动录制开始方法
            if hasattr(self.app, 'start_manual_recording'):
                await self.app.start_manual_recording()
                logger.info("录制已通过gRPC开始")
                return voice_assistant_pb2.StartRecordingResponse(
                    success=True,
                    message="录制已开始"
                )
            else:
                error_msg = "应用程序不支持手动录制功能"
                logger.error(error_msg)
                return voice_assistant_pb2.StartRecordingResponse(
                    success=False,
                    message=error_msg
                )
                
        except Exception as e:
            error_msg = f"开始录制失败: {e}"
            logger.error(error_msg)
            return voice_assistant_pb2.StartRecordingResponse(
                success=False,
                message=error_msg
            )
    
    async def StopRecording(self, request, context):
        """停止录制（对应e键功能）"""
        logger.info("gRPC请求：停止录制")
        
        try:
            # 调用Application的手动录制停止方法
            if hasattr(self.app, 'stop_manual_recording'):
                await self.app.stop_manual_recording()
                logger.info("录制已通过gRPC停止")
                return voice_assistant_pb2.StopRecordingResponse(
                    success=True,
                    message="录制已停止"
                )
            else:
                error_msg = "应用程序不支持手动录制功能"
                logger.error(error_msg)
                return voice_assistant_pb2.StopRecordingResponse(
                    success=False,
                    message=error_msg
                )
                
        except Exception as e:
            error_msg = f"停止录制失败: {e}"
            logger.error(error_msg)
            return voice_assistant_pb2.StopRecordingResponse(
                success=False,
                message=error_msg
            )