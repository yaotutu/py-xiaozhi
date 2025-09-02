#!/bin/bash

# ASR测试脚本启动器
# 自动激活虚拟环境并运行ASR测试

set -e

# 获取脚本目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo "🎙️ ASR测试脚本启动器"
echo "项目根目录: $PROJECT_ROOT"

# 检查虚拟环境
if [ -f "$PROJECT_ROOT/.venv/bin/activate" ]; then
    echo "✅ 找到虚拟环境，正在激活..."
    source "$PROJECT_ROOT/.venv/bin/activate"
else
    echo "❌ 未找到虚拟环境 (.venv)，请先创建虚拟环境"
    exit 1
fi

# 切换到项目根目录
cd "$PROJECT_ROOT"

# 检查配置文件
if [ ! -f "config/config.json" ]; then
    echo "❌ 配置文件不存在: config/config.json"
    exit 1
fi

echo "✅ 配置文件检查通过"

# 运行Python测试脚本
echo "🚀 启动ASR测试脚本..."
echo ""

python scripts/test_asr.py

echo ""
echo "🏁 ASR测试完成"