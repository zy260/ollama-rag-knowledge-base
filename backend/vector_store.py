"""
向量存储模块 - 基于 ChromaDB 的文档向量存储和检索
"""
import os
from typing import List, Optional, Dict, Any
from pathlib import Path

try:
    import chromadb
except ImportError:
    raise ImportError("请安装 chromadb: pip install chromadb")

from document_processor import DocumentChunk


class VectorStore:
    """ChromaDB 向量存储管理器"""

    def __init__(self, persist_dir: str, collection_name: str = "knowledge_base"):
        """
        初始化向量存储

        Args:
            persist_dir: 持久化目录路径
            collection_name: 集合名称
        """
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.collection_name = collection_name

        # 初始化 ChromaDB 客户端（持久化模式）
        self.client = chromadb.PersistentClient(path=str(self.persist_dir))

        # 获取或创建集合
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}
        )

    def add_documents(
        self,
        chunks: List[DocumentChunk],
        embeddings: List[List[float]],
        ids: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """添加文档到向量库"""
        if len(chunks) != len(embeddings):
            raise ValueError("chunks 和 embeddings 数量不匹配")

        n = len(chunks)

        if ids is None:
            ids = [f"doc_{i}_{hash(chunks[i].content) % 10000000}" for i in range(n)]

        documents = [chunk.content for chunk in chunks]
        metadatas = [
            {
                "source": chunk.source,
                "page": chunk.page,
                **chunk.metadata
            }
            for chunk in chunks
        ]

        result = self.collection.add(
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids
        )

        return {
            "success": True,
            "count": n,
            "ids": ids
        }

    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filter_metadata: Optional[Dict] = None
    ) -> List[Dict[str, Any]]:
        """相似度搜索"""
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=filter_metadata,
            include=["documents", "metadatas", "distances"]
        )

        search_results = []
        if results["ids"] and results["ids"][0]:
            for i, doc_id in enumerate(results["ids"][0]):
                search_results.append({
                    "id": doc_id,
                    "content": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i],
                    "distance": results["distances"][0][i],
                    "similarity": 1 - results["distances"][0][i]
                })

        return search_results

    def delete_by_source(self, source: str) -> Dict[str, Any]:
        """根据来源删除文档"""
        results = self.collection.get(
            where={"source": source},
            include=["documents"]
        )

        if results["ids"]:
            self.collection.delete(ids=results["ids"])
            return {"success": True, "deleted_count": len(results["ids"])}
        else:
            return {"success": True, "deleted_count": 0}

    def get_collection_info(self) -> Dict[str, Any]:
        """获取集合信息"""
        count = self.collection.count()
        return {
            "name": self.collection_name,
            "document_count": count,
            "persist_dir": str(self.persist_dir)
        }

    def list_sources(self) -> List[str]:
        """列出所有已索引的文档来源"""
        results = self.collection.get(include=["metadatas"])
        sources = set()
        if results["metadatas"]:
            for meta in results["metadatas"]:
                sources.add(meta.get("source", "unknown"))
        return list(sources)

    def clear_all(self) -> Dict[str, Any]:
        """清空所有文档"""
        self.client.delete_collection(self.collection_name)
        self.collection = self.client.create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"}
        )
        return {"success": True, "message": "已清空所有文档"}
