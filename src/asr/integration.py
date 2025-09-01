#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
本地ASR集成模块
为Application类提供本地ASR功能的扩展方法
"""

import asyncio
from src.asr.local_handler import get_local_asr_handler
from src.constants.constants import DeviceState, ListeningMode
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


class LocalASRIntegration:
    """本地ASR集成助手类"""
    
    def __init__(self, application):
        """初始化，绑定到Application实例"""
        self.app = application
        self.local_asr = get_local_asr_handler()
        
        # 设置ASR结果回调
        self.local_asr.set_result_callback(self._on_local_asr_result)
        
        # 状态标志
        self.local_asr_active = False
        
        logger.info("本地ASR集成初始化完成")
    
    def _on_local_asr_result(self, text: str):
        """本地ASR识别结果回调"""
        logger.info(f"收到本地ASR结果: {text}")
        
        if text.strip():
            # 创建异步任务发送文本到服务端
            if self.app._main_loop:
                asyncio.run_coroutine_threadsafe(
                    self._send_text_to_server(text.strip()), 
                    self.app._main_loop
                )
        else:
            logger.info("本地ASR未识别到有效文本")
    
    async def _send_text_to_server(self, text: str):
        """发送识别的文本到服务端"""
        try:
            logger.info(f"发送本地ASR识别的文本到服务端: {text}")
            
            # 使用Application的文本发送方法（和CLI输入文字一样的处理方式）
            if hasattr(self.app, '_send_text_tts'):
                await self.app._send_text_tts(text)
                logger.info("✅ 文本已通过TTS服务发送")
            else:
                logger.warning("_send_text_tts方法不可用，尝试直接发送")
                # 备用方案：直接使用协议发送
                if self.app.protocol:
                    await self.app.protocol.send_text(text)
                    logger.info("✅ 文本已直接发送到服务端")
                else:
                    logger.error("协议未初始化，无法发送文本")
                
        except Exception as e:
            logger.error(f"发送文本到服务端失败: {e}")
    
    async def start_local_asr_recording(self):
        """开始本地ASR录音（替代原有的手动录音）"""
        if not self.local_asr.is_enabled():
            logger.info("本地ASR未启用，使用原有录音逻辑")
            return await self._fallback_to_original_recording()
        
        try:
            logger.info("🎙️ 开始本地ASR录音模式")
            
            # 设置本地ASR活跃状态
            self.local_asr_active = True
            
            # 开始本地ASR录音
            success = await self.local_asr.start_recording()
            if not success:
                logger.error("启动本地ASR录音失败，使用原有逻辑")
                self.local_asr_active = False
                return await self._fallback_to_original_recording()
            
            # 简化的状态管理 - 只管理本地ASR，不涉及网络协议
            logger.info("✅ 本地ASR录音已启动，等待音频数据...")
            return True
                
        except Exception as e:
            logger.error(f"启动本地ASR录音失败: {e}")
            self.local_asr_active = False
            # 回退到原有逻辑
            await self._fallback_to_original_recording()
    
    async def stop_local_asr_recording(self):
        """停止本地ASR录音并进行识别"""
        if not self.local_asr_active:
            logger.info("本地ASR未激活，使用原有停止录音逻辑")
            return await self._fallback_to_stop_recording()
        
        try:
            logger.info("⏹️ 停止本地ASR录音模式")
            
            # 停止本地ASR并获取识别结果
            result = await self.local_asr.stop_recording_and_recognize()
            
            # 重置状态
            self.local_asr_active = False
            
            if result:
                logger.info(f"本地ASR识别完成: {result}")
                # 注意：结果回调已经在LocalASRHandler中自动触发，这里不需要重复调用
            else:
                logger.info("本地ASR未识别到内容")
            
            return result
                
        except Exception as e:
            logger.error(f"停止本地ASR录音失败: {e}")
            self.local_asr_active = False
            await self._fallback_to_stop_recording()
    
    async def handle_audio_frame(self, audio_frame: bytes):
        """处理音频帧（在原有音频处理流程中调用）"""
        if self.local_asr_active and self.local_asr.is_enabled():
            # 将音频帧添加到本地ASR
            await self.local_asr.add_audio_frame(audio_frame)
    
    async def _fallback_to_original_recording(self):
        """回退到原有的录音逻辑"""
        logger.info("使用原有手动录音逻辑")
        # 使用原有方法，避免递归
        if hasattr(self.app, '_original_start_manual_recording_impl'):
            await self.app._original_start_manual_recording_impl()
        else:
            logger.warning("原有录音方法不可用")
    
    async def _fallback_to_stop_recording(self):
        """回退到原有的停止录音逻辑"""
        logger.info("使用原有停止录音逻辑")
        # 使用原有方法，避免递归
        if hasattr(self.app, '_original_stop_manual_recording_impl'):
            await self.app._original_stop_manual_recording_impl()
        else:
            logger.warning("原有停止录音方法不可用")
    
    async def test_local_asr(self):
        """测试本地ASR功能"""
        if not self.local_asr.is_enabled():
            logger.info("本地ASR未启用")
            return False
        
        return await self.local_asr.test_connection()
    
    def get_status(self) -> dict:
        """获取本地ASR状态"""
        base_status = self.local_asr.get_status_info()
        base_status.update({
            "integration_active": self.local_asr_active,
            "app_device_state": self.app.device_state.name if hasattr(self.app.device_state, 'name') else str(self.app.device_state)
        })
        return base_status
    
    async def cleanup(self):
        """清理资源"""
        self.local_asr_active = False
        await self.local_asr.cleanup()