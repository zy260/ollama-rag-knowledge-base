@echo off
chcp 65001 >nul
REM ============================================
REM  Ollama 本地知识库 - Windows 启动脚本
REM ============================================

title 🦙 Ollama 私人本地知识库 - 完全离线版

echo.
echo ╔═══════════════════════════════════════════════════════╗
echo ║     🦙 Ollama 私人本地知识库 v2.0                     ║
echo ║     ✅ 完全离线运行 ^| ✅ 无需 API Key                 ║
echo ╚═══════════════════════════════════════════════════════╝
echo.

REM 获取脚本所在目录
cd /d "%~dp0"

REM 检查 Python
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo ❌ 错误: 未找到 Python，请先安装 Python 3.9+
    pause
    exit /b 1
)

for /f "tokens=2 delims= " %%v in ('python --version') do set PYTHON_VERSION=%%v
echo 📌 Python 版本: %PYTHON_VERSION%

REM 检查 Ollama
where ollama >nul 2>nul
if %errorlevel% neq 0 (
    echo.
    echo ⚠️  警告: 未找到 ollama 命令
    echo    请先安装 Ollama: https://ollama.ai
    echo.
    set /p CONTINUE="是否继续？(y/n): "
    if /i not "%CONTINUE%"=="y" exit /b 1
)

REM 检查 Ollama 服务
echo.
echo 🔍 检查 Ollama 服务...
curl -s http://localhost:11434/api/tags >nul 2>nul
if %errorlevel% equ 0 (
    echo ✅ Ollama 服务已运行
) else (
    echo ⚠️  Ollama 服务未运行
    echo    正在尝试启动...
    start "" /b ollama serve
    timeout /t 3 /nobreak >nul
    curl -s http://localhost:11434/api/tags >nul 2>nul
    if %errorlevel% neq 0 (
        echo ❌ Ollama 启动失败
        echo    请手动运行: ollama serve
        pause
        exit /b 1
    )
    echo ✅ Ollama 服务已启动
)

REM 创建虚拟环境
if not exist "venv" (
    echo.
    echo 🔧 首次运行，正在创建虚拟环境...
    python -m venv venv
    echo ✅ 虚拟环境已创建
)

REM 激活虚拟环境
call venv\Scripts\activate.bat

REM 安装依赖
echo.
echo 📦 正在检查/安装依赖包...
python -m pip install -q --upgrade pip
python -m pip install -q -r requirements.txt
echo ✅ 依赖包已就绪

REM 配置文件
if not exist ".env" (
    if exist ".env.example" (
        copy .env.example .env >nul
        echo ℹ️  已创建默认配置文件 .env
    )
)

REM 创建必要目录
if not exist "data\uploads" mkdir data\uploads
if not exist "data\chroma_db" mkdir data\chroma_db

REM 检查模型
echo.
echo 🤖 检查推荐模型...

for /f "tokens=2 delims==" %%a in ('findstr "^OLLAMA_MODEL=" .env 2^>nul') do set CHAT_MODEL=%%a
for /f "tokens=2 delims==" %%a in ('findstr "^OLLAMA_EMBEDDING_MODEL=" .env 2^>nul') do set EMBED_MODEL=%%a

if "%CHAT_MODEL%"=="" set CHAT_MODEL=qwen2.5:7b
if "%EMBED_MODEL%"=="" set EMBED_MODEL=nomic-embed-text

set NEED_DOWNLOAD=0

ollama list | findstr /i "%CHAT_MODEL%" >nul 2>nul
if %errorlevel% neq 0 (
    echo    ⚠️  对话模型 %CHAT_MODEL% 未安装
    set NEED_DOWNLOAD=1
)

ollama list | findstr /i "%EMBED_MODEL%" >nul 2>nul
if %errorlevel% neq 0 (
    echo    ⚠️  嵌入模型 %EMBED_MODEL% 未安装
    set NEED_DOWNLOAD=1
)

if %NEED_DOWNLOAD% equ 1 (
    echo.
    set /p DOWNLOAD="是否现在下载必要模型？(y/n): "
    if /i "%DOWNLOAD%"=="y" (
        if %errorlevel% neq 0 (
            ollama list | findstr /i "%CHAT_MODEL%" >nul 2>nul
            if %errorlevel% neq 0 (
                echo.
                echo 📥 正在下载对话模型 %CHAT_MODEL% ...
                call ollama pull %CHAT_MODEL%
            )
        )
        ollama list | findstr /i "%EMBED_MODEL%" >nul 2>nul
        if %errorlevel% neq 0 (
            echo.
            echo 📥 正在下载嵌入模型 %EMBED_MODEL% ...
            call ollama pull %EMBED_MODEL%
        )
        echo ✅ 模型安装完成！
    ) else (
        echo ℹ️  稍后可手动运行: ollama pull %CHAT_MODEL% ^&^& ollama pull %EMBED_MODEL%
    )
)

REM 启动服务
echo.
echo ╭──────────────────────────────────────────────────────╮
echo │  🚀 启动 Ollama 本地知识库...                       │
echo ╰──────────────────────────────────────────────────────╯
echo.

cd backend
python main.py

pause
