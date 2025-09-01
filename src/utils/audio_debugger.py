"""
音频调试工具 - 独立的调试功能，不与业务逻辑耦合
"""

import os
import wave
from datetime import datetime
from typing import List, Optional

import opuslib

from src.utils.config_manager import ConfigManager
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


class AudioDebugger:
    """音频调试工具类"""
    
    def __init__(self):
        self.config = ConfigManager.get_instance()
        # 通过配置控制是否启用调试功能
        self.enabled = self.config.get_config("DEBUG.AUDIO_SAVE_ENABLED", False)
        self.debug_dir = self.config.get_config("DEBUG.AUDIO_SAVE_DIR", "debug")
        
        if self.enabled:
            os.makedirs(self.debug_dir, exist_ok=True)
            logger.info(f"音频调试器已启用，文件保存至: {self.debug_dir}/")
        else:
            logger.debug("音频调试器已禁用")
    
    def save_manual_recording(self, audio_frames: List[bytes]) -> Optional[str]:
        """
        保存手动录音的音频帧为WAV文件
        
        Args:
            audio_frames: Opus编码的音频帧列表
            
        Returns:
            保存的文件路径，如果禁用或失败则返回None
        """
        if not self.enabled:
            return None
            
        if not audio_frames:
            logger.warning("没有音频帧可保存")
            return None
        
        try:
            # 生成文件名
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"manual_recording_{timestamp}.wav"
            filepath = os.path.join(self.debug_dir, filename)
            
            # 解码并保存
            return self._save_opus_frames_as_wav(audio_frames, filepath)
            
        except Exception as e:
            logger.error(f"保存调试音频失败: {e}")
            return None
    
    def _save_opus_frames_as_wav(self, audio_frames: List[bytes], filepath: str) -> Optional[str]:
        """
        将Opus帧解码并保存为WAV文件
        """
        try:
            # 创建Opus解码器
            decoder = opuslib.Decoder(16000, 1)  # 16kHz, 单声道
            
            # 解码所有Opus帧为PCM数据
            pcm_data = bytearray()
            decoded_frames = 0
            
            for frame in audio_frames:
                try:
                    decoded = decoder.decode(frame, 160)  # 160 samples per 10ms frame at 16kHz
                    pcm_data.extend(decoded)
                    decoded_frames += 1
                except Exception as e:
                    logger.warning(f"解码音频帧失败: {e}")
                    continue
            
            if not pcm_data:
                logger.warning("没有成功解码的音频数据")
                return None
            
            # 保存为WAV文件
            with wave.open(filepath, 'wb') as wav_file:
                wav_file.setnchannels(1)  # 单声道
                wav_file.setsampwidth(2)  # 16-bit
                wav_file.setframerate(16000)  # 16kHz
                wav_file.writeframes(pcm_data)
            
            duration_ms = len(pcm_data) / 2 / 16  # 16bit/sample, 16kHz
            logger.info(f"📁 调试音频已保存: {filepath}")
            logger.info(f"   音频信息: {decoded_frames}/{len(audio_frames)}帧, "
                       f"{len(pcm_data)}字节PCM, {duration_ms:.1f}ms")
            
            return filepath
            
        except Exception as e:
            logger.error(f"保存WAV文件失败: {e}")
            return None


# 全局调试器实例（懒加载）
_audio_debugger = None


def get_audio_debugger() -> AudioDebugger:
    """获取音频调试器实例"""
    global _audio_debugger
    if _audio_debugger is None:
        _audio_debugger = AudioDebugger()
    return _audio_debugger