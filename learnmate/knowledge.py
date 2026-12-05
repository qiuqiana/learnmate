"""第二十五至二十九课：持久化向量、混合检索、溯源与上下文预算。"""
import hashlib
import re
import threading
from pathlib import Path

import chromadb
import numpy as np
from rank_bm25 import BM25Plus

from ai_app.lesson22_documents import load_text_document
from ai_app.lesson22_pdf import load_pdf_document
from ai_app.lesson23_chunking import split_document
from learnmate.config import MODEL, QUERY_PREFIX, REVISION, ROOT


def tokens(text):
    """保留英文标识符；中文使用字及相邻双字，避免额外分词模型下载。"""
    words = re.findall(r"[a-zA-Z_][a-zA-Z_0-9]*|[\u4e00-\u9fff]+", text.lower())
    output = []
    for word in words:
        if re.fullmatch(r"[\u4e00-\u9fff]+", word):
            output.extend(c for c in word if c not in "的了是在有和我你他它这那吗呢么何如请")
            output.extend(word[i:i + 2] for i in range(len(word) - 1))
        else:
            output.append(word)
    return output


class Embedder:
    def __init__(self, backend="hash"):
        self.backend = backend
        self.lock = threading.Lock()
        self.model = None
        self.dimension = 512 if backend == "bge" else 256
        self.signature = f"{MODEL}@{REVISION}|normalized|{QUERY_PREFIX}" if backend == "bge" else "demo-token-hash-v1-256"

    def encode(self, texts, query=False):
        if self.backend == "bge":
            # 延迟加载，且只访问已有缓存；不在用户不知情时下载模型。
            with self.lock:
                if self.model is None:
                    from sentence_transformers import SentenceTransformer
                    self.model = SentenceTransformer(MODEL, revision=REVISION, device="cpu",
                        cache_folder=str(ROOT / ".model_cache"), local_files_only=True)
                return self.model.encode([QUERY_PREFIX + t if query else t for t in texts],
                    normalize_embeddings=True, convert_to_numpy=True).tolist()
        # 演示用哈希词袋向量不具备 BGE 的语义能力，不能用于宣称真实检索性能。
        vectors = np.zeros((len(texts), self.dimension), dtype=np.float32)
        for row, text in enumerate(texts):
            for token in tokens(text):
                digest = hashlib.sha256(token.encode()).digest()
                vectors[row, int.from_bytes(digest[:4], "little") % self.dimension] += 1
            norm = np.linalg.norm(vectors[row])
            if norm:
                vectors[row] /= norm
        return vectors.tolist()


