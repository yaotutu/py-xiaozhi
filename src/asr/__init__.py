#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
ASR (Automatic Speech Recognition) 模块
包含所有语音识别相关功能
"""

# 导出主要类和函数
from .doubao_asr import DoubaoASRClient, DoubaoASRConfig
from .local_handler import LocalASRHandler, get_local_asr_handler
from .integration import LocalASRIntegration
from .hooks import install_local_asr_hooks

__all__ = [
    'DoubaoASRClient',
    'DoubaoASRConfig', 
    'LocalASRHandler',
    'get_local_asr_handler',
    'LocalASRIntegration',
    'install_local_asr_hooks'
]