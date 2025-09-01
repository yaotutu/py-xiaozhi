#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
本地ASR集成钩子
通过monkey patch的方式集成到现有系统，不修改原有代码
"""

import asyncio
from src.asr.extensions import initialize_local_asr_extensions, finalize_local_asr_audio_hooks
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


def _hook_audio_codec_initialization(Application):
    """
    钩住AudioCodec的初始化过程，在音频回调设置时自动安装钩子
    """
    try:
        # 导入AudioCodec类
        from src.audio.codecs.audio_codec import AudioCodec
        
        # 保存原有的set_encoded_audio_callback方法
        if not hasattr(AudioCodec, '_original_set_encoded_audio_callback'):
            AudioCodec._original_set_encoded_audio_callback = AudioCodec.set_encoded_audio_callback
        
        def set_encoded_audio_callback_with_hook(self, callback):
            """
            带钩子的设置编码回调方法
            """
            # 先调用原有方法
            self._original_set_encoded_audio_callback(callback)
            
            # 在回调设置后立即尝试安装本地ASR钩子
            try:
                # 找到对应的Application实例
                app_instance = Application.get_instance()
                if (hasattr(app_instance, 'audio_codec') and 
                    app_instance.audio_codec is self and
                    hasattr(app_instance, 'local_asr_integration')):
                    
                    logger.info("检测到音频回调设置，自动安装本地ASR钩子...")
                    finalize_local_asr_audio_hooks(app_instance)
                    
            except Exception as e:
                logger.error(f"自动安装音频钩子失败: {e}")
        
        # 替换方法
        import types
        AudioCodec.set_encoded_audio_callback = set_encoded_audio_callback_with_hook
        
        logger.info("✅ AudioCodec初始化钩子安装成功")
        
    except Exception as e:
        logger.error(f"安装AudioCodec初始化钩子失败: {e}")


def install_local_asr_hooks():
    """
    安装本地ASR集成钩子到Application类
    这个函数会修改Application类的方法，添加本地ASR支持
    """
    
    try:
        from src.application import Application
        
        # 保存原有的_run_application_core方法
        if not hasattr(Application, '_original_run_application_core'):
            Application._original_run_application_core = Application._run_application_core
        
        async def _run_application_core_with_local_asr(self, protocol: str, mode: str):
            """
            带本地ASR支持的应用程序核心运行逻辑
            """
            logger.info("启动应用程序（集成本地ASR支持）")
            
            try:
                # 在应用初始化前添加本地ASR扩展
                logger.info("初始化本地ASR扩展...")
                initialize_local_asr_extensions(self)
                
                # 调用原有的运行逻辑
                result = await self._original_run_application_core(protocol, mode)
                
                # 在应用完全初始化后安装音频钩子
                logger.info("检查并安装本地ASR音频钩子...")
                install_audio_codec_hooks(self)
                
                return result
                
            except Exception as e:
                logger.error(f"带本地ASR的应用启动失败: {e}")
                raise
        
        # 替换方法
        Application._run_application_core = _run_application_core_with_local_asr
        
        # 钩住AudioCodec的初始化过程
        _hook_audio_codec_initialization(Application)
        
        logger.info("✅ 本地ASR钩子安装成功")
        return True
        
    except Exception as e:
        logger.error(f"安装本地ASR钩子失败: {e}")
        return False


def install_audio_codec_hooks(application):
    """
    为已经初始化的application安装音频编解码钩子
    """
    try:
        if hasattr(application, 'audio_codec') and application.audio_codec:
            finalize_local_asr_audio_hooks(application)
            logger.info("✅ 音频编解码钩子安装成功")
        else:
            logger.warning("audio_codec未初始化，将延迟安装音频钩子")
            
            # 创建一个任务来监控audio_codec的初始化
            async def wait_for_audio_codec_and_install_hooks():
                max_attempts = 50  # 最多等待5秒
                attempt = 0
                
                while attempt < max_attempts:
                    if hasattr(application, 'audio_codec') and application.audio_codec:
                        finalize_local_asr_audio_hooks(application)
                        logger.info("✅ 延迟安装音频编解码钩子成功")
                        return
                    
                    await asyncio.sleep(0.1)
                    attempt += 1
                
                logger.warning("超时等待audio_codec初始化，音频钩子未安装")
            
            # 在事件循环中执行延迟安装
            if hasattr(application, '_main_loop') and application._main_loop:
                asyncio.run_coroutine_threadsafe(
                    wait_for_audio_codec_and_install_hooks(), 
                    application._main_loop
                )
                
    except Exception as e:
        logger.error(f"安装音频编解码钩子失败: {e}")


def test_local_asr_integration():
    """
    测试本地ASR集成功能
    """
    try:
        from src.application import Application
        
        app = Application.get_instance()
        
        if hasattr(app, 'test_local_asr'):
            logger.info("开始测试本地ASR集成...")
            
            # 创建异步任务测试
            async def run_test():
                try:
                    status = app.get_local_asr_status()
                    logger.info(f"本地ASR状态: {status}")
                    
                    if status.get('enabled'):
                        test_result = await app.test_local_asr()
                        logger.info(f"本地ASR连接测试结果: {test_result}")
                        return test_result
                    else:
                        logger.info("本地ASR未启用")
                        return False
                        
                except Exception as e:
                    logger.error(f"测试本地ASR失败: {e}")
                    return False
            
            if hasattr(app, '_main_loop') and app._main_loop:
                future = asyncio.run_coroutine_threadsafe(run_test(), app._main_loop)
                try:
                    result = future.result(timeout=10)
                    return result
                except asyncio.TimeoutError:
                    logger.error("本地ASR测试超时")
                    return False
            else:
                logger.warning("主事件循环未运行，无法测试本地ASR")
                return False
        else:
            logger.warning("本地ASR扩展方法未找到")
            return False
            
    except Exception as e:
        logger.error(f"测试本地ASR集成失败: {e}")
        return False