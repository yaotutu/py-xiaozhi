# gRPC 功能使用说明

本文档介绍如何使用 py-xiaozhi 的 gRPC 服务功能，通过 gRPC 接口可以远程控制录制和获取语音转文字结果。

## 功能概述

gRPC 服务提供以下核心功能：
- **录制控制**: 远程开始/停止录制（对应 b/e 键功能）
- **ASR结果推送**: 实时获取语音转文字结果（支持本地和服务端ASR）

## 配置启用

### 1. 启用 gRPC 服务器

编辑 `config/config.json`，设置：

```json
{
  "GRPC_SERVER": {
    "ENABLED": true,
    "HOST": "0.0.0.0",
    "PORT": 50051
  }
}
```

### 2. 安装依赖

```bash
pip install grpcio grpcio-tools
```

## 使用方法

### 启动应用

```bash
# 启动主应用程序（gRPC服务器会自动启动）
python main.py

# 应该看到以下日志：
# [INFO] src.application: gRPC服务器初始化完成，将在 0.0.0.0:50051 启动
# [INFO] src.grpc.server: ✅ gRPC服务器已启动，监听地址: 0.0.0.0:50051
```

### 测试客户端

在另一个终端窗口运行测试客户端：

```bash
# 方法1: 使用测试脚本
python test_grpc.py client

# 方法2: 直接运行客户端
python src/grpc/test_client.py

# 方法3: 连接到远程服务器
python src/grpc/test_client.py 192.168.1.100:50051
```

## gRPC 服务接口

### 1. 开始录制

```protobuf
rpc StartRecording(StartRecordingRequest) returns (StartRecordingResponse);
```

**功能**: 开始录制音频（等同于按 b 键）

**示例响应**:
```json
{
  "success": true,
  "message": "录制已开始"
}
```

### 2. 停止录制

```protobuf
rpc StopRecording(StopRecordingRequest) returns (StopRecordingResponse);
```

**功能**: 停止录制音频（等同于按 e 键）

**示例响应**:
```json
{
  "success": true,
  "message": "录制已停止",
  "recognized_text": "你好世界"  // 可选，如果有ASR结果
}
```

### 3. 订阅 ASR 结果

```protobuf
rpc SubscribeASRResults(SubscribeASRRequest) returns (stream ASRResult);
```

**功能**: 实时接收语音转文字结果

**流式响应示例**:
```json
{
  "text": "你好，今天天气怎么样？",
  "timestamp": 1693564800000,
  "is_local": true  // true=本地ASR, false=服务端ASR
}
```

## 客户端开发示例

### Python 客户端示例

```python
import asyncio
import grpc
from src.grpc import voice_assistant_pb2
from src.grpc import voice_assistant_pb2_grpc

async def example_client():
    # 连接到 gRPC 服务器
    async with grpc.aio.insecure_channel('localhost:50051') as channel:
        stub = voice_assistant_pb2_grpc.VoiceAssistantServiceStub(channel)
        
        # 开始录制
        request = voice_assistant_pb2.StartRecordingRequest()
        response = await stub.StartRecording(request)
        print(f"开始录制: {response.message}")
        
        # 等待 5 秒
        await asyncio.sleep(5)
        
        # 停止录制
        request = voice_assistant_pb2.StopRecordingRequest()
        response = await stub.StopRecording(request)
        print(f"停止录制: {response.message}")
        if response.recognized_text:
            print(f"识别结果: {response.recognized_text}")

# 订阅 ASR 结果示例
async def subscribe_asr_results():
    async with grpc.aio.insecure_channel('localhost:50051') as channel:
        stub = voice_assistant_pb2_grpc.VoiceAssistantServiceStub(channel)
        
        request = voice_assistant_pb2.SubscribeASRRequest()
        async for result in stub.SubscribeASRResults(request):
            if result.text:
                source = "本地ASR" if result.is_local else "服务端ASR"
                print(f"[{source}] {result.text}")

if __name__ == "__main__":
    # asyncio.run(example_client())
    asyncio.run(subscribe_asr_results())
```

### 其他语言客户端

使用 `voice_assistant.proto` 文件可以为其他编程语言生成客户端代码：

```bash
# 生成 Go 客户端
protoc --go_out=. --go-grpc_out=. voice_assistant.proto

# 生成 Java 客户端
protoc --java_out=. --grpc-java_out=. voice_assistant.proto

# 生成 C# 客户端
protoc --csharp_out=. --grpc_out=. --plugin=protoc-gen-grpc=grpc_csharp_plugin voice_assistant.proto
```

## 实际应用场景

### 1. 智能家居控制
```python
# 订阅语音命令，控制智能设备
async for result in stub.SubscribeASRResults(request):
    if "打开灯光" in result.text:
        control_smart_light(True)
    elif "关闭灯光" in result.text:
        control_smart_light(False)
```

### 2. 会议记录系统
```python
# 实时转录会议内容
meeting_transcript = []
async for result in stub.SubscribeASRResults(request):
    if result.text:
        timestamp = datetime.fromtimestamp(result.timestamp / 1000)
        meeting_transcript.append(f"[{timestamp}] {result.text}")
```

### 3. 语音助手集成
```python
# 远程语音输入系统
await stub.StartRecording(voice_assistant_pb2.StartRecordingRequest())
print("请说话...")
await asyncio.sleep(5)
response = await stub.StopRecording(voice_assistant_pb2.StopRecordingRequest())
user_input = response.recognized_text
```

## 注意事项

1. **网络安全**: 当前使用不安全连接，生产环境建议使用 TLS
2. **并发限制**: 默认支持多个客户端同时连接
3. **资源管理**: 长时间连接请注意内存使用
4. **错误处理**: 客户端需要处理网络中断和服务重启

## 故障排除

### 常见问题

**Q: gRPC 服务器启动失败**
A: 检查端口是否被占用，确认配置正确

**Q: 客户端连接超时**
A: 确认服务器地址和端口，检查防火墙设置

**Q: ASR 结果推送异常**
A: 检查本地ASR配置是否正确，查看服务端日志

### 调试方法

```bash
# 检查 gRPC 服务是否正常
grpcurl -plaintext localhost:50051 list

# 查看服务方法
grpcurl -plaintext localhost:50051 list voice_assistant.VoiceAssistantService
```

## 扩展开发

当前实现是基础版本，后续可以扩展：
- 添加身份验证
- 支持更多控制功能（如模式切换）
- 添加状态查询接口
- 实现 WebSocket 到 gRPC 的桥接
- 支持批量操作和复杂查询

---

*更多技术细节请参考源代码：`src/grpc/`*