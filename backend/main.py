"""
Ollama 本地知识库 - FastAPI 主应用（已修复模型检测）
提供文档上传、向量化、检索和智能问答的 RESTful API
完全基于本地 Ollama 运行，无需云端 API Key
"""
import os
import sys
from pathlib import Path
from typing import List, Optional, Dict, Any
from contextlib import asynccontextmanager

# 添加 backend 目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent))

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn

# ===== 使用新的配置接口 =====
from config import (
    OLLAMA_BASE_URL,
    HOST,
    PORT,
    UPLOAD_DIR,
    MAX_UPLOAD_SIZE,
    ALLOWED_EXTENSIONS,
    CHUNK_SIZE,
    CHUNK_OVERLAP,
    TOP_K,
    validate_config,
    get_chat_model,
    get_embed_model,
    set_effective_models
)
from document_processor import DocumentProcessor, validate_file_extension
from vector_store import VectorStore
from ollama_client import OllamaClient


# 全局实例（在 lifespan 中初始化）
vector_store: Optional[VectorStore] = None
doc_processor: Optional[DocumentProcessor] = None
ollama_client: Optional[OllamaClient] = None

# 全局缓存：实际使用的模型名（启动时由 validate_config 检测后设置）
_actual_chat_model = ""
_actual_embed_model = ""


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理 - 启动时初始化资源"""
    global vector_store, doc_processor, ollama_client
    global _actual_chat_model, _actual_embed_model

    print("\n" + "=" * 60)
    print("  🦙 Ollama 本地知识库 启动中...")
    print("=" * 60 + "\n")

    # ===== 第 1 步：验证并获取实际可用的模型 =====
    config_status = validate_config()

    # 打印检测结果
    for msg in config_status.get("messages", []):
        print(msg)

    # 如果 Ollama 不可用，给出明确提示但不退出（允许部分功能运行）
    if not config_status["ollama_available"]:
        print("\n⚠️  无法连接到 Ollama 服务")
        print("   请先在终端运行: ollama serve")
        print("   部分功能将不可用\n")

    # 设置实际检测到的模型名
    _actual_chat_model = config_status.get("effective_chat_model", "") or get_chat_model()
    _actual_embed_model = config_status.get("effective_embed_model", "") or get_embed_model()

    # 同步到 config 模块的全局状态
    set_effective_models(chat=_actual_chat_model, embed=_actual_embed_model)

    print(f"\n📌 实际使用对话模型: {_actual_chat_model}")
    print(f"📌 实际使用嵌入模型: {_actual_embed_model}")

    # ===== 第 2 步：初始化其他组件 =====
    try:
        vector_store = VectorStore(
            persist_dir=str(UPLOAD_DIR.parent / "chroma_db"),
            collection_name="knowledge_base_ollama"
        )
        print(f"✅ 向量数据库已初始化")

        doc_processor = DocumentProcessor(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP
        )
        print(f"✅ 文档处理器已初始化 (块大小: {CHUNK_SIZE}, 重叠: {CHUNK_OVERLAP})")

        # 使用实际检测到的模型名创建客户端
        ollama_client = OllamaClient(
            base_url=OLLAMA_BASE_URL,
            model=_actual_chat_model,
            embedding_model=_actual_embed_model
        )
        print(f"✅ Ollama 客户端已初始化")

        info = vector_store.get_collection_info()
        print(f"📚 当前知识库文档数: {info['document_count']}")

    except Exception as e:
        print(f"❌ 初始化失败: {e}")
        import traceback
        traceback.print_exc()

    print("\n" + "=" * 60)
    print("  ✨ 服务已就绪！完全离线运行 🎉")
    print(f"  📡 访问地址: http://{HOST}:{PORT}")
    print(f"  📱 Web 界面: http://{HOST}:{PORT}/app")
    print("=" * 60 + "\n")

    yield

    # 清理资源
    print("\n👋 服务正在关闭...")
    if ollama_client:
        ollama_client.session.close()


# 创建 FastAPI 应用
app = FastAPI(
    title="Ollama 本地知识库",
    description="基于 RAG 的私人智能问答系统 | 完全本地运行 | 无需 API Key",
    version="2.0.0",
    lifespan=lifespan
)

# CORS 中间件配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== 数据模型 ====================

class ChatRequest(BaseModel):
    """聊天请求模型"""
    query: str
    history: Optional[List[Dict[str, str]]] = None
    top_k: Optional[int] = TOP_K
    temperature: Optional[float] = None


class ChatResponse(BaseModel):
    """聊天响应模型"""
    answer: str
    sources: List[Dict[str, Any]]
    model: str


class StatusResponse(BaseModel):
    """状态响应模型"""
    status: str
    ollama_connected: bool
    model_info: Dict[str, Any]
    document_count: int
    sources: List[str]


class ModelPullRequest(BaseModel):
    """模型拉取请求"""
    model_name: str


# ==================== API 路由 ====================

@app.get("/", tags=["系统"])
async def root():
    """根路径 - 返回 API 信息"""
    return {
        "name": "Ollama 本地知识库",
        "version": "2.0.0",
        "type": "offline-local",
        "backend": "Ollama",
        "docs": "/docs",
        "ui": "/ui",
        "status": "running"
    }


@app.get("/api/status", response_model=StatusResponse, tags=["系统"])
async def get_status():
    """获取系统详细状态"""
    ollama_status = {
        "connected": False,
        "model": _actual_chat_model or "(未检测)",
        "model_installed": bool(_actual_chat_model),
        "embedding_model": _actual_embed_model or "(未检测)",
        "embedding_model_installed": bool(_actual_embed_model),
        "available_models": []
    }

    if ollama_client:
        try:
            result = ollama_client.test_connection()
            ollama_status["connected"] = result.get("success", False)
            ollama_status["model_installed"] = result.get("chat_model_installed", False) or bool(_actual_chat_model)
            ollama_status["embedding_model_installed"] = result.get("embedding_model_installed", False) or bool(_actual_embed_model)
            ollama_status["available_models"] = result.get("available_models", [])
        except Exception:
            pass

    sources = []
    doc_count = 0
    if vector_store:
        info = vector_store.get_collection_info()
        doc_count = info["document_count"]
        sources = vector_store.list_sources()

    return StatusResponse(
        status="ok" if ollama_status["connected"] else "warning",
        ollama_connected=ollama_status["connected"],
        model_info=ollama_status,
        document_count=doc_count,
        sources=sources
    )


@app.post("/api/upload", tags=["文档"])
async def upload_document(file: UploadFile = File(...)):
    """
    上传并处理文档

    支持格式：PDF, TXT, MD, DOCX, HTML, CSV
    文档将被分块、向量化后存入本地 ChromaDB
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="未选择文件")

    # 验证文件扩展名
    if not validate_file_extension(file.filename, ALLOWED_EXTENSIONS):
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件格式。支持: {', '.join(ALLOWED_EXTENSIONS)}"
        )

    # 保存上传文件
    file_path = UPLOAD_DIR / file.filename

    try:
        # 读取文件内容
        content = await file.read()

        # 检查文件大小
        if len(content) > MAX_UPLOAD_SIZE:
            raise HTTPException(
                status_code=400,
                detail=f"文件过大，最大支持 {MAX_UPLOAD_SIZE // 1024 // 1024}MB"
            )

        # 写入文件
        with open(file_path, 'wb') as f:
            f.write(content)

        # 处理文档
        chunks = doc_processor.process_file(str(file_path))
        print(f"\n📄 处理文件: {file.filename}")
        print(f"   分块数量: {len(chunks)}")

        if not chunks:
            raise HTTPException(status_code=400, detail="未能从文件中提取文本内容")

        # 使用 Ollama 生成本地嵌入向量
        print(f"   正在生成本地嵌入向量 (模型: {_actual_embed_model})...")
        texts = [chunk.content for chunk in chunks]
        embeddings = ollama_client.embed_batch(texts)

        # 存入本地向量数据库
        result = vector_store.add_documents(chunks, embeddings)

        return {
            "success": True,
            "message": f"文件处理完成！共 {len(chunks)} 个文本块已索引（完全本地处理）",
            "filename": file.filename,
            "chunks_count": len(chunks),
            "embedding_model": _actual_embed_model,
            "file_path": str(file_path)
        }

    except HTTPException:
        raise
    except Exception as e:
        # 清理可能的部分上传文件
        if file_path.exists():
            file_path.unlink()
        raise HTTPException(status_code=500, detail=f"处理文件时出错: {str(e)}")


