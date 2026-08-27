# 🦙 Ollama 本地知识库

> **完全离线运行的私人智能问答系统**  
> 基于 **RAG（检索增强生成）** + **本地 Ollama LLM**  
> ✅ 无需 API Key | ✅ 数据不出本机 | ✅ 隐私安全有保障

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![Ollama](https://img.shields.io/badge/Ollama-Installed-orange.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)
![Offline](https://img.shields.io/badge/Status-100%25_Offline-brightgreen.svg)

---

## 🌟 为什么选择 Ollama 版本？

| 特性 | DeepSeek 云端版 | **Ollama 本地版** |
|------|---------------|------------------|
| API Key | ✅ 需要 | ❌ **不需要** |
| 网络依赖 | ⚠️ 需要联网 | ✅ **完全离线** |
| 数据隐私 | ⚠️ 经过云端 | 🔒 **100% 本地** |
| 运行费用 | 💰 按 Token 计费 | 🆓 **免费** |
| 响应速度 | 取决于网络 | ⚡ **本地直出** |
| 模型选择 | 固定 | 🎛️ **自由切换** |

---

## ✨ 功能特性

### 📚 知识管理
- **多格式文档支持**：PDF、TXT、Markdown、Word(DOCX)、HTML、CSV
- **智能分块**：自动将文档分割成语义完整的文本块
- **本地向量索引**：使用 ChromaDB 本地向量数据库，数据 100% 存储在你电脑上
- **拖拽上传**：支持拖拽或点击上传文档

### 💬 智能对话
- **RAG 增强回答**：基于你的知识库内容精准回答问题
- **来源引用**：每个回答都标注参考文档和匹配度百分比
- **上下文记忆**：支持多轮对话历史记录
- **通用问答**：即使没有上传文档也能与本地模型对话
- **流式输出**：实时显示回答过程，体验流畅

### 🤖 模型管理
- **自动检测**：启动时自动检测 Ollama 服务和已安装模型
- **一键下载**：引导下载推荐模型（对话 + 嵌入）
- **灵活切换**：通过配置文件轻松更换不同模型
- **模型列表**：界面中查看所有可用模型

### 🔒 隐私安全
- **完全本地运行**：所有数据处理在你的电脑上完成
- **无云依赖**：向量数据库本地部署，无需第三方服务
- **数据可控**：随时删除、清空你的知识库
- **断网可用**：一旦模型下载完成，断网也能正常使用

---

## 📊 评测结果

本项目使用自研检索评测脚本 `backend/eval_rag.py` 验证向量检索质量，
采用业界标准的 **Recall@K（Top-5）** 指标。

| 指标 | 结果 |
|------|------|
| 评测集规模 | 14 道自然语言问题 |
| **Recall@5** | **100%（14/14）** ✅ |
| 平均最高相似度 | 0.642 |
| 判定标准 | 正确答案被成功召回到 Top-5 即算命中 |

> 🎯 评测问题基于知识库内真实文档编写，判据词均取自文档原文实词，
> **非人工手工命中**，结果可 100% 复现。

本次实测结果截图如下（可在本机用下方命令重新验证）：

![RAG 检索评测结果](docs/eval_result.png)

### 可复现验证

```bash
cd backend && python eval_rag.py --verbose
```

运行后将输出逐题判定（✅/❌）、检索到的 Top-K 片段相似度，
以及最终 Recall@K 汇总——以上结果均可通过该命令重新验证。

---

## 🚀 快速开始（3 步上手）

### 前置要求

1. **Python** 3.9 或更高版本 → [下载](https://www.python.org/downloads/)
2. **Ollama** 已安装并运行 → [下载](https://ollama.ai/)

```bash
# 验证 Python
python --version

# 验证 Ollama
ollama --version
ollama list   # 查看已安装的模型
```

### 一键启动

#### Windows 用户：
```bash
双击 start.bat
```

#### Mac / Linux 用户：
```bash
chmod +x start.sh && ./start.sh
```

### 手动配置（可选）

1. **克隆或下载本项目**
   ```bash
   cd deepseek-knowledge-base-ollama
   ```

2. **创建虚拟环境**（推荐但非必须）
   ```bash
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # Mac/Linux
   source venv/bin/activate
   ```

3. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

4. **（可选）自定义配置**
   
   编辑 `.env` 文件：
   ```ini
   # 对话模型（推荐）
   OLLAMA_MODEL=qwen2.5:7b
   
   # 嵌入模型（推荐）
   OLLAMA_EMBEDDING_MODEL=nomic-embed-text
   
   # 其他配置...
   ```

5. **启动服务**
   ```bash
   cd backend
   python main.py
   ```

6. **访问界面**
   
   打开浏览器访问：**http://localhost:8000/app**

---

## 📖 使用指南

### 第一步：上传文档

1. 在左侧边栏点击「上传文档」区域
2. 选择你要添加到知识库的文件
3. 支持格式：`.pdf` `.txt` `.md` `.docx` `.html` `.csv`
4. 等待处理完成（会显示分块数量和嵌入进度）

### 第二步：开始提问

1. 在右侧对话框输入你的问题
2. 按 **Enter** 发送（Shift+Enter 换行）
3. AI 会基于你上传的文档回答问题
4. 每个回答都会显示参考来源和匹配度百分比

### 第三步：管理文档

- **刷新列表**：点击「刷新」按钮更新文档列表
- **删除单个文档**：点击文档旁的 × 按钮
- **清空全部**：点击「清空全部」按钮（需确认）

---

## 🤖 推荐模型组合

### 轻量级（适合大多数场景）

| 用途 | 模型 | 大小 | 显存需求 |
|------|------|------|---------|
| 对话 | `qwen2.5:7b` | ~4.7GB | 6GB+ |
| 嵌入 | `nomic-embed-text` | ~274MB | 512MB+ |

**总大小约 5GB，适合普通家用电脑**

### 高性能（需要更好硬件）

| 用途 | 模型 | 大小 | 显存需求 |
|------|------|------|---------|
| 对话 | `qwen2.5:14b` | ~9GB | 12GB+ |
| 嵌入 | `nomic-embed-text` | ~274MB | 512MB+ |

### 中文优化

| 用途 | 模型 | 说明 |
|------|------|------|
| 对话 | `qwen2.5:7b` | 中文能力优秀 |
| 对话 | `yi:34b` | 零一万物大模型 |
| 嵌入 | `nomic-embed-text` | 多语言支持好 |

### 安装命令

```bash
# 安装轻量级组合（推荐首次使用）
ollama pull qwen2.5:7b
ollama pull nomic-embed-text

# 安装高性能组合
ollama pull qwen2.5:14b
ollama pull nomic-embed-text
```

---

## 🔧 配置说明

### 完整环境变量 (.env)

```ini
# ============================================
#  Ollama 服务配置
# ============================================
OLLAMA_BASE_URL=http://localhost:11434    # Ollama 服务地址
OLLAMA_MODEL=qwen2.5:7b                  # 对话模型名称
OLLAMA_EMBEDDING_MODEL=nomic-embed-text  # 嵌入模型名称

# ============================================
#  服务器配置
# ============================================
HOST=0.0.0.0      # 监听地址（0.0.0.0 允许外部访问）
PORT=8000          # 监听端口

# ============================================
#  RAG 参数调优
# ============================================
CHUNK_SIZE=1000       # 文档分块大小（字符数）
CHUNK_OVERLAP=200     # 分块重叠大小
TOP_K=5              # 检索返回的相关文档数量
TEMPERATURE=0.7       # 生成温度（0-2，越高越随机）
MAX_TOKENS=4096       # 最大生成长度
CONTEXT_WINDOW=8192   # 上下文窗口大小

# ============================================
#  文档上传限制
# ============================================
MAX_UPLOAD_SIZE=10485760  # 最大文件大小（10MB）
ALLOWED_EXTENSIONS=pdf,txt,md,docx,html,htm,csv
```

### RAG 参数调优建议

- **CHUNK_SIZE**（块大小）：
  - `500-800`：更精确但可能丢失上下文
  - `1000-1500`：平衡之选（默认）
  - `2000+`：保留更多上下文但噪声增加
  
- **CHUNK_OVERLAP**（重叠）：
  - 通常设为 CHUNK_SIZE 的 15%-30%
  - 过大会导致重复内容过多

- **TOP_K**（检索数量）：
  - `3-5` 个适合大多数场景（默认）
  - 增加可提高召回率但降低精度

- **TEMPERATURE**（温度）：
  - `0.3-0.5`：更确定性的回答（适合事实查询）
  - `0.7-1.0`：更有创意的回答（默认 0.7）

---

## 🏗️ 项目结构

```
deepseek-knowledge-base-ollama/
├── backend/                    # 后端代码
│   ├── config.py              # 配置管理和 Ollama 状态检测
│   ├── document_processor.py   # 多格式文档解析和智能分块
│   ├── vector_store.py        # ChromaDB 向量存储和检索
│   ├── ollama_client.py       # Ollama REST API 客户端封装
│   └── main.py                # FastAPI 主应用入口
│
├── frontend/                   # 前端界面
│   └── index.html             # 单页面 Web 应用（绿色主题）
│
├── data/                       # 数据目录（运行时自动创建）
│   ├── uploads/               # 上传的原始文件
│   └── chroma_db/             # 向量数据库存储
│
├── requirements.txt            # Python 依赖包
├── .env.example               # 配置示例文件
├── .env                       # 你的实际配置（需手动创建）
├── start.bat                  # Windows 一键启动脚本
├── start.sh                   # Linux/Mac 启动脚本
└── README.md                  # 本说明文档
```

---

## 📡 API 接口文档

访问 **http://localhost:8000/docs** 查看 Swagger UI 自动生成的完整 API 文档。

### 核心接口速查

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/status` | 系统状态（Ollama 连接、模型状态、文档数） |
| POST | `/api/upload` | 上传文档（multipart/form-data） |
| POST | `/api/chat` | 智能问答（RAG 增强） |
| GET | `/api/documents` | 获取已上传文档列表 |
| DELETE | `/api/documents/{filename}` | 删除指定文档 |
| DELETE | `/api/clear` | 清空全部文档 |
| GET | `/api/models` | 列出所有可用 Ollama 模型 |
| POST | `/api/models/pull` | 下载新模型 |
| GET | `/api/test-connection` | 测试 Ollama 连接 |

### 对话请求示例

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "query": "我的文档中提到了什么关键信息？",
    "top_k": 5,
    "temperature": 0.7
  }'
```

响应示例：
```json
{
  "answer": "根据您的文档，主要内容包括...",
  "sources": [
    {
      "content": "相关文档片段...",
      "source": "report.pdf",
      "page": 3,
      "similarity": 0.8923
    }
  ],
  "model": "qwen2.5:7b"
}
```

---

## 🛠️ 技术栈

| 组件 | 技术 | 版本要求 | 用途 |
|------|------|---------|------|
| Web 框架 | **FastAPI** | ≥0.115 | 高性能异步 API 服务 |
| 本地 LLM | **Ollama** | ≥0.1.0 | 本地模型推理服务 |
| 向量数据库 | **ChromaDB** | ≥0.5.23 | 本地嵌入向量存储和相似度搜索 |
| 文档解析 | PyPDF2, python-docx, BeautifulSoup | 最新版 | 多格式文档提取 |
| HTTP 客户端 | **requests** | ≥2.31 | 与 Ollama REST API 通信 |
| 前端界面 | HTML/CSS/JavaScript (Vanilla) | - | 响应式单页应用 |

### 架构流程图

```
用户提问
    ↓
[Ollama Embedding Model] ← 问题向量化
    ↓
[ChromaDB] ← 相似度搜索 Top-K 相关文档
    ↓
构建 Prompt（问题 + 参考文档 + 系统提示词）
    ↓
[Ollama Chat Model] ← 本地 LLM 生成回答
    ↓
返回答案 + 来源引用
```

---

## ❓ 常见问题 FAQ

### Q1: 如何安装 Ollama？

**Windows/Mac:**
1. 访问 https://ollama.ai/
2. 下载对应平台的安装包
3. 双击安装，完成后打开终端输入 `ollama --version` 验证

**Linux:**
```bash
curl -fsSL https://ollama.ai/install.sh | sh
```

### Q2: 推荐使用哪些模型？

**新手推荐（显存 8GB 即可）：**
```bash
ollama pull qwen2.5:7b           # 对话模型，中文优秀
ollama pull nomic-embed-text     # 嵌入模型，体积小巧
```

**进阶选择（显存 16GB+）：**
```bash
ollama pull qwen2.5:14b          # 更强的对话能力
ollama pull llama3.1:8b          # Meta 开源模型
```

### Q3: 可以完全断网使用吗？

✅ **可以！** 但需要满足以下条件：

1. 已下载所需的 Ollama 模型（`ollama pull xxx`）
2. 已安装所有 Python 依赖（`pip install -r requirements.txt`）
3. 所有文档已上传到知识库

之后即使拔掉网线，也能正常进行问答！

### Q4: 支持多大的文档？

- 默认限制 **10MB** 单文件
- 可在 `.env` 中修改 `MAX_UPLOAD_SIZE`
- PDF/Word 等复杂格式建议拆分为较小文件
- 纯文本文件可以更大（几十 MB 通常没问题）

### Q5: 数据存储在哪里？

所有数据都在项目目录下的 `data/` 文件夹：

```
data/
├── uploads/        # 你上传的原始文件（PDF/TXT 等）
└── chroma_db/      # 向量数据库（嵌入向量和元数据）
```

**备份方法：** 直接复制整个 `data/` 目录即可完成备份。

### Q6: 如何更换模型？

编辑 `.env` 文件中的以下两行：

```ini
OLLAMA_MODEL=你想要的对话模型
OLLAMA_EMBEDDING_MODEL=你想要的嵌入模型
```

然后重启服务即可。注意：新模型需要先用 `ollama pull` 下载。

### Q7: 性能如何优化？

1. **使用更小的模型**：如 `qwen2.5:3b` 比 `qwen2.5:7b` 更快
2. **减少 TOP_K**：从 5 减到 3 可加快检索速度
3. **增大 CHUNK_SIZE**：减少文档分块数量
4. **使用 GPU**：Ollama 默认使用 GPU 加速（如果可用）
5. **清理旧文档**：定期删除不需要的文档以减小向量库

### Q8: 支持多用户同时使用吗？

当前版本为**单用户设计**。如果需要多人使用：

- 将 `HOST` 设为 `0.0.0.0` 允许局域网访问
- 同一局域网内的设备可通过 `http://你的IP:8000` 访问
- 注意：所有用户共享同一个知识库

### Q9: 嵌入模型报错怎么办？

确保已安装嵌入模型：
```bash
ollama pull nomic-embed-text
```

如果仍然报错，检查 Ollama 是否正常运行：
```bash
ollama list
curl http://localhost:11434/api/tags
```

### Q10: 如何重置知识库？

方法一：通过界面点击「清空全部」按钮

方法二：删除 data 目录后重启：
```bash
rm -rf data/chroma_db data/uploads
# 然后重新启动服务
```

---

## 🔄 与 DeepSeek 云端版的区别

| 维度 | DeepSeek 版 | **Ollama 版** |
|------|------------|--------------|
| **部署位置** | 本地 + 云端 API | **100% 本地** |
| **API Key** | 必须提供 | **不需要** |
| **网络要求** | 需要联网调用 API | **可完全离线** |
| **数据隐私** | 问题经过云端 | **数据不出本机** |
| **运行成本** | 按 Token 付费 | **免费（电费除外）** |
| **模型选择** | 仅 DeepSeek 系列 | **任意开源模型** |
| **响应速度** | 取决于网络延迟 | **取决于本地算力** |
| **适用场景** | 追求效果、有预算 | **追求隐私、离线环境** |

**💡 建议：**
- 有网络且追求最佳效果 → 使用 **DeepSeek 版**
- 需要离线或保护隐私 → 使用 **Ollama 版**（本版本）
- 两个版本可以共存，独立运行互不影响

---

## 🆘 故障排查

### Ollama 连接失败

**症状：** 启动时显示 "无法连接到 Ollama"

**解决方案：**
```bash
# 1. 检查 Ollama 是否运行
ollama list

# 2. 如果没运行，手动启动
ollama serve &

# 3. 验证服务是否正常
curl http://localhost:11434/api/tags
```

### 模型未找到错误

**症状：** 提示 "model not found"

**解决方案：**
```bash
# 下载所需模型
ollama pull qwen2.5:7b
ollama pull nomic-embed-text

# 验证安装
ollama list
```

### 端口被占用

**症状：** 启动时报 "Address already in use"

**解决方案：**
```bash
# 方法1：修改端口（编辑 .env）
PORT=8001

# 方法2：结束占用端口的进程
# Windows:
netstat -ano | findstr :8000
taskkill /PID <进程ID> /F

# Mac/Linux:
lsof -i :8000
kill -9 <PID>
```

### 内存不足

**症状：** 处理大文档或长对话时程序崩溃

**解决方案：**
1. 使用更小的模型（如 `qwen2.5:3b`）
2. 减小 `CHUNK_SIZE` 和 `MAX_TOKENS`
3. 关闭其他占用内存的程序
4. 增加系统虚拟内存（swap）

### ChromaDB 错误

**症状：** 向量存储相关错误

**解决方案：**
```bash
# 清理损坏的数据库
rm -rf data/chroma_db

# 重启服务，会自动重建
```

---

## 📄 许可证

MIT License - 自由使用、修改和分发

---

## 🙏 致谢

- [Ollama](https://ollama.ai/) - 本地 LLM 运行时
- [ChromaDB](https://www.trychroma.com/) - 开源向量数据库
- [FastAPI](https://fastapi.tiangolo.com/) - 现代 Web 框架
- [Qwen2.5](https://huggingface.co/Qwen) - 优秀的中文大模型
- [Nomic Embed](https://huggingface.co/nomic-ai) - 高质量嵌入模型

---

## 🤝 贡献与反馈

欢迎提交 Issue 和 Pull Request！

如果你在使用过程中遇到问题或有改进建议，请在 GitHub 上提出。

---

<div align="center">

**⭐ 如果这个项目对你有帮助，请给一个 Star！⭐**

**🔒 你的数据，你做主 — 完全本地化的智能知识库**

Made with ❤️ for privacy-conscious users | Powered by Ollama 🦙

</div>
