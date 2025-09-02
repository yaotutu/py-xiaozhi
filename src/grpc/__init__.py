# -*- coding: utf-8 -*-

"""
gRPC服务模块

提供语音助手的核心功能gRPC接口：
- 录制控制（开始/停止录制）
- ASR结果订阅（语音转文字结果推送）
"""

from .server import GRPCServer
from .service import VoiceAssistantServicer

__all__ = [
    'GRPCServer',
    'VoiceAssistantServicer',
]