@app.post("/api/chat", response_model=ChatResponse, tags=["对话"])
async def chat(request: ChatRequest):
    """
    智能问答 - RAG 增强对话

    基于本地知识库内容，使用 Ollama 本地模型回答问题
    完全离线运行，数据不出本地机器
    """
    if not ollama_client:
        raise HTTPException(status_code=503, detail="Ollama 客户端未初始化")

    if not request.query.strip():
        raise HTTPException(status_code=400, detail="问题不能为空")

    try:
        # 1. 使用本地嵌入模型将问题向量化
        print(f"\n💬 用户问题: {request.query[:50]}...")
        query_embedding = ollama_client.embed_single(request.query)

        # 2. 在本地知识库中搜索相关文档
        results = vector_store.search(
            query_embedding=query_embedding,
            top_k=request.top_k or TOP_K
        )
        print(f"   检索到 {len(results)} 条相关文档")

        # 3. 使用本地 LLM 生成回答
        if results:
            answer = ollama_client.rag_chat(
                query=request.query,
                context_documents=results,
                history=request.history,
                temperature=request.temperature
            )
        else:
            # 知识库中没有相关内容，直接用本地模型回答
            print("   知识库无相关内容，使用通用模式回答")
            answer = ollama_client.chat(
                messages=[{
                    "role": "system",
                    "content": "你是一个有帮助的AI助手。用户的问题在你的知识库中找不到相关信息，请根据你的通用知识尽力回答。"
                }, {
                    "role": "user",
                    "content": request.query
                }],
                temperature=request.temperature
            )

        # 格式化来源信息
        sources = []
        for r in results:
            src_path = r.get("metadata", {}).get("source", "未知")
            sources.append({
                "content": r["content"][:200] + "..." if len(r["content"]) > 200 else r["content"],
                "source": Path(src_path).name if src_path else "未知",
                "full_source": src_path,
                "page": r.get("metadata", {}).get("page", 0),
                "similarity": round(r["similarity"], 4)
            })

        print(f"   ✅ 回答生成完成")

        return ChatResponse(
            answer=answer,
            sources=sources,
            model=_actual_chat_model
        )

    except Exception as e:
        print(f"   ❌ 对话出错: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"对话出错: {str(e)}")


@app.delete("/api/documents/{filename}", tags=["文档"])
async def delete_document(filename: str):
    """删除指定文档及其索引"""
    try:
        file_path = UPLOAD_DIR / filename

        # 从向量库中删除
        result = vector_store.delete_by_source(str(file_path))

        # 删除物理文件
        if file_path.exists():
            file_path.unlink()

        return {
            "success": True,
            "message": f"已删除文档: {filename}",
            **result
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")


@app.get("/api/documents", tags=["文档"])
async def list_documents():
    """列出所有已上传的文档"""
    if not vector_store:
        return {"documents": []}

    sources = vector_store.list_sources()
    documents = []
    for src in sources:
        path = Path(src)
        documents.append({
            "filename": path.name,
            "path": src,
            "exists": path.exists(),
            "size": path.stat().st_size if path.exists() else 0
        })

    return {"documents": documents}


@app.delete("/api/clear", tags=["系统"])
async def clear_knowledge_base():
    """清空整个知识库"""
    try:
        result = vector_store.clear_all()

        # 清空上传目录中的文件
        for file in UPLOAD_DIR.glob("*"):
            if file.is_file():
                file.unlink()

        return {
            "success": True,
            "message": "知识库已清空",
            **result
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"清空失败: {str(e)}")


# ==================== 模型管理接口 ====================

@app.get("/api/models", tags=["模型"])
async def list_models():
    """列出 Ollama 中所有可用的模型"""
    if not ollama_client:
        return {"models": [], "error": "Ollama 客户端未初始化"}

    try:
        models = ollama_client.list_models()
        return {
            "models": models,
            "current_chat_model": _actual_chat_model,
            "current_embedding_model": _actual_embed_model
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/models/pull", tags=["模型"])
async def pull_model(request: ModelPullRequest):
    """拉取/下载新模型（异步任务）"""
    if not ollama_client:
        raise HTTPException(status_code=503, detail="Ollama 客户端未初始化")

    import asyncio

    async def download_task():
        progress_messages = []
        for msg in ollama_client.pull_model(request.model_name):
            progress_messages.append(msg)
            print(msg)
        return progress_messages

    task = asyncio.create_task(download_task())

    return {
        "success": True,
        "message": f"开始下载模型: {request.model_name}",
        "model": request.model_name,
        "tip": "使用 GET /api/models 查看下载进度和可用模型"
    }


@app.get("/api/test-connection", tags=["系统"])
async def test_connection():
    """测试 Ollama 连接和模型状态"""
    if not ollama_client:
        return {
            "success": False,
            "message": "Ollama 客户端未初始化"
        }

    result = ollama_client.test_connection()
    return result


# ==================== 静态文件服务（前端 UI）====================

frontend_path = Path(__file__).parent.parent / "frontend"
if frontend_path.exists():
    app.mount("/ui", StaticFiles(directory=str(frontend_path)), name="frontend")

    @app.get("/app", tags=["界面"])
    async def app_ui():
        """重定向到前端页面"""
        from fastapi.responses import RedirectResponse
        return RedirectResponse(url="/ui/index.html")


# ==================== 启动入口 ====================

if __name__ == "__main__":
    print("""
╔═══════════════════════════════════════════════════════╗
║     🦙 Ollama 私人本地知识库 v2.0                     ║
║                                                       ║
║   ✅ 完全离线运行 | ✅ 无需 API Key                   ║
║   基于 RAG 的智能问答                                  ║
║   支持 PDF/TXT/MD/DOCX/HTML/CSV                      ║
╚═══════════════════════════════════════════════════════╝
    """)

    uvicorn.run(
        "main:app",
        host=HOST,
        port=PORT,
        reload=True,
        log_level="info"
    )
