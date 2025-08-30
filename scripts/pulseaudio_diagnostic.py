#!/usr/bin/env python3
"""
PulseAudio 音频设备诊断工具
目标：诊断和解决 PulseAudio 音频输入/输出问题

功能：
1. 检查 PulseAudio 服务状态
2. 列出所有可用的音频源(输入)和接收器(输出)
3. 测试音频输入和输出功能
4. 检查音量和静音状态
5. 提供切换设备的具体命令
6. 解决常见的 PulseAudio 问题
"""

import subprocess
import time
import sys
import os
import signal

def run_command(cmd, timeout=5):
    """安全执行命令并返回结果"""
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, 
                              text=True, timeout=timeout)
        return result.returncode == 0, result.stdout.strip(), result.stderr.strip()
    except subprocess.TimeoutExpired:
        return False, "", "命令超时"
    except Exception as e:
        return False, "", str(e)

def print_header(title):
    """打印格式化标题"""
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)

def check_pulseaudio_service():
    """检查 PulseAudio 服务状态"""
    print("🔍 检查 PulseAudio 服务...")
    
    # 检查用户级 PulseAudio 服务
    success, output, error = run_command("systemctl --user status pulseaudio")
    
    if success and "active (running)" in output:
        print("✅ PulseAudio 用户服务正在运行")
        return True
    else:
        print("⚠️  PulseAudio 用户服务状态异常")
        
        # 尝试启动服务
        print("🔧 尝试启动 PulseAudio 服务...")
        success, _, _ = run_command("systemctl --user start pulseaudio")
        if success:
            print("✅ PulseAudio 服务启动成功")
            return True
        else:
            print("❌ 无法启动 PulseAudio 服务")
            return False

def get_audio_sources():
    """获取音频输入源"""
    success, output, _ = run_command("pactl list short sources")
    
    if not success:
        return []
    
    sources = []
    for line in output.split('\n'):
        if line.strip() and 'monitor' not in line:  # 排除监控设备
            parts = line.split('\t')
            if len(parts) >= 4:
                source = {
                    'id': parts[0],
                    'name': parts[1], 
                    'format': parts[3],
                    'status': parts[4] if len(parts) > 4 else 'UNKNOWN'
                }
                
                # 解析设备类型
                if 'usb-' in source['name']:
                    source['type'] = 'USB音频设备'
                    # 提取USB设备名称
                    if 'USB_PnP_Sound_Device' in source['name']:
                        source['display_name'] = 'USB PnP Sound Device'
                    elif 'AB13X_USB_Audio' in source['name']:
                        source['display_name'] = 'AB13X USB Audio'
                    else:
                        source['display_name'] = 'USB音频设备'
                elif 'platform-' in source['name']:
                    source['type'] = '板载音频芯片'
                    if 'hdmi' in source['name'].lower():
                        source['display_name'] = 'HDMI音频输入'
                    elif 'rk809' in source['name']:
                        source['display_name'] = 'RK809内置声卡'
                    else:
                        source['display_name'] = '板载声卡'
                else:
                    source['type'] = '其他设备'
                    source['display_name'] = source['name'].split('.')[-1]
                
                sources.append(source)
    
    return sources

def get_audio_sinks():
    """获取音频输出设备"""
    success, output, _ = run_command("pactl list short sinks")
    
    if not success:
        return []
    
    sinks = []
    for line in output.split('\n'):
        if line.strip():
            parts = line.split('\t')
            if len(parts) >= 4:
                sink = {
                    'id': parts[0],
                    'name': parts[1],
                    'format': parts[3], 
                    'status': parts[4] if len(parts) > 4 else 'UNKNOWN'
                }
                
                # 解析设备类型  
                if 'hdmi' in sink['name'].lower():
                    sink['type'] = 'HDMI音频输出'
                    sink['display_name'] = 'HDMI输出'
                elif 'usb-' in sink['name']:
                    sink['type'] = 'USB音频设备'
                    if 'USB_PnP_Sound_Device' in sink['name']:
                        sink['display_name'] = 'USB PnP Sound Device'
                    elif 'AB13X_USB_Audio' in sink['name']:
                        sink['display_name'] = 'AB13X USB Audio'
                    else:
                        sink['display_name'] = 'USB音频设备'
                elif 'platform-' in sink['name']:
                    sink['type'] = '板载音频芯片'
                    if 'rk809' in sink['name']:
                        sink['display_name'] = 'RK809内置声卡'
                    elif 'spdif' in sink['name']:
                        sink['display_name'] = 'SPDIF数字输出'
                    else:
                        sink['display_name'] = '板载声卡'
                else:
                    sink['type'] = '其他设备'
                    sink['display_name'] = sink['name'].split('.')[-1]
                
                sinks.append(sink)
    
    return sinks

