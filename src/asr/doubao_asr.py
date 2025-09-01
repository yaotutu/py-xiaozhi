#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
DoubaoASR客户端
基于服务端实现的非流式语音识别
使用火山引擎ASR v2 API
"""

import json
import gzip
import uuid
import asyncio
import websockets
import opuslib
import logging
from typing import Optional, List, Tuple, Callable
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# 协议常量（与服务端保持一致）
CLIENT_FULL_REQUEST = 0b0001
CLIENT_AUDIO_ONLY_REQUEST = 0b0010

NO_SEQUENCE = 0b0000
NEG_SEQUENCE = 0b0010

SERVER_FULL_RESPONSE = 0b1001
SERVER_ACK = 0b1011
SERVER_ERROR_RESPONSE = 0b1111

NO_SERIALIZATION = 0b0000
JSON = 0b0001
GZIP = 0b0001


@dataclass
class DoubaoASRConfig:
    """DoubaoASR配置参数"""
    appid: str
    cluster: str
    access_token: str
    uid: str = "py_xiaozhi_client"
    language: str = "zh-CN"
    sample_rate: int = 16000
    channels: int = 1
    bits: int = 16
    boosting_table_name: str = ""
    correct_table_name: str = ""
    seg_duration: int = 15000  # 分段时长（毫秒）


class DoubaoASRClient:
    """DoubaoASR非流式语音识别客户端"""
    
    def __init__(self, config: DoubaoASRConfig, on_result_callback: Optional[Callable[[str], None]] = None):
        self.config = config
        self.on_result_callback = on_result_callback
        
        # API配置
        self.host = "openspeech.bytedance.com"
        self.ws_url = f"wss://{self.host}/api/v2/asr"
        self.success_code = 1000
        
        # Opus解码器
        self.opus_decoder = opuslib.Decoder(config.sample_rate, config.channels)
        
        # 状态管理
        self.is_processing = False
        
    @staticmethod
    def _generate_header(message_type=CLIENT_FULL_REQUEST, message_type_specific_flags=NO_SEQUENCE) -> bytearray:
        """生成协议头（与服务端完全一致）"""
        header = bytearray()
        header_size = 1
        header.append((0b0001 << 4) | header_size)  # Protocol version
        header.append((message_type << 4) | message_type_specific_flags)
        header.append((0b0001 << 4) | 0b0001)  # JSON序列化 & GZIP压缩
        header.append(0x00)  # reserved
        return header
    
    def _construct_request(self, reqid: str) -> dict:
        """构造请求参数（与服务端完全一致）"""
        return {
            "app": {
                "appid": f"{self.config.appid}",
                "cluster": self.config.cluster,
                "token": self.config.access_token,
            },
            "user": {
                "uid": self.config.uid,
            },
            "request": {
                "reqid": reqid,
                "show_utterances": False,
                "sequence": 1,
                "boosting_table_name": self.config.boosting_table_name,
                "correct_table_name": self.config.correct_table_name,
            },
            "audio": {
                "format": "raw",
                "rate": self.config.sample_rate,
                "language": self.config.language,
                "bits": self.config.bits,
                "channel": self.config.channels,
                "codec": "raw",
            },
        }
    
    def _parse_response(self, response: bytes) -> dict:
        """解析服务器响应（与服务端完全一致）"""
        try:
            protocol_version = response[0] >> 4
            header_size = response[0] & 0x0F
            message_type = response[1] >> 4
            message_type_specific_flags = response[1] & 0x0F
            serialization_method = response[2] >> 4
            message_compression = response[2] & 0x0F
            reserved = response[3]
            header_extensions = response[4 : header_size * 4]
            payload = response[header_size * 4 :]
            
            result = {}
            payload_msg = None
            payload_size = 0
            
            if message_type == SERVER_FULL_RESPONSE:
                payload_size = int.from_bytes(payload[:4], "big", signed=True)
                payload_msg = payload[4:]
            elif message_type == SERVER_ACK:
                seq = int.from_bytes(payload[:4], "big", signed=True)
                result["seq"] = seq
                if len(payload) >= 8:
                    payload_size = int.from_bytes(payload[4:8], "big", signed=False)
                    payload_msg = payload[8:]
            elif message_type == SERVER_ERROR_RESPONSE:
                code = int.from_bytes(payload[:4], "big", signed=False)
                result["code"] = code
                payload_size = int.from_bytes(payload[4:8], "big", signed=False)
                payload_msg = payload[8:]
            
            if payload_msg is None:
                return result
            
            if message_compression == GZIP:
                payload_msg = gzip.decompress(payload_msg)
            if serialization_method == JSON:
                payload_msg = json.loads(str(payload_msg, "utf-8"))
            elif serialization_method != NO_SERIALIZATION:
                payload_msg = str(payload_msg, "utf-8")
            
            result["payload_msg"] = payload_msg
            result["payload_size"] = payload_size
            return result
            
        except Exception as e:
            logger.error(f"解析响应失败: {str(e)}")
            raise
    
    @staticmethod
    def _slice_data(data: bytes, chunk_size: int):
        """分片数据（与服务端完全一致）"""
        data_len = len(data)
        offset = 0
        while offset + chunk_size < data_len:
            yield data[offset : offset + chunk_size], False
            offset += chunk_size
        else:
            yield data[offset:data_len], True
    
    def _decode_opus_data(self, opus_data: List[bytes]) -> bytes:
        """解码Opus音频数据为PCM"""
        try:
            pcm_data = []
            buffer_size = 960  # 每次处理960个采样点 (60ms at 16kHz)
            
            for i, opus_packet in enumerate(opus_data):
                try:
                    if not opus_packet or len(opus_packet) == 0:
                        continue
                    
                    pcm_frame = self.opus_decoder.decode(opus_packet, buffer_size)
                    if pcm_frame and len(pcm_frame) > 0:
                        pcm_data.append(pcm_frame)
                        
                except Exception as e:
                    logger.warning(f"Opus解码错误，跳过数据包 {i}: {e}")
            
            return b"".join(pcm_data)
            
        except Exception as e:
            logger.error(f"音频解码过程发生错误: {e}")
            return b""
    
    async def _send_request(self, audio_data: bytes, segment_size: int) -> Optional[str]:
        """发送请求到DoubaoASR服务（与服务端完全一致）"""
        try:
            # 准备认证头
            auth_header = {"Authorization": f"Bearer; {self.config.access_token}"}
            
            # 建立WebSocket连接
            async with websockets.connect(
                self.ws_url, 
                extra_headers=auth_header,
                max_size=1000000000,
                ping_interval=None,
                ping_timeout=None,
                close_timeout=10,
            ) as websocket:
                
                # 准备请求数据
                request_params = self._construct_request(str(uuid.uuid4()))
                payload_bytes = json.dumps(request_params).encode()
                payload_bytes = gzip.compress(payload_bytes)
                full_client_request = self._generate_header()
                full_client_request.extend(len(payload_bytes).to_bytes(4, "big"))
                full_client_request.extend(payload_bytes)
                
                # 发送头部和元数据
                await websocket.send(full_client_request)
                response = await websocket.recv()
                result = self._parse_response(response)
                
                # 检查初始化响应
                if (
                    "payload_msg" in result
                    and result["payload_msg"]["code"] != self.success_code
                    and result["payload_msg"]["code"] != 1013  # 忽略无有效语音的错误
                ):
                    logger.error(f"ASR初始化错误: {result}")
                    return None
                
                # 发送音频数据
                for seq, (chunk, last) in enumerate(
                    self._slice_data(audio_data, segment_size), 1
                ):
                    if last:
                        audio_only_request = self._generate_header(
                            message_type=CLIENT_AUDIO_ONLY_REQUEST,
                            message_type_specific_flags=NEG_SEQUENCE,
                        )
                    else:
                        audio_only_request = self._generate_header(
                            message_type=CLIENT_AUDIO_ONLY_REQUEST
                        )
                    
                    payload_bytes = gzip.compress(chunk)
                    audio_only_request.extend(len(payload_bytes).to_bytes(4, "big"))
                    audio_only_request.extend(payload_bytes)
                    
                    # 发送音频数据
                    await websocket.send(audio_only_request)
                
                # 接收最终响应
                final_response = await websocket.recv()
                result = self._parse_response(final_response)
                
                # 处理识别结果
                if (
                    "payload_msg" in result
                    and result["payload_msg"]["code"] == self.success_code
                ):
                    if len(result["payload_msg"]["result"]) > 0:
                        text = result["payload_msg"]["result"][0]["text"]
                        logger.info(f"识别成功: {text}")
                        return text
                    return None
                elif "payload_msg" in result and result["payload_msg"]["code"] == 1013:
                    # 无有效语音，返回空字符串
                    logger.debug("无有效语音信号")
                    return ""
                else:
                    logger.error(f"ASR识别错误: {result}")
                    return None
                    
        except Exception as e:
            logger.error(f"ASR请求失败: {e}")
            return None
    
    async def recognize_speech(self, opus_data: List[bytes], audio_format: str = "opus") -> Optional[str]:
        """
        语音识别主函数
        
        Args:
            opus_data: Opus音频数据列表或PCM数据列表
            audio_format: 音频格式，"opus" 或 "pcm"
            
        Returns:
            识别结果文本，失败返回None
        """
        if self.is_processing:
            logger.warning("正在处理其他识别任务，请稍后再试")
            return None
        
        try:
            self.is_processing = True
            
            # 根据格式处理音频数据
            if audio_format == "pcm":
                combined_pcm_data = b"".join(opus_data)
            else:
                combined_pcm_data = self._decode_opus_data(opus_data)
            
            if not combined_pcm_data:
                logger.warning("音频数据为空")
                return ""
            
            # 计算分段大小 (单声道, 16bit, 16kHz采样率)
            size_per_sec = self.config.channels * 2 * self.config.sample_rate
            segment_size = int(size_per_sec * self.config.seg_duration / 1000)
            
            logger.debug(f"开始语音识别，音频长度: {len(combined_pcm_data)} 字节，分段大小: {segment_size}")
            
            # 执行语音识别
            result = await self._send_request(combined_pcm_data, segment_size)
            
            # 执行回调
            if result and self.on_result_callback:
                try:
                    self.on_result_callback(result)
                except Exception as e:
                    logger.error(f"回调函数执行失败: {str(e)}")
            
            return result
            
        except Exception as e:
            logger.error(f"语音识别失败: {e}")
            return None
        finally:
            self.is_processing = False
    
    def is_ready(self) -> bool:
        """检查是否准备就绪"""
        return not self.is_processing
    
    async def test_connection(self) -> bool:
        """测试连接是否正常"""
        try:
            # 创建测试音频数据（1秒静音）
            import struct
            sample_count = self.config.sample_rate * 1  # 1秒
            test_pcm = struct.pack('<' + 'h' * sample_count, *([0] * sample_count))
            
            # 尝试识别
            result = await self.recognize_speech([test_pcm], "pcm")
            
            # 如果返回空字符串（无有效语音）或识别结果，说明连接正常
            return result is not None
            
        except Exception as e:
            logger.error(f"连接测试失败: {e}")
            return False