"""
配置管理模块 - Ollama 版本（已修复模型检测）
"""
import os
from dotenv import load_dotenv
from pathlib import Path

# 加载 .env 文件（必须在项目根目录）
BASE_DIR = Path(__file__).parent.parent
ENV_FILE = BASE_DIR / ".env"

if ENV_FILE.exists():
    load_dotenv(ENV_FILE)
    print(f"✅ 已加载配置文件: {ENV_FILE}")
else:
    load_dotenv()  # 尝试默认位置
    print(f"⚠️  未找到 .env 文件，使用默认配置或环境变量")

# ============================================
#  Ollama 配置
# ============================================
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

# 模型名称（支持 :latest 后缀自动处理）
OLLAMA_MODEL_RAW = os.getenv("OLLAMA_MODEL", "").strip()
OLLAMA_EMBEDDING_MODEL_RAW = os.getenv("OLLAMA_EMBEDDING_MODEL", "").strip()

# ============================================
#  服务器配置
# ============================================
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8000"))

# ============================================
#  数据目录配置
# ============================================
CHROMA_PERSIST_DIR = Path(os.getenv("CHROMA_PERSIST_DIR", str(BASE_DIR / "data" / "chroma_db")))
CHROMA_PERSIST_DIR.mkdir(parents=True, exist_ok=True)

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", str(BASE_DIR / "data" / "uploads")))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_UPLOAD_SIZE = int(os.getenv("MAX_UPLOAD_SIZE", "10485760"))
ALLOWED_EXTENSIONS = set(os.getenv("ALLOWED_EXTENSIONS", "pdf,txt,md,docx,html,htm,csv").split(","))

# ============================================
#  RAG 参数
# ============================================
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1000"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "200"))
TOP_K = int(os.getenv("TOP_K", "5"))
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.7"))
MAX_TOKENS = int(os.getenv("MAX_TOKENS", "4096"))


def _strip_tag(name: str) -> str:
    """去掉模型名的 :latest 等标签后缀"""
    return name.split(":")[0] if ":" in name else name


def validate_config() -> dict:
    """
    验证配置并检测可用模型
    
    核心逻辑：
    1. 调用 Ollama API 获取已安装模型列表
    2. 用多种方式匹配用户配置的模型名
    3. 如果未配置，自动选择最合适的已安装模型
    """
    status = {
        "ollama_available": False,
        "model_available": False,
        "embedding_model_available": False,
        "configured_chat_model": OLLAMA_MODEL_RAW or "(未配置)",
        "configured_embed_model": OLLAMA_EMBEDDING_MODEL_RAW or "(未配置)",
        "effective_chat_model": "",
        "effective_embed_model": "",
        "installed_models": [],
        "messages": []
    }

    try:
        import requests
        resp = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
        
        if resp.status_code != 200:
            status["messages"].append(f"Ollama 服务返回异常 (HTTP {resp.status_code})")
            return status

        status["ollama_available"] = True
        models_data = resp.json().get("models", [])
        
        # 收集所有已安装模型名（带标签和不带标签）
        installed_with_tag = [m.get("name", "") for m in models_data]
        installed_no_tag = [_strip_tag(m) for m in installed_with_tag]
        status["installed_models"] = installed_with_tag
        
        print(f"\n📋 Ollama 已安装模型 ({len(installed_with_tag)} 个):")
        for m in installed_with_tag:
            print(f"   • {m}")
        
        # ====== 检测对话模型 ======
        chat_model = _find_best_match(
            OLLAMA_MODEL_RAW,
            installed_with_tag,
            installed_no_tag,
            "对话",
            preferred_keywords=["instruct", "chat"],
            exclude_keywords=["embed", "code-", "tool"]
        )
        
        if chat_model:
            status["model_available"] = True
            status["effective_chat_model"] = chat_model
            status["messages"].append(f"✅ 对话模型: {chat_model}")
        else:
            status["messages"].append(
                f"❌ 对话模型 '{OLLAMA_MODEL_RAW or '未配置'}' 未找到\n"
                f"   已安装: {', '.join(installed_with_tag) or '(无)'}\n"
                f"   💡 解决: 运行 ollama pull <模型名> 或在 .env 中设置正确的 OLLAMA_MODEL"
            )
        
        # ====== 检测嵌入模型 ======
        embed_model = _find_best_match(
            OLLAMA_EMBEDDING_MODEL_RAW,
            installed_with_tag,
            installed_no_tag,
            "嵌入",
            preferred_keywords=["embed", "nomic", "mxbai"],
            exclude_keywords=[]
        )
        
        if embed_model:
            status["embedding_model_available"] = True
            status["effective_embed_model"] = embed_model
            status["messages"].append(f"✅ 嵌入模型: {embed_model}")
        else:
            status["messages"].append(
                f"❌ 嵌入模型 '{OLLAMA_EMBEDDING_MODEL_RAW or '未配置'}' 未找到\n"
                f"   💡 建议: 运行 ollama pull nomic-embed-text"
            )

    except requests.exceptions.ConnectionError:
        status["messages"].append(
            f"❌ 无法连接到 Ollama ({OLLAMA_BASE_URL})\n"
            f"   请先启动 Ollama: 在终端运行 ollama serve"
        )
    except Exception as e:
        status["messages"].append(f"⚠️ 检测出错: {e}")

    return status