def get_default_devices():
    """获取当前默认设备"""
    # 默认输入源
    success, default_source, _ = run_command("pactl get-default-source")
    default_source = default_source if success else None
    
    # 默认输出设备
    success, default_sink, _ = run_command("pactl get-default-sink") 
    default_sink = default_sink if success else None
    
    return default_source, default_sink

def test_audio_output(sink_name, duration=2):
    """测试音频输出"""
    print(f"    测试输出: ", end="", flush=True)
    
    # 尝试播放测试音频
    test_commands = [
        f"paplay --device={sink_name} /usr/share/sounds/alsa/Front_Center.wav",
        f"paplay --device={sink_name} /usr/share/sounds/alsa/Front_Left.wav", 
        f"speaker-test -t wav -c 2 -D pulse:{sink_name} -l 1"
    ]
    
    for cmd in test_commands:
        success, _, error = run_command(f"timeout {duration} {cmd}")
        if success:
            print("✅ 输出正常")
            return True
        
    print("❌ 无法播放测试音频")
    return False

def test_audio_input(source_name, duration=2):
    """测试音频输入"""
    print(f"    测试输入: ", end="", flush=True)
    
    # 录音测试
    cmd = f"timeout {duration} parecord --device={source_name} --channels=1 --rate=16000 --format=s16le /tmp/pulse_test_{int(time.time())}.raw"
    success, _, error = run_command(cmd)
    
    if success:
        # 检查录音文件大小
        success, output, _ = run_command("ls -la /tmp/pulse_test_*.raw | tail -1")
        if success and output:
            size = output.split()[4] if len(output.split()) > 4 else "0"
            if int(size) > 1000:  # 文件大小 > 1KB 说明有音频数据
                print(f"✅ 录音正常 ({size} bytes)")
                # 清理测试文件
                run_command("rm -f /tmp/pulse_test_*.raw")
                return True
    
    print("❌ 录音失败或无音频数据")
    # 清理测试文件
    run_command("rm -f /tmp/pulse_test_*.raw")
    return False

def get_volume_info(device_name, is_source=True):
    """获取设备音量信息"""
    device_type = "source" if is_source else "sink"
    cmd = f"pactl list {device_type}s | grep -A 20 'Name: {device_name}'"
    
    success, output, _ = run_command(cmd)
    if not success:
        return None
    
    volume_info = {}
    for line in output.split('\n'):
        line = line.strip()
        if line.startswith('Mute:'):
            volume_info['muted'] = 'yes' in line.lower()
        elif line.startswith('Volume:') and 'base volume' not in line.lower():
            # 解析音量 格式如: Volume: front-left: 65536 / 100% / 0.00 dB
            if '/' in line and '%' in line:
                parts = line.split('/')
                for part in parts:
                    if '%' in part:
                        try:
                            volume_info['volume'] = int(part.strip().replace('%', ''))
                            break
                        except:
                            pass
    
    return volume_info

