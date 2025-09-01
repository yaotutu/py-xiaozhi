#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
服务层模块
为gRPC等外部接口提供高层业务服务
"""

from .voice_service import VoiceAssistantService

__all__ = [
    'VoiceAssistantService'
]