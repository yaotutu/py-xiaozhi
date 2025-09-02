# 阿里云ASR配置说明

## 概述

已成功集成阿里云智能语音交互ASR服务到本地ASR系统中。现在支持两种ASR提供商：
- DoubaoASR（豆包）
- AliyunASR（阿里云）

## 配置方法

### 1. 编辑配置文件

编辑 `config/config.json` 文件中的 `LOCAL_ASR` 部分：

```json
{
  "LOCAL_ASR": {
    "ENABLED": true,
    "PROVIDER": "aliyun",  // 设置为 "aliyun" 使用阿里云ASR，"doubao" 使用豆包ASR
    "ALIYUN_ASR": {
      "access_key_id": "您的阿里云Access Key ID",
      "access_key_secret": "您的阿里云Access Key Secret",  
      "token": "",  // 可选：直接使用长期token，与密钥对二选一
      "app_key": "您的阿里云语音服务App Key",
      "sample_rate": 16000,
      "channels": 1,
      "bits": 16,
      "format": "wav"
    }
  }
}
```

### 2. 认证方式选择

阿里云ASR支持两种认证方式：

#### 方式1：Access Key认证（推荐）
```json
"access_key_id": "LTAI5txxxxxxxxxxxx",
"access_key_secret": "xxxxxxxxxxxxxxxxxxxxxx",
"token": "",
"app_key": "your_app_key"
```

#### 方式2：直接Token认证
```json
"access_key_id": "",
"access_key_secret": "", 
"token": "长期有效的token字符串",
"app_key": "your_app_key"
```

### 3. 获取配置信息

需要在阿里云控制台获取以下信息：

1. **Access Key ID & Secret**：阿里云账号的访问密钥
   - 登录阿里云控制台
   - 访问"访问控制(RAM)"
   - 创建或查看AccessKey

2. **App Key**：智能语音交互服务的应用密钥
   - 登录阿里云控制台
   - 访问"智能语音交互"服务
   - 创建或查看应用获取App Key

## 使用方法

### 切换ASR提供商

1. 使用阿里云ASR：
   ```json
   "PROVIDER": "aliyun"
   ```

2. 使用豆包ASR：
   ```json
   "PROVIDER": "doubao"
   ```

### 验证配置

启动应用后，查看日志输出：
- 如果配置正确，会显示"阿里云ASR初始化成功"
- 如果配置有问题，会显示相应的错误信息

## 特点说明

### 阿里云ASR特点
- 支持多种音频格式
- 自动Token管理（使用Access Key时）
- 支持标点符号和数字规范化
- 非流式识别，适合按键录音场景

### 豆包ASR特点  
- 火山引擎语音识别
- WebSocket协议
- 支持自定义语言模型

## 故障排除

### 常见错误

1. **"阿里云ASR配置不完整"**
   - 检查app_key是否填写
   - 确认access_key_id和access_key_secret或token至少填写一组

2. **"无法获取有效的访问Token"**
   - 检查Access Key ID和Secret是否正确
   - 确认账号权限是否足够

3. **"ASR请求失败"**
   - 检查网络连接
   - 确认服务配额是否充足
   - 查看详细错误日志

## 测试方法

可以通过以下方式测试ASR功能：

1. 启动应用
2. 查看日志确认ASR初始化成功
3. 使用按键录音功能进行测试
4. 检查识别结果输出

## 技术实现

- **文件位置**：`src/asr/aliyun_asr.py`
- **集成位置**：`src/asr/local_handler.py`
- **配置管理**：通过ConfigManager统一管理
- **协议支持**：HTTP/HTTPS + 阿里云NLS Gateway API