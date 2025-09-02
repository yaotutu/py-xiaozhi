#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
ASR测试脚本
支持录音并使用配置的ASR服务进行语音识别测试
"""

import sys
import os
import asyncio
import sounddevice as sd
import numpy as np
import opuslib
import time
from datetime import datetime

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.asr.local_handler import LocalASRHandler
from src.utils.config_manager import ConfigManager
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


class ASRTester:
    """ASR测试器"""
    
    def __init__(self):
        """初始化测试器"""
        self.config_manager = ConfigManager.get_instance()
        self.asr_handler = LocalASRHandler()
        
        # 音频参数
        self.sample_rate = 16000
        self.channels = 1
        self.chunk_size = 960  # 60ms at 16kHz
        
        # Opus编码器
        self.opus_encoder = opuslib.Encoder(
            fs=self.sample_rate, 
            channels=self.channels,
            application=opuslib.APPLICATION_VOIP
        )
        
        # 录音状态
        self.recording = False
        self.audio_frames = []
        
        print("🎙️ ASR测试器初始化完成")
        
    def show_status(self):
        """显示ASR状态"""
        status = self.asr_handler.get_status_info()
        
        print("\n" + "="*50)
        print("📊 ASR状态信息")
        print("="*50)
        print(f"启用状态: {'✅ 已启用' if status['enabled'] else '❌ 未启用'}")
        print(f"ASR提供商: {status['provider'].upper() if status['provider'] else '未知'}")
        print(f"连接状态: {'✅ 已连接' if status['connected'] else '❌ 未连接'}")
        print(f"准备状态: {'✅ 就绪' if status['ready'] else '❌ 未就绪'}")
        print(f"录音状态: {'🎙️ 录音中' if status['recording'] else '⏹️ 空闲'}")
        
        if status['cached_frames'] > 0:
            print(f"缓存帧数: {status['cached_frames']}")
        
        print("="*50)
        
    async def test_connection(self):
        """测试ASR连接"""
        print("\n🔄 测试ASR连接...")
        
        if not self.asr_handler.is_enabled():
            print("❌ ASR未启用，请检查配置")
            return False
            
        success = await self.asr_handler.test_connection()
        
        if success:
            print("✅ ASR连接测试成功")
        else:
            print("❌ ASR连接测试失败，请检查配置")
            
        return success
    
    def start_recording(self):
        """开始录音"""
        print("\n🎙️ 开始录音，按Enter键停止...")
        
        self.recording = True
        self.audio_frames = []
        
        # 音频录制回调函数
        def audio_callback(indata, frames, time, status):
            if status:
                print(f"录音状态: {status}")
                
            if self.recording:
                # 转换为16位PCM格式
                audio_data = (indata[:, 0] * 32767).astype(np.int16)
                
                # 编码为Opus格式
                try:
                    opus_frame = self.opus_encoder.encode(audio_data.tobytes(), frame_size=self.chunk_size)
                    self.audio_frames.append(opus_frame)
                except Exception as e:
                    logger.warning(f"Opus编码失败: {e}")
        
        # 开始录制
        with sd.InputStream(
            callback=audio_callback,
            channels=self.channels,
            samplerate=self.sample_rate,
            blocksize=self.chunk_size,
            dtype=np.float32
        ):
            input("按Enter键停止录音...")
            
        self.recording = False
        print(f"📹 录音结束，共录制 {len(self.audio_frames)} 个音频帧")
        
        return self.audio_frames
    
    async def recognize_audio(self, audio_frames):
        """识别音频"""
        if not audio_frames:
            print("❌ 没有音频数据")
            return None
            
        print("🔄 开始语音识别...")
        start_time = time.time()
        
        # 使用ASR handler进行识别
        try:
            # 启动录音模式
            await self.asr_handler.start_recording()
            
            # 添加音频帧
            for frame in audio_frames:
                await self.asr_handler.add_audio_frame(frame)
            
            # 停止录音并获取识别结果
            result = await self.asr_handler.stop_recording_and_recognize()
            
            end_time = time.time()
            duration = end_time - start_time
            
            print(f"⏱️ 识别耗时: {duration:.2f}秒")
            
            if result:
                print(f"✅ 识别结果: {result}")
            else:
                print("🔇 未识别到有效语音")
                
            return result
            
        except Exception as e:
            print(f"❌ 识别失败: {e}")
            logger.error(f"ASR识别异常: {e}")
            return None
    
    async def test_with_file(self, audio_file_path):
        """使用音频文件测试"""
        if not os.path.exists(audio_file_path):
            print(f"❌ 音频文件不存在: {audio_file_path}")
            return
            
        print(f"📁 使用音频文件测试: {audio_file_path}")
        
        try:
            # 读取音频文件（这里简化处理，实际可能需要更复杂的音频文件解析）
            print("🔄 读取音频文件...")
            
            # 这里需要根据文件格式进行相应的解析
            # 为了简化，这个功能需要进一步实现
            print("⚠️ 音频文件测试功能待实现")
            
        except Exception as e:
            print(f"❌ 音频文件测试失败: {e}")
    
    def show_help(self):
        """显示帮助信息"""
        help_text = """
🎙️ ASR测试脚本使用说明
======================================

功能命令:
  status    - 显示ASR状态信息
  test      - 测试ASR连接
  record    - 录音并进行语音识别
  help      - 显示此帮助信息
  quit/exit - 退出程序

使用步骤:
1. 运行 'status' 查看ASR配置状态
2. 运行 'test' 测试ASR连接
3. 运行 'record' 开始录音测试
4. 按照提示进行语音录制和识别

注意事项:
- 确保麦克风设备正常工作
- 检查config/config.json中的ASR配置
- 录音时保持环境相对安静
======================================
        """
        print(help_text)


async def main():
    """主函数"""
    print("🎙️ ASR测试脚本启动")
    print(f"⏰ 启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    try:
        tester = ASRTester()
        tester.show_help()
        
        while True:
            print("\n" + "-"*30)
            command = input("请输入命令 (help查看帮助): ").strip().lower()
            
            if command in ['quit', 'exit', 'q']:
                print("👋 退出ASR测试脚本")
                break
                
            elif command == 'help':
                tester.show_help()
                
            elif command == 'status':
                tester.show_status()
                
            elif command == 'test':
                await tester.test_connection()
                
            elif command == 'record':
                print("\n🎙️ 开始录音测试")
                
                # 显示当前状态
                tester.show_status()
                
                if not tester.asr_handler.is_enabled():
                    print("❌ ASR未启用，无法进行录音测试")
                    continue
                
                # 录音
                audio_frames = tester.start_recording()
                
                if audio_frames:
                    # 识别
                    result = await tester.recognize_audio(audio_frames)
                    
                    if result:
                        print(f"\n🎯 最终识别结果: 『{result}』")
                    else:
                        print("\n🔇 未能识别出有效语音内容")
                else:
                    print("❌ 录音失败")
                    
            elif command.startswith('file '):
                # 文件测试功能
                file_path = command[5:].strip()
                await tester.test_with_file(file_path)
                
            elif command == '':
                continue  # 空输入跳过
                
            else:
                print(f"❌ 未知命令: {command}")
                print("输入 'help' 查看可用命令")
                
    except KeyboardInterrupt:
        print("\n\n⚠️ 用户中断程序")
    except Exception as e:
        print(f"\n❌ 程序异常: {e}")
        logger.error(f"ASR测试脚本异常: {e}")
    finally:
        print("🏁 ASR测试脚本结束")


if __name__ == "__main__":
    # 运行主程序
    asyncio.run(main())