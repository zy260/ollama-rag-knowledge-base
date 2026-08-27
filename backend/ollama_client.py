"""
Ollama 本地客户端 - 对话和嵌入功能
通过 Ollama REST API 与本地 LLM 模型交互
"""
import json
from typing import List, Dict, Any, Optional, Generator
from dataclasses import dataclass

try:
    import requests
except ImportError:
    raise ImportError("请安装 requests: pip install requests")

from config import (
    OLLAMA_BASE_URL,
    TEMPERATURE,
    MAX_TOKENS,
    get_chat_model,
    get_embed_model
)


@dataclass
class ChatMessage:
    """聊天消息"""
    role: str  # system, user, assistant
    content: str


class OllamaClient:
    """Ollama 本地 API 客户端封装"""

    def __init__(
        self,
        base_url: str = None,
        model: str = None,
        embedding_model: str = None
    ):
        """
        初始化客户端

        Args:
            base_url: Ollama 服务地址（默认从配置读取）
            model: 对话模型名称（默认自动检测）
            embedding_model: 嵌入模型名称（默认自动检测）
        """
        self.base_url = (base_url or OLLAMA_BASE_URL).rstrip('/')
        self.model = model or get_chat_model()
        self.embedding_model = embedding_model or get_embed_model()

        # 创建会话（连接复用）
        self.session = requests.Session()
        self.session.timeout = 120  # 长对话可能需要更长时间

    def _request(self, endpoint: str, payload: dict, stream: bool = False) -> Any:
        """
        发送请求到 Ollama API

        Args:
            endpoint: API 端点
            payload: 请求载荷
            stream: 是否流式返回

        Returns:
            API 响应
        """
        url = f"{self.base_url}{endpoint}"

        try:
            if stream:
                return self.session.post(url, json=payload, stream=True)
            else:
                resp = self.session.post(url, json=payload)
                resp.raise_for_status()
                return resp.json()
        except requests.exceptions.ConnectionError:
            raise ConnectionError(f"无法连接到 Ollama 服务 ({self.base_url})，请确保 Ollama 已启动")
        except requests.exceptions.Timeout:
            raise TimeoutError("Ollama 请求超时，请检查模型是否正在运行")
        except requests.exceptions.HTTPError as e:
            status_code = e.response.status_code if e.response is not None else "未知"
            raise Exception(f"Ollama API 错误 (HTTP {status_code}): {e}")

    # ==================== 模型管理 ====================

    def list_models(self) -> List[Dict[str, Any]]:
        """列出所有已安装的模型"""
        try:
            result = self._request("/api/tags", {})
            return result.get("models", [])
        except Exception as e:
            print(f"获取模型列表失败: {e}")
            return []

    def pull_model(self, model_name: str, stream: bool = True) -> Generator[str, None, None]:
        """
        拉取/下载模型

        Args:
            model_name: 模型名称
            stream: 是否流式显示进度

        Yields:
            进度信息字符串
        """
        url = f"{self.base_url}/api/pull"
        payload = {"name": model_name}

        try:
            with self.session.post(url, json=payload, stream=True) as resp:
                for line in resp.iter_lines():
                    if line:
                        data = json.loads(line)
                        status = data.get("status", "")
                        if "error" in data:
                            yield f"❌ 错误: {data['error']}"
                        elif "completed" in data and data["completed"]:
                            yield f"✅ {status}"
                        elif "total" in data and data["total"] > 0:
                            progress = (data.get("completed", 0) / data["total"]) * 100
                            yield f"⏳ {status} ({progress:.1f}%)"
                        else:
                            yield f"📥 {status}"
        except Exception as e:
            yield f"❌ 下载失败: {e}"

    def check_model_exists(self, model_name: str) -> bool:
        """检查模型是否已安装"""
        models = self.list_models()
        model_names = [m.get("name", "") for m in models]
        return model_name in model_names or any(model_name in n for n in model_names)

    # ==================== 对话功能 ====================

    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = None,
        max_tokens: int = None,
        stream: bool = False,
        **kwargs
    ) -> Any:
        """
        发起对话请求

        Args:
            messages: 消息列表 [{"role": "user", "content": "..."}]
            temperature: 温度参数（0-2）
            max_tokens: 最大生成token数
            stream: 是否流式输出
            **kwargs: 其他API参数（如 top_k, top_p 等）

        Returns:
            API响应或流式生成器
        """
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": stream,
            "options": {
                "temperature": temperature or TEMPERATURE,
                "num_predict": max_tokens or MAX_TOKENS,
            }
        }

        # 合并额外选项
        if kwargs:
            payload["options"].update(kwargs)

        if stream:
            resp = self._request("/api/chat", payload, stream=True)
            return self._stream_response(resp)
        else:
            result = self._request("/api/chat", payload)
            return result.get("message", {}).get("content", "")

    def _stream_response(self, response) -> Generator[str, None, None]:
        """流式响应生成器"""
        try:
            for line in response.iter_lines():
                if line:
                    data = json.loads(line)
                    content = data.get("message", {}).get("content", "")
                    if content:
                        yield content
        finally:
            response.close()

    # ==================== 嵌入功能 ====================

    def embed(self, texts: List[str]) -> List[List[float]]:
        """
        获取文本嵌入向量（批量）

        Args:
            texts: 待嵌入的文本列表

        Returns:
            嵌入向量列表
        """
        embeddings = []

        # Ollama embed API 支持批量输入
        for text in texts:
            embedding = self.embed_single(text)
            embeddings.append(embedding)

        return embeddings

    def embed_single(self, text: str) -> List[float]:
        """
        获取单个文本的嵌入向量

        Args:
            text: 待嵌入的文本

        Returns:
            嵌入向量（通常为 768 维或更高）
        """
        payload = {
            "model": self.embedding_model,
            "prompt": text
        }

        result = self._request("/api/embeddings", payload)

        if "embedding" not in result:
            raise Exception(f"嵌入向量获取失败: {result.get('error', '未知错误')}")

        return result["embedding"]

    def embed_batch(self, texts: List[str], batch_size: int = 10) -> List[List[float]]:
        """
        批量获取嵌入向量（带进度）

        Args:
            texts: 文本列表
            batch_size: 批次大小

        Returns:
            嵌入向量列表
        """
        from tqdm import tqdm

        all_embeddings = []
        total = len(texts)

        print(f"\n📊 正在生成嵌入向量... (共 {total} 个文本)")

        for i in tqdm(range(0, total, batch_size), desc="嵌入进度"):
            batch = texts[i:i + batch_size]
            batch_embeddings = [self.embed_single(t) for t in batch]
            all_embeddings.extend(batch_embeddings)

        print(f"✅ 嵌入向量生成完成！共 {len(all_embeddings)} 个\n")
        return all_embeddings

    # ==================== RAG 对话 ====================

    def rag_chat(
        self,
        query: str,
        context_documents: List[Dict[str, Any]],
        system_prompt: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
        **kwargs
    ) -> str:
        """
        RAG 增强对话

        Args:
            query: 用户问题
            context_documents: 检索到的相关文档
            system_prompt: 可选的系统提示词
            history: 可选的历史对话
            **kwargs: 其他chat参数

        Returns:
            AI 回答
        """
        # 构建上下文
        context_parts = []
        for i, doc in enumerate(context_documents, 1):
            source = doc.get("metadata", {}).get("source", "未知")
            page = doc.get("metadata", {}).get("page", "")
            page_info = f" (第{page}页)" if page else ""
            context_parts.append(
                f"[文档{i} - 来源: {Path(source).name if source else '未知'}{page_info}]\n"
                f"{doc['content']}"
            )

        context_text = "\n\n".join(context_parts)

        # 默认系统提示词
        if system_prompt is None:
            system_prompt = """你是一个智能知识库助手。你的任务是根据提供的参考文档内容来回答用户的问题。

## 要求：
1. **仅基于参考文档中的信息进行回答**，不要编造文档中没有的内容
2. 如果文档中没有相关信息，请明确告知用户："根据现有资料，我无法回答这个问题"
3. 回答时引用具体的文档来源编号，如 [文档1]、[文档2]
4. 保持回答简洁准确、条理清晰
5. 如果问题与文档无关但属于通用知识，可以适当补充说明，但要明确区分"""

        # 构建用户消息
        user_message = f"""## 参考文档
{context_text}

---
## 用户问题
{query}

---

请根据以上参考文档回答用户的问题。如果文档中有相关信息，请引用来源编号。"""

        # 构建完整消息序列
        messages = [{"role": "system", "content": system_prompt}]

        # 添加历史对话（保留最近 10 轮）
        if history:
            messages.extend(history[-10:])

        messages.append({"role": "user", "content": user_message})

        return self.chat(messages, **kwargs)

    # ==================== 系统状态 ====================

    def test_connection(self) -> Dict[str, Any]:
        """测试 Ollama 连接状态"""
        try:
            # 测试基本连接
            models = self.list_models()

            model_status = {
                "chat_model": self.model,
                "chat_model_installed": self.check_model_exists(self.model),
                "embedding_model": self.embedding_model,
                "embedding_model_installed": self.check_model_exists(self.embedding_model),
                "available_models": [m.get("name") for m in models],
            }

            # 尝试简单对话测试
            test_result = None
            if model_status["chat_model_installed"]:
                try:
                    test_result = self.chat(
                        messages=[{"role": "user", "content": "你好，请用一句话介绍自己"}],
                        max_tokens=100
                    )
                except Exception as e:
                    test_result = f"对话测试失败: {e}"

            return {
                "success": True,
                "message": "Ollama 连接正常",
                "base_url": self.base_url,
                **model_status,
                "test_response": test_result[:200] if test_result and isinstance(test_result, str) else None
            }

        except ConnectionError as e:
            return {
                "success": False,
                "message": str(e),
                "base_url": self.base_url
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"连接出错: {str(e)}",
                "base_url": self.base_url
            }

    def get_model_info(self, model_name: str = None) -> Dict[str, Any]:
        """获取模型详细信息"""
        model_name = model_name or self.model
        payload = {"name": model_name}

        try:
            result = self._request("/api/show", payload)
            return {
                "success": True,
                "model": model_name,
                "info": result
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }


# 便捷函数
def create_client() -> OllamaClient:
    """创建默认配置的 Ollama 客户端"""
    return OllamaClient()


if __name__ == "__main__":
    # 测试代码
    import sys
    from pathlib import Path

    print("\n" + "=" * 50)
    print("🔧 Ollama 客户端测试")
    print("=" * 50 + "\n")

    client = create_client()

    # 测试连接
    print("1️⃣ 测试 Ollama 连接...")
    status = client.test_connection()
    print(f"   状态: {'✅ 成功' if status['success'] else '❌ 失败'}")
    print(f"   消息: {status['message']}")

    if status['success']:
        print(f"\n   对话模型: {status['chat_model']} ({'✅' if status['chat_model_installed'] else '❌ 未安装'})")
        print(f"   嵌入模型: {status['embedding_model']} ({'✅' if status['embedding_model_installed'] else '❌ 未安装'})")

        if status.get('available_models'):
            print(f"\n   已安装的模型:")
            for m in status['available_models']:
                print(f"      • {m}")

        if status.get('test_response'):
            print(f"\n   对话测试回复: {status['test_response']}")

    print("\n" + "=" * 50)
