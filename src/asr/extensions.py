#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Application类的扩展方法
为现有Application类添加本地ASR功能，不修改原有代码
"""

from src.asr.integration import LocalASRIntegration
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


def add_local_asr_support(application):
    """
    为Application实例添加本地ASR支持
    此函数会动态添加方法到Application实例
    """
    
    # 创建本地ASR集成实例
    asr_integration = LocalASRIntegration(application)
    
    # 添加本地ASR集成属性
    application.local_asr_integration = asr_integration
    
    # 保存原有的手动录音方法
    application._original_start_manual_recording_impl = application._start_manual_recording_impl
    application._original_stop_manual_recording_impl = application._stop_manual_recording_impl
    
    async def _start_local_or_manual_recording_impl(self):
        """
        新的手动录音实现：优先使用本地ASR，回退到原有逻辑
        """
        logger.debug("触发录音 - 检查本地ASR是否可用")
        
        if hasattr(self, 'local_asr_integration') and self.local_asr_integration.local_asr.is_enabled():
            logger.info("使用本地ASR录音模式")
            await self.local_asr_integration.start_local_asr_recording()
        else:
            logger.info("本地ASR不可用，使用原有录音模式")
            await self._original_start_manual_recording_impl()
    
    async def _stop_local_or_manual_recording_impl(self):
        """
        新的停止录音实现：优先使用本地ASR，回退到原有逻辑
        """
        logger.debug("触发停止录音 - 检查本地ASR是否激活")
        
        if (hasattr(self, 'local_asr_integration') and 
            self.local_asr_integration.local_asr_active):
            logger.info("停止本地ASR录音模式")
            await self.local_asr_integration.stop_local_asr_recording()
        else:
            logger.info("本地ASR未激活，使用原有停止录音模式")
            await self._original_stop_manual_recording_impl()
    
    async def test_local_asr(self):
        """测试本地ASR功能"""
        if hasattr(self, 'local_asr_integration'):
            return await self.local_asr_integration.test_local_asr()
        return False
    
    def get_local_asr_status(self):
        """获取本地ASR状态"""
        if hasattr(self, 'local_asr_integration'):
            return self.local_asr_integration.get_status()
        return {"enabled": False, "reason": "未初始化"}
    
    # 动态添加方法到Application实例
    import types
    application._start_manual_recording_impl = types.MethodType(_start_local_or_manual_recording_impl, application)
    application._stop_manual_recording_impl = types.MethodType(_stop_local_or_manual_recording_impl, application)
    application.test_local_asr = types.MethodType(test_local_asr, application)
    application.get_local_asr_status = types.MethodType(get_local_asr_status, application)
    
    logger.info("✅ 本地ASR支持已添加到Application实例")
    
    return asr_integration


def add_audio_frame_hook(application):
    """
    为Application添加音频帧处理钩子
    在音频编码过程中拦截音频数据
    """
    
    if not hasattr(application, 'local_asr_integration'):
        logger.warning("本地ASR集成未初始化，跳过音频帧钩子添加")
        return
    
    # 检查AudioCodec是否存在
    if not (hasattr(application, 'audio_codec') and application.audio_codec):
        logger.warning("AudioCodec未初始化，无法添加音频帧钩子")
        return
    
    # 保存原有的音频编码回调
    if hasattr(application.audio_codec, '_encoded_audio_callback'):
        # 避免重复安装钩子
        if hasattr(application.audio_codec, '_original_encoded_audio_callback'):
            logger.info("音频钩子已安装，跳过重复安装")
            return
        
        application.audio_codec._original_encoded_audio_callback = application.audio_codec._encoded_audio_callback
        
        def _encoded_audio_callback_with_hook(encoded_data):
            """
            带本地ASR钩子的音频编码回调
            """
            # 先调用本地ASR处理
            if (hasattr(application, 'local_asr_integration') and 
                application.local_asr_integration.local_asr_active):
                # 异步调用本地ASR处理
                import asyncio
                try:
                    loop = asyncio.get_event_loop()
                    if loop.is_running():
                        loop.create_task(application.local_asr_integration.handle_audio_frame(encoded_data))
                except RuntimeError:
                    # 如果没有运行的事件循环，直接同步调用
                    asyncio.run(application.local_asr_integration.handle_audio_frame(encoded_data))
                
                # 如果是本地ASR模式，不发送到服务端
                logger.debug("本地ASR模式，不发送音频到服务端")
                return
            
            # 原有的编码发送逻辑
            if application.audio_codec._original_encoded_audio_callback:
                application.audio_codec._original_encoded_audio_callback(encoded_data)
        
        # 替换回调
        application.audio_codec._encoded_audio_callback = _encoded_audio_callback_with_hook
        
        logger.info("✅ 音频编码回调钩子已添加到AudioCodec")
    
    else:
        logger.warning("未找到audio_codec._encoded_audio_callback，无法添加音频帧钩子")


def initialize_local_asr_extensions(application):
    """
    初始化所有本地ASR扩展
    在Application初始化后调用此方法
    """
    try:
        logger.info("初始化本地ASR扩展...")
        
        # 添加本地ASR支持
        asr_integration = add_local_asr_support(application)
        
        # 添加音频帧钩子
        # 注意：这里可能需要延迟到audio_codec初始化完成后
        application._add_audio_frame_hook_when_ready = True
        
        logger.info("✅ 本地ASR扩展初始化完成")
        return True
        
    except Exception as e:
        logger.error(f"初始化本地ASR扩展失败: {e}")
        return False


def finalize_local_asr_audio_hooks(application):
    """
    完成音频钩子的添加（在audio_codec初始化后调用）
    """
    if hasattr(application, '_add_audio_frame_hook_when_ready') and application._add_audio_frame_hook_when_ready:
        try:
            add_audio_frame_hook(application)
            application._add_audio_frame_hook_when_ready = False
            logger.info("✅ 音频钩子延迟初始化完成")
        except Exception as e:
            logger.error(f"延迟初始化音频钩子失败: {e}")