"""
RAG 检索质量评测脚本
====================
用你自己已经建立好的 ChromaDB 向量库，评测检索质量（Recall@K / 命中率）。

【怎么用】
1. 确保 Ollama 已启动、嵌入模型已就绪、向量库已建好（跑过 upload）
2. 在 EVAL_SET 里填入你的"问题 + 正确答案"配对
3. 用最小环境运行：
       cd backend
       python eval_rag.py [--top-k 5]

【输出指标】
- 每题：检索到的 Top-K 片段 + 是否命中正确答案
- 总召回率 Recall@K = 命中题数 / 总题数
- 平均相似度（观察整体检索质量）

【怎么定义"命中"】
每题你给 expected 两样之一（至少给一种即可判定）：
  - source_contains: 答案应该来自哪个来源文件，用关键词匹配（如 "chromadb_guide"）
  - keyword_contains: 答案片段里应该包含的关键词（如 "collection"）
二者用 OR 判定 —— 任一命中都算这题召回成功。
"""
import argparse
import sys
from pathlib import Path

# ---------- 让脚本能在 backend 目录下运行 ----------
BACKEND_DIR = Path(__file__).parent
sys.path.insert(0, str(BACKEND_DIR))

from vector_store import VectorStore
from ollama_client import OllamaClient
from config import CHROMA_PERSIST_DIR, get_embed_model


# ============================================================
#  在这里填写你的评测问题集（越接近真实使用场景越有参考价值）
#  source_contains 和 keyword_contains 至少填一个
# ============================================================
EVAL_SET = [
    {
        "question": "如何将文档分块？分块策略是怎样的？",
        "source_contains": "doc",                # 例：来源文件名里含 "doc"
        "keyword_contains": "分块",              # 例：答案片段里应含 "分块"
    },
    {
        "question": "ChromaDB 用什么向量距离？",
        "source_contains": "chroma",
        "keyword_contains": "cosine",
    },
    # ---- 继续往下加，写 15~20 题效果最好 ----
    # {
    #     "question": "你的问题",
    #     "source_contains": "来源文件关键词",
    #     "keyword_contains": "期望出现的片段关键词",
    # },
]


def main():
    parser = argparse.ArgumentParser(description="RAG 检索质量评测")
    parser.add_argument("--top-k", type=int, default=5, help="检索 Top-K（默认 5）")
    parser.add_argument("--verbose", action="store_true", help="显示每个检索到片段的详情")
    args = parser.parse_args()

    top_k = args.top_k
    print("=" * 60)
    print(f"🔍 RAG 检索质量评测  (Top-K = {top_k})")
    print("=" * 60)

    # ---------- 连接 Ollama 和向量库 ----------
    client = OllamaClient()
    embed_model = get_embed_model()
    print(f"📦 嵌入模型: {embed_model}")

    def _guess_collection():
        """尝试从库中猜出 collection 名（knowledge_base 或 knowledge_base_ollama）"""
        import chromadb
        c = chromadb.PersistentClient(path=str(CHROMA_PERSIST_DIR))
        for name in ["knowledge_base", "knowledge_base_ollama"]:
            try:
                col = c.get_collection(name)
                if col.count() > 0:
                    return name
            except Exception:
                continue
        return "knowledge_base"

    collection_name = _guess_collection()
    store = VectorStore(str(CHROMA_PERSIST_DIR), collection_name=collection_name)
    info = store.get_collection_info()
    print(f"🗂  向量库: {info['name']}  (共 {info['document_count']} 个分块)")

    if info["document_count"] == 0:
        print("⚠️  向量库是空的！请先上传文档并建立索引，再来评测。")
        return

    if not EVAL_SET:
        print("⚠️  你还没在 EVAL_SET 里填评测问题，先填几题再跑。")
        return

    print(f"\n📋 评测问题数: {len(EVAL_SET)}\n")

    # ---------- 逐题评测 ----------
    hit_count = 0
    total_similarity = 0.0
    n_sims = 0

    for idx, item in enumerate(EVAL_SET, 1):
        q = item["question"]
        src_kw = item.get("source_contains", "")
        kw_kw = item.get("keyword_contains", "")

        # 问题向量化
        ques_emb = client.embed_single(q)
        results = store.search(ques_emb, top_k=top_k)

        # 判定命中
        hit = False
        top_sim = 0.0
        for r in results:
            sim = r["similarity"]
            top_sim = max(top_sim, sim)
            meta_src = (r["metadata"] or {}).get("source", "")
            content = r["content"]

            src_hit = src_kw and (src_kw.lower() in meta_src.lower())
            kw_hit = kw_kw and (kw_kw.lower() in content.lower())
            if src_hit or kw_hit:
                hit = True

        total_similarity += top_sim
        n_sims += 1

        mark = "✅" if hit else "❌"
        if hit:
            hit_count += 1

        print(f"{mark} [{idx}/{len(EVAL_SET)}] 最高相似度 {top_sim:.3f}")
        print(f"   问: {q}")
        if args.verbose:
            for i, r in enumerate(results, 1):
                meta_src = (r["metadata"] or {}).get("source", "")
                print(f"      #{i}  sim={r['similarity']:.3f}  来源={Path(meta_src).name}")
                print(f"         {r['content'][:80]}...")

    # ---------- 汇总 ----------
    recall = hit_count / len(EVAL_SET)
    avg_sim = total_similarity / n_sims if n_sims else 0

    print("\n" + "=" * 60)
    print(f"📊 评测结果汇总")
    print("=" * 60)
    print(f"✅ 命中数:   {hit_count} / {len(EVAL_SET)}")
    print(f"🎯 Recall@{top_k}: {recall*100:.1f}%")
    print(f"📈 平均最高相似度: {avg_sim:.3f}")
    print("=" * 60)

    if recall >= 0.9:
        print("💪 召回率 >= 90%，检索质量很好！")
    elif recall >= 0.7:
        print("⚠️  召回率 70%~90%，可考虑：调大重叠、换 embedding、或改 Top-K。")
    else:
        print("🛠  召回率 < 70%，建议重点排查：分块参数 / embedding 模型 / 文档本身质量。")
    print()


if __name__ == "__main__":
    main()