def main():
    """主诊断流程"""
    
    print_header("PulseAudio 音频系统诊断工具")
    
    # 步骤1: 检查服务状态
    if not check_pulseaudio_service():
        print("\n❌ PulseAudio 服务无法启动，请检查系统配置")
        return 1
    
    # 步骤2: 获取设备信息
    print("\n🔍 扫描音频设备...")
    sources = get_audio_sources()
    sinks = get_audio_sinks()
    default_source, default_sink = get_default_devices()
    
    print(f"找到 {len(sources)} 个音频输入设备，{len(sinks)} 个音频输出设备")
    
    # 步骤3: 显示音频输入设备
    print_header("音频输入设备（麦克风）")
    
    working_sources = []
    
    if not sources:
        print("❌ 未找到音频输入设备")
    else:
        for source in sources:
            is_default = source['name'] == default_source
            marker = "👍 当前默认" if is_default else "   "
            
            print(f"\n{marker} [{source['id']}] {source['display_name']}")
            print(f"    类型: {source['type']}")
            print(f"    格式: {source['format']}")
            print(f"    状态: {source['status']}")
            print(f"    设备名: {source['name']}")
            
            # 获取音量信息
            volume_info = get_volume_info(source['name'], True)
            if volume_info:
                muted = "🔇 静音" if volume_info.get('muted', False) else "🔊 正常"
                volume = volume_info.get('volume', 'N/A')
                print(f"    音量: {volume}% {muted}")
            
            # 测试录音功能
            if test_audio_input(source['name']):
                working_sources.append(source)
    
    # 步骤4: 显示音频输出设备
    print_header("音频输出设备（扬声器/耳机）")
    
    working_sinks = []
    
    if not sinks:
        print("❌ 未找到音频输出设备") 
    else:
        for sink in sinks:
            is_default = sink['name'] == default_sink
            marker = "👍 当前默认" if is_default else "   "
            
            print(f"\n{marker} [{sink['id']}] {sink['display_name']}")
            print(f"    类型: {sink['type']}")
            print(f"    格式: {sink['format']}")
            print(f"    状态: {sink['status']}")
            print(f"    设备名: {sink['name']}")
            
            # 获取音量信息
            volume_info = get_volume_info(sink['name'], False)
            if volume_info:
                muted = "🔇 静音" if volume_info.get('muted', False) else "🔊 正常"
                volume = volume_info.get('volume', 'N/A')
                print(f"    音量: {volume}% {muted}")
            
            # 测试播放功能
            if test_audio_output(sink['name']):
                working_sinks.append(sink)
    
    # 步骤5: 诊断结果和建议
    print_header("诊断结果与建议")
    
    # 检查输入设备
    if not working_sources:
        print("\n❌ 没有可用的音频输入设备\n")
        print("可能的原因：")
        print("1. 麦克风未正确连接")
        print("2. 麦克风被静音或音量过低")
        print("3. 设备权限问题")
        print("\n建议操作：")
        print("• 检查麦克风物理连接")
        print("• 运行: pavucontrol 调整音量")
        print("• 重新插拔USB麦克风")
    else:
        print(f"\n✅ 找到 {len(working_sources)} 个可用的音频输入设备")
        
        # 检查默认输入设备是否工作
        default_working = any(s['name'] == default_source for s in working_sources)
        
        if not default_working and working_sources:
            best_source = working_sources[0]  # 选择第一个可用的
            print(f"\n⚠️  当前默认输入设备不可用")
            print(f"🎯 建议切换到: {best_source['display_name']}")
            print(f"   切换命令: pactl set-default-source {best_source['name']}")
        else:
            print(f"✅ 默认输入设备工作正常")
    
    # 检查输出设备
    if not working_sinks:
        print("\n❌ 没有可用的音频输出设备\n")
        print("可能的原因：")
        print("1. 扬声器/耳机未正确连接")
        print("2. 音量被静音或设置为0")
        print("3. 选择了错误的输出设备")
        print("\n建议操作：")
        print("• 检查扬声器/耳机连接")
        print("• 运行: pavucontrol 调整音量")
        print("• 取消静音: pactl set-sink-mute @DEFAULT_SINK@ 0")
    else:
        print(f"\n✅ 找到 {len(working_sinks)} 个可用的音频输出设备")
        
        # 检查默认输出设备是否工作
        default_working = any(s['name'] == default_sink for s in working_sinks)
        
        if not default_working and working_sinks:
            best_sink = working_sinks[0]  # 选择第一个可用的
            print(f"\n⚠️  当前默认输出设备不可用")  
            print(f"🎯 建议切换到: {best_sink['display_name']}")
            print(f"   切换命令: pactl set-default-sink {best_sink['name']}")
        else:
            print(f"✅ 默认输出设备工作正常")
    
    # 步骤6: 常用命令
    print_header("常用 PulseAudio 命令")
    print("🎛️  设备管理：")
    print("• 列出输入设备: pactl list short sources")
    print("• 列出输出设备: pactl list short sinks") 
    print("• 查看默认输入: pactl get-default-source")
    print("• 查看默认输出: pactl get-default-sink")
    print("• 切换默认输入: pactl set-default-source <设备名>")
    print("• 切换默认输出: pactl set-default-sink <设备名>")
    print()
    print("🔊 音量控制：")
    print("• 查看音量: pactl list sinks | grep -A 15 'Name: <设备名>'")
    print("• 设置音量: pactl set-sink-volume <设备名> 50%") 
    print("• 取消静音: pactl set-sink-mute <设备名> 0")
    print("• 设置静音: pactl set-sink-mute <设备名> 1")
    print()
    print("🔧 服务管理：")
    print("• 重启服务: systemctl --user restart pulseaudio")
    print("• 图形控制: pavucontrol")
    print("• 实时监控: pactl subscribe")
    
    # 返回状态
    has_working_audio = bool(working_sources and working_sinks)
    return 0 if has_working_audio else 1

if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n⏹️  已取消")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 未预期的错误: {e}")
        sys.exit(1)