class Knowledge:
    def __init__(self, path: Path, embedder: Embedder):
        self.embedder = embedder
        self.lock = threading.RLock()
        self.client = chromadb.PersistentClient(path=str(path))
        # 分开命名只是第一道隔离；仍检查完整模型签名，避免同维度模型混用。
        self.collection = self.client.get_or_create_collection(
            "learnmate_" + embedder.backend + "_v1", embedding_function=None,
            metadata={"embedding_signature": embedder.signature},
            configuration={"hnsw": {"space": "cosine"}})
        if self.collection.metadata.get("embedding_signature") != embedder.signature:
            raise ValueError("向量空间配置不一致，请创建新的索引")

    def parse(self, path, source):
        if path.suffix.lower() == ".pdf":
            pages, warnings = load_pdf_document(path, path.parent)
        else:
            pages, warnings = [load_text_document(path, path.parent)], []
        document_id = hashlib.sha256(source.encode()).hexdigest()
        chunks = []
        for page in pages:
            page.update(document_id=document_id, source=source)
            # 320 是初始工程参数，不宣称是评测后的最优值。
            chunks.extend(split_document(page, chunk_size=320, overlap=60))
        if not chunks:
            raise ValueError("没有可索引的正文；扫描 PDF 需要先进行 OCR")
        if len(chunks) > 5000:
            raise ValueError("单份资料片段超过 5000 条，请拆分上传")
        return chunks, warnings

    def replace_document(self, document_id, chunks):
        vectors = self.embedder.encode([c["text"] for c in chunks])
        metadata = []
        for chunk in chunks:
            metadata.append({k: v for k, v in chunk.items()
                             if k not in ("text", "chunk_id") and v is not None})
        with self.lock:
            # 文档在业务库中处于 indexing，检索不会暴露更新中的片段。
            self.collection.delete(where={"document_id": document_id})
            for start in range(0, len(chunks), 128):
                batch = chunks[start:start + 128]
                self.collection.upsert(ids=[c["chunk_id"] for c in batch],
                    documents=[c["text"] for c in batch], embeddings=vectors[start:start + 128],
                    metadatas=metadata[start:start + 128])

    def delete(self, document_id):
        with self.lock:
            self.collection.delete(where={"document_id": document_id})

    def document_count(self, document_id):
        with self.lock:
            return len(self.collection.get(where={"document_id": document_id}, include=[])["ids"])

    def search(self, question, ready_ids, top_k=4, strategy="hybrid", source=None):
        if not ready_ids:
            return []
        where = {"document_id": {"$in": ready_ids}}
        if source:
            where = {"$and": [where, {"source": source}]}
        with self.lock:
            corpus = self.collection.get(where=where, include=["documents", "metadatas"])
            if not corpus["ids"]:
                return []
            rows = {identifier: {"chunk_id": identifier, "text": text, **meta}
                    for identifier, text, meta in zip(corpus["ids"], corpus["documents"], corpus["metadatas"])}
            vector_rank = []
            if strategy in ("vector", "hybrid"):
                result = self.collection.query(query_embeddings=self.embedder.encode([question], query=True),
                    where=where, n_results=min(len(rows), max(top_k * 3, 10)),
                    include=["distances"])
                for identifier, distance in zip(result["ids"][0], result["distances"][0]):
                    similarity = 1 - distance
                    # 演示与真实模型使用独立的初始阈值；后续需在开发集校准。
                    if similarity >= (0.12 if self.embedder.backend == "hash" else 0.35):
                        vector_rank.append(identifier)
                        rows[identifier]["cosine_similarity"] = similarity
            keyword_rank = []
            if strategy in ("keyword", "hybrid"):
                identifiers = list(rows)
                documents = [tokens(rows[i]["text"]) for i in identifiers]
                query_tokens = tokens(question)
                bm25 = BM25Plus(documents)
                scores = bm25.get_scores(query_tokens)
                for index in np.argsort(-scores, kind="stable"):
                    if set(query_tokens).intersection(documents[index]):
                        identifier = identifiers[int(index)]
                        keyword_rank.append(identifier)
                        rows[identifier]["bm25_score"] = float(scores[index])
                keyword_rank = keyword_rank[:max(top_k * 3, 10)]
        if strategy == "vector":
            ranked = vector_rank
        elif strategy == "keyword":
            ranked = keyword_rank
        else:
            # RRF 按排名融合，不能直接相加 BM25 与余弦的原始分数。
            fused = {}
            for ranking in (vector_rank, keyword_rank):
                for rank, identifier in enumerate(ranking, 1):
                    fused[identifier] = fused.get(identifier, 0) + 1 / (60 + rank)
            ranked = sorted(fused, key=lambda i: (-fused[i], i))
            for identifier, score in fused.items():
                rows[identifier]["rrf_score"] = score
        # 不把不同来源的相同正文混为一条；相同来源的重复片段则去重。
        seen, output = set(), []
        for identifier in ranked:
            row = rows[identifier]
            key = (row["source"], row.get("page_number"), row["text"])
            if key not in seen:
                output.append(row)
                seen.add(key)
            if len(output) == top_k:
                break
        return output


def make_context(hits, budget):
    """按实际送入模型的片段构建引用；字符预算不冒充 Token 数量。"""
    blocks, citations = [], []
    remaining = budget
    for hit in hits:
        label = f"S{len(citations) + 1}"
        header = f"[{label}] 来源：{hit['source']}；页码：{hit.get('page_number', '不适用')}\n"
        text = hit["text"][:max(0, remaining - len(header) - 2)]
        if not text.strip():
            break
        block = header + text
        remaining -= len(block) + 2
        blocks.append(block)
        citations.append({"label": label, **hit, "text": text})
    return "\n\n".join(blocks), citations
