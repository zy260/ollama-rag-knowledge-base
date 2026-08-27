#!/bin/bash
# ============================================
#  Ollama 本地知识库 - Linux/Mac 启动脚本
# ============================================

set -e

echo ""
echo "╔═══════════════════════════════════════════════════════╗"
echo "║     🦙 Ollama 私人本地知识库 v2.0                     ║"
echo "║     ✅ 完全离线运行 | ✅ 无需 API Key                 ║"
echo "╚═══════════════════════════════════════════════════════╝"
echo ""

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "❌ 错误: 未找到 Python3，请先安装 Python 3.9+"
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo "📌 Python 版本: $PYTHON_VERSION"

# 检查 Ollama 是否安装
if ! command -v ollama &> /dev/null; then
    echo "⚠️  警告: 未找到 ollama 命令"
    echo "   请先安装 Ollama: https://ollama.ai"
    echo ""
    read -p "是否继续启动？（可能需要手动启动 Ollama）(y/n): " continue_anyway
    if [ "$continue_anyway" != "y" ] && [ "$continue_anyway" != "Y" ]; then
        exit 1
    fi
fi

# 检查 Ollama 服务是否运行
echo ""
echo "🔍 检查 Ollama 服务..."
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo "✅ Ollama 服务已运行"
else
    echo "⚠️  Ollama 服务未运行"
    echo "   正在尝试启动..."

    # 尝试启动 Ollama
    if command -v ollama &> /dev/null; then
        ollama serve &
        OLLAMA_PID=$!
        sleep 3

        if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
            echo "✅ Ollama 服务已启动 (PID: $OLLAMA_PID)"
        else
            echo "❌ Ollama 启动失败"
            echo "   请手动运行: ollama serve"
            exit 1
        fi
    else
        echo "❌ 无法自动启动 Ollama"
        exit 1
    fi
fi

# 创建虚拟环境（如果不存在）
if [ ! -d "venv" ]; then
    echo ""
    echo "🔧 首次运行，正在创建虚拟环境..."
    python3 -m venv venv
    echo "✅ 虚拟环境已创建"
fi

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
echo ""
echo "📦 正在检查/安装依赖包..."
pip install -q --upgrade pip
pip install -q -r requirements.txt
echo "✅ 依赖包已就绪"

# 配置文件处理
if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        cp .env.example .env
        echo ""
        echo "ℹ️  已创建默认配置文件 .env"
        echo "   你可以根据需要修改配置（如更换模型）"
    fi
fi

# 创建必要目录
mkdir -p data/uploads data/chroma_db

# 检查并提示安装推荐模型
echo ""
echo "🤖 检查推荐模型..."
MODELS_NEEDED=()

# 检查对话模型
CHAT_MODEL=$(grep "^OLLAMA_MODEL=" .env 2>/dev/null | cut -d'=' -f2 || echo "qwen2.5:7b")
if ! ollama list | grep -q "$CHAT_MODEL"; then
    MODELS_NEEDED+=("$CHAT_MODEL")
fi

# 检查嵌入模型
EMBED_MODEL=$(grep "^OLLAMA_EMBEDDING_MODEL=" .env 2>/dev/null | cut -d'=' -f2 || echo "nomic-embed-text")
if ! ollama list | grep -q "$EMBED_MODEL"; then
    MODELS_NEEDED+=("$EMBED_MODEL")
fi

if [ ${#MODELS_NEEDED[@]} -gt 0 ]; then
    echo ""
    echo "⚠️  以下模型尚未安装："
    for model in "${MODELS_NEEDED[@]}"; do
        echo "   • $model"
    done
    echo ""
    read -p "是否现在下载这些模型？(可能需要几分钟) (y/n): " download_models
    if [ "$download_models" = "y" ] || [ "$download_models" = "Y" ]; then
        for model in "${MODELS_NEEDED[@]}"; do
            echo ""
            echo "📥 正在下载 $model ..."
            ollama pull "$model"
        done
        echo "✅ 所有必要模型已安装完成！"
    else
        echo ""
        echo "ℹ️  稍后可手动安装: ollama pull $CHAT_MODEL && ollama pull $EMBED_MODEL"
    fi
fi

# 启动服务
echo ""
echo "╭─────────────────────────────────────────────────╮"
echo "│  🚀 启动 Ollama 本地知识库...                   │"
echo "╰─────────────────────────────────────────────────╯"
echo ""

cd backend
python main.py
