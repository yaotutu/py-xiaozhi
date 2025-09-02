#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
本地ASR处理器
整合多种ASR服务到现有系统，实现按键式本地语音识别
支持DoubaoASR和阿里云ASR
"""

import asyncio
from typing import List, Optional, Callable
from src.asr.doubao_asr import DoubaoASRClient, DoubaoASRConfig
from src.asr.aliyun_asr import AliyunASRClient, AliyunASRConfig
from src.utils.config_manager import ConfigManager
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


class LocalASRHandler:
    """
    本地ASR处理器
    负责集成多种ASR服务到现有的按键系统中
    """
    
    def __init__(self):
        """初始化本地ASR处理器"""
        self.config_manager = ConfigManager.get_instance()
        
        # ASR客户端
        self.asr_client = None
        self.provider = None
        self.enabled = False
        
        # 状态管理
        self.is_recording = False
        self.audio_frames = []  # 缓存音频帧
        
        # 回调函数
        self.on_recognition_result: Optional[Callable[[str], None]] = None
        
        # 从配置加载设置
        self._load_config()
        
    def _load_config(self):
        """加载配置"""
        try:
            # 检查是否启用本地ASR
            self.enabled = self.config_manager.get_config("LOCAL_ASR.ENABLED", False)
            
            if not self.enabled:
                logger.info("本地ASR功能未启用")
                return
            
            # 获取ASR提供商
            self.provider = self.config_manager.get_config("LOCAL_ASR.PROVIDER", "doubao").lower()
            logger.info(f"ASR提供商: {self.provider}")
            
            if self.provider == "doubao":
                self._init_doubao_asr()
            elif self.provider == "aliyun":
                self._init_aliyun_asr()
            else:
                logger.error(f"不支持的ASR提供商: {self.provider}")
                self.enabled = False
                return
            
            if self.asr_client:
                logger.info("本地ASR处理器初始化成功")
            else:
                logger.error("ASR客户端初始化失败")
                self.enabled = False
            
        except Exception as e:
            logger.error(f"加载本地ASR配置失败: {e}")
            self.enabled = False
    
    def _init_doubao_asr(self):
        """初始化DoubaoASR"""
        try:
            # 获取DoubaoASR配置
            asr_config_dict = self.config_manager.get_config("LOCAL_ASR.DOUBAO_ASR", {})
            
            if not asr_config_dict.get("appid") or not asr_config_dict.get("access_token"):
                logger.warning("DoubaoASR配置不完整")
                return
            
            # 创建DoubaoASR配置
            asr_config = DoubaoASRConfig(
                appid=asr_config_dict["appid"],
                cluster=asr_config_dict.get("cluster", "volcengine_input_common"),
                access_token=asr_config_dict["access_token"],
                uid=asr_config_dict.get("uid", "py_xiaozhi_local"),
                language=asr_config_dict.get("language", "zh-CN"),
                sample_rate=asr_config_dict.get("sample_rate", 16000),
                channels=asr_config_dict.get("channels", 1),
                bits=asr_config_dict.get("bits", 16)
            )
            
            # 创建ASR客户端
            self.asr_client = DoubaoASRClient(asr_config, on_result_callback=self._on_asr_result)
            
            logger.info(f"DoubaoASR初始化成功")
            logger.info(f"  App ID: {asr_config.appid}")
            logger.info(f"  集群: {asr_config.cluster}")
            logger.info(f"  语言: {asr_config.language}")
            
        except Exception as e:
            logger.error(f"初始化DoubaoASR失败: {e}")
    
    def _init_aliyun_asr(self):
        """初始化阿里云ASR"""
        try:
            # 获取阿里云ASR配置
            asr_config_dict = self.config_manager.get_config("LOCAL_ASR.ALIYUN_ASR", {})
            
            # 检查配置完整性
            has_keys = asr_config_dict.get("access_key_id") and asr_config_dict.get("access_key_secret")
            has_token = asr_config_dict.get("token")
            has_app_key = asr_config_dict.get("app_key")
            
            if not has_app_key:
                logger.warning("阿里云ASR配置缺少app_key")
                return
            
            if not has_keys and not has_token:
                logger.warning("阿里云ASR配置不完整，需要access_key_id+access_key_secret或token")
                return
            
            # 如果两种认证方式都有，优先使用Token（避免权限问题）
            if has_token:
                logger.info("检测到Token配置，将使用Token方式认证")
                # 清空Access Key以避免Token获取
                asr_config_dict = asr_config_dict.copy()
                asr_config_dict["access_key_id"] = None
                asr_config_dict["access_key_secret"] = None
            
            # 创建阿里云ASR配置
            asr_config = AliyunASRConfig(
                access_key_id=asr_config_dict.get("access_key_id"),
                access_key_secret=asr_config_dict.get("access_key_secret"),
                token=asr_config_dict.get("token"),
                app_key=asr_config_dict["app_key"],
                sample_rate=asr_config_dict.get("sample_rate", 16000),
                channels=asr_config_dict.get("channels", 1),
                bits=asr_config_dict.get("bits", 16),
                format=asr_config_dict.get("format", "wav")
            )
            
            # 创建ASR客户端
            self.asr_client = AliyunASRClient(asr_config, on_result_callback=self._on_asr_result)
            
            logger.info(f"阿里云ASR初始化成功")
            logger.info(f"  App Key: {asr_config.app_key}")
            logger.info(f"  认证方式: {'密钥对' if has_keys else 'Token'}")
            logger.info(f"  音频格式: {asr_config.format}")
            
        except Exception as e:
            logger.error(f"初始化阿里云ASR失败: {e}")
            # 如果初始化失败但配置有问题，输出配置错误信息
            if "无法获取有效的访问Token" in str(e):
                logger.error("请检查阿里云ASR的access_key_id和access_key_secret是否正确")
            elif "无效的过期时间格式" in str(e):
                logger.error("阿里云Token获取失败，可能是网络问题或密钥错误")
    
    def _on_asr_result(self, text: str):
        """ASR识别结果回调"""
        logger.info(f"本地ASR识别结果: {text}")
        
        # 执行外部回调
        if self.on_recognition_result:
            try:
                self.on_recognition_result(text)
            except Exception as e:
                logger.error(f"执行ASR结果回调失败: {e}")
    
    def set_result_callback(self, callback: Callable[[str], None]):
        """设置识别结果回调函数"""
        self.on_recognition_result = callback
    
    def is_enabled(self) -> bool:
        """检查是否启用"""
        return self.enabled and self.asr_client is not None
    
    async def start_recording(self):
        """开始录音（对应b键按下）"""
        if not self.is_enabled():
            logger.debug("本地ASR未启用，跳过录音")
            return False
        
        if self.is_recording:
            logger.warning("已在录音中，忽略重复开始请求")
            return True
        
        try:
            logger.info("🎙️ 本地ASR开始录音...")
            self.is_recording = True
            self.audio_frames.clear()
            
            return True
            
        except Exception as e:
            logger.error(f"开始本地ASR录音失败: {e}")
            self.is_recording = False
            return False
    
    async def add_audio_frame(self, audio_frame: bytes):
        """添加音频帧到缓冲区"""
        if not self.is_recording:
            return
        
        if audio_frame:
            self.audio_frames.append(audio_frame)
            logger.debug(f"添加音频帧，当前缓存: {len(self.audio_frames)} 帧")
    
    async def stop_recording_and_recognize(self):
        """停止录音并进行识别（对应e键释放）"""
        if not self.is_enabled():
            logger.debug("本地ASR未启用，跳过识别")
            return None
        
        if not self.is_recording:
            logger.warning("没有正在进行的录音")
            return None
        
        try:
            logger.info("⏹️ 本地ASR停止录音，开始识别...")
            self.is_recording = False
            
            if not self.audio_frames:
                logger.warning("没有录制到音频数据")
                return ""
            
            # 记录音频信息
            frame_count = len(self.audio_frames)
            total_bytes = sum(len(frame) for frame in self.audio_frames)
            logger.info(f"准备识别音频: {frame_count} 帧, {total_bytes} 字节")
            
            # 执行语音识别
            audio_frames_copy = self.audio_frames.copy()  # 复制数据
            self.audio_frames.clear()  # 清空缓存
            
            result = await self.asr_client.recognize_speech(audio_frames_copy, "opus")
            
            if result:
                logger.info(f"✅ 本地ASR识别成功: {result}")
            else:
                logger.info("🔇 本地ASR未识别到有效语音")
            
            return result
            
        except Exception as e:
            logger.error(f"本地ASR识别失败: {e}")
            return None
        finally:
            self.is_recording = False
            self.audio_frames.clear()
    
    async def test_connection(self) -> bool:
        """测试ASR连接"""
        if not self.is_enabled():
            return False
        
        try:
            logger.info("测试本地ASR连接...")
            result = await self.asr_client.test_connection()
            
            if result:
                logger.info("✅ 本地ASR连接测试成功")
            else:
                logger.error("❌ 本地ASR连接测试失败")
            
            return result
            
        except Exception as e:
            logger.error(f"本地ASR连接测试失败: {e}")
            return False
    
    def get_status_info(self) -> dict:
        """获取状态信息"""
        return {
            "enabled": self.enabled,
            "provider": self.provider,
            "connected": self.asr_client is not None,
            "recording": self.is_recording,
            "cached_frames": len(self.audio_frames) if self.is_recording else 0,
            "ready": self.is_enabled() and (not self.is_recording or self.asr_client.is_ready())
        }
    
    async def cleanup(self):
        """清理资源"""
        try:
            self.is_recording = False
            self.audio_frames.clear()
            
            if self.asr_client:
                # DoubaoASR客户端目前没有cleanup方法，将来如果需要可以添加
                pass
            
            logger.info("本地ASR处理器资源清理完成")
            
        except Exception as e:
            logger.error(f"清理本地ASR处理器失败: {e}")


# 全局实例
_local_asr_handler_instance = None


def get_local_asr_handler() -> LocalASRHandler:
    """获取本地ASR处理器实例（单例模式）"""
    global _local_asr_handler_instance
    
    if _local_asr_handler_instance is None:
        _local_asr_handler_instance = LocalASRHandler()
    
    return _local_asr_handler_instance