def _find_best_match(
    configured: str,
    installed_with_tag: list,
    installed_no_tag: list,
    model_type: str,
    preferred_keywords: list,
    exclude_keywords: list
) -> str:
    """
    智能查找最佳匹配模型
    
    匹配优先级：
    1. 完全匹配（含 :tag）
    2. 去掉 :latest 后完全匹配
    3. 配置名是某个已安装模型的前缀
    4. 某个已安装模型包含配置名
    5. 未配置时自动选择最合适的
    """
    
    # 情况 1：未配置 → 自动选择
    if not configured:
        print(f"\n   🔄 {model_type}模型未配置，正在自动选择...")
        for m in installed_with_tag:
            m_lower = m.lower()
            # 优先选择包含首选关键词且不包含排除关键词的
            if any(kw in m_lower for kw in preferred_keywords):
                if not any(kw in m_lower for kw in exclude_keywords):
                    print(f"   ✅ 自动选中: {m}")
                    return m
        # 如果没有匹配关键词的，返回第一个非嵌入模型作为对话模型
        if installed_with_tag:
            selected = installed_with_tag[0]
            print(f"   ✅ 默认选中: {selected}")
            return selected
        return ""
    
    cfg_no_tag = _strip_tag(configured).lower()
    cfg_with_tag = configured.lower()
    
    # 情况 2：精确匹配（带标签）
    for m in installed_with_tag:
        if m.lower() == cfg_with_tag or m.lower() == cfg_no_tag:
            return m
    
    # 情况 3：精确匹配（不带标签）
    for i, m in enumerate(installed_no_tag):
        if m.lower() == cfg_no_tag:
            return installed_with_tag[i]  # 返回带标签的完整名称
    
    # 情况 4：前缀/包含匹配
    for m in installed_with_tag:
        m_lower = m.lower()
        m_no_tag = _strip_tag(m).lower()
        
        # 配置名是安装名前缀: "qwen2" → 匹配 "qwen2:7b-instruct"
        if m_no_tag.startswith(cfg_no_tag) or m_lower.startswith(cfg_no_tag):
            print(f"   🔍 前缀匹配: '{configured}' → '{m}'")
            return m
        
        # 安装名包含配置名主要部分
        cfg_parts = cfg_no_tag.replace("-", ":").replace(".", ":").split(":")
        if len(cfg_parts) >= 1:
            # 至少第一部分（模型家族）要匹配
            if cfg_parts[0] in m_no_tag.split("-")[0].split(":")[0]:
                print(f"   🔍 家族匹配: '{configured}' → '{m}'")
                return m
    
    # 情况 5：模糊匹配 — 找名字最相似的
    best_match = None
    best_score = 0
    for m in installed_with_tag:
        m_no_tag = _strip_tag(m).lower()
        # 计算公共前缀长度
        common = 0
        for a, b in zip(cfg_no_tag, m_no_tag):
            if a == b:
                common += 1
            else:
                break
        if common > best_score and common >= 3:  # 至少3个字符相同
            best_score = common
            best_match = m
    
    if best_match:
        print(f"   🔍 模糊匹配: '{configured}' → '{best_match}' (相似度 {best_score})")
        return best_match
    
    return ""


# 全局缓存：实际使用的模型名（validate_config 后更新）
_effective_chat_model = OLLAMA_MODEL_RAW or ""
_effective_embed_model = OLLAMA_EMBEDDING_MODEL_RAW or ""


def get_chat_model() -> str:
    """获取实际使用的对话模型名"""
    return _effective_chat_model or OLLAMA_MODEL_RAW or "qwen2:7b-instruct"


def get_embed_model() -> str:
    """获取实际使用的嵌入模型名"""
    return _effective_embed_model or OLLAMA_EMBEDDING_MODEL_RAW or "nomic-embed-text"


def set_effective_models(chat: str, embed: str):
    """由 main.py 在启动时调用，设置检测到的有效模型名"""
    global _effective_chat_model, _effective_embed_model
    if chat:
        _effective_chat_model = chat
    if embed:
        _effective_embed_model = embed
