# -*- coding: utf-8 -*-

"""
gRPC生成代码模块

包含由voice_assistant.proto生成的Python代码：
- voice_assistant_pb2: Protocol Buffers消息类
- voice_assistant_pb2_grpc: gRPC服务存根和服务端基类
"""

from .voice_assistant_pb2 import *
from .voice_assistant_pb2_grpc import *

__all__ = [
    # 消息类
    'StartRecordingRequest',
    'StartRecordingResponse', 
    'StopRecordingRequest',
    'StopRecordingResponse',
    
    # 服务类
    'VoiceAssistantServiceServicer',
    'VoiceAssistantServiceStub',
    'add_VoiceAssistantServiceServicer_to_server',
]