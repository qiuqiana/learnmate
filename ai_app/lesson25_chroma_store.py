import argparse  #Python 标准库，用来读取运行命令中的参数。
import hashlib
import json
from pathlib import Path  #用来处理文件和文件夹路径。

import chromadb  #向量数据库库
import numpy as np   #用来处理向量数组

from ai_app.lesson24_embed_chunks import validate_embeddings

PROJECT_DIRECTORY = Path(__file__).resolve().parent.parent

INPUT_FILE = (PROJECT_DIRECTORY / "data" / "processed" / "lesson24_embedded_chunks.json")

CHROMA_DIRECTORY = PROJECT_DIRECTORY / "data" / "chroma"  #Chroma 保存本地数据的文件夹。

COLLECTION_NAME = "learnmate_lesson25_v1"  #集合名称

def build_metadata(record):
    # 正文和向量会分别保存到 documents、embeddings。
    #通常围绕 “溯源、过滤、排序、去重” 这四大目标来设计字段。
    # metadata 这里只保存辅助信息，便于追溯来源和筛选记录。
    metadata = {
        "document_id":record["document_id"],
        "source": record["source"],
        "file_type": record["file_type"],
        "source_content_hash": record["source_content_hash"],
        "chunk_index": record["chunk_index"],
        "start_char": record["start_char"],
        "end_char": record["end_char"]
    }
    # TXT、Markdown 没有页码，因此不写入这个字段。
    if record["page_number"] is not None:
        metadata["page_number"] = record["page_number"]

    return metadata

def import_records(client):
    # 同时保留原始字节，用来计算本次输入文件的指纹。
    raw_data = INPUT_FILE.read_bytes()  #把文件按原始字节读取到内存。

    # json.load(file) 直接从文件对象读取。
    # json.loads(text) 解析已经拿到的字符串。
    data = json.loads(raw_data.decode("utf-8"))  #把 JSON 字符串转换成 Python 数据

    records = data["records"]

    vectors = np.asarray([record["embedding"] for record in records],dtype=np.float32)

    # 复用导入的检查:否有片段、行数是否匹配、ID 是否重复、是否有 NaN/无穷大、向量是否归一化。
    validate_embeddings(records,vectors)

    # 读取生成向量时保存的维度信息。
    dimension = data["embedding_config"]["dimension"]

    if vectors.shape[1] != dimension:
        raise ValueError("实际向量维度与配置记录不一致。")

    expected_metadata = {
        "embedding_config": json.dumps(data["embedding_config"], ensure_ascii=False, sort_keys=True),
        "chunking_config": json.dumps(data["chunking_config"], sort_keys=True),
        "distance_metric": "cosine",
        "snapshot_sha256": hashlib.sha256(raw_data).hexdigest(),
    }
    collection = client.get_or_create_collection(
        name=COLLECTION_NAME, embedding_function=None, metadata=expected_metadata,
        configuration={"hnsw": {"space": "cosine"}},
    )
    # 已存在集合的 metadata 不会因为再次传参而自动变更，必须主动核对。
    for key, value in expected_metadata.items():
        if (collection.metadata or {}).get(key) != value:
            raise ValueError(f"集合的 {key} 与本次输入不一致，停止导入。")
    before = collection.count()
    collection.upsert(ids=[r["chunk_id"] for r in records],
                      documents=[r["text"] for r in records], embeddings=vectors.tolist(),
                      metadatas=[build_metadata(r) for r in records])
    print(f"导入前记录数：{before}；导入后：{collection.count()}")
    return collection


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-only", action="store_true", help="只读已有数据，验证重启后持久化")
    args = parser.parse_args()
    client = chromadb.PersistentClient(path=str(CHROMA_DIRECTORY))
    collection = (client.get_collection(COLLECTION_NAME, embedding_function=None)
                  if args.check_only else import_records(client))
    print("集合名称：", collection.name)
    print("当前记录数：", collection.count())
    result = collection.get(where={"file_type": "pdf"}, include=["documents", "metadatas"])
    print("PDF 片段数：", len(result["ids"]))
    for text, metadata in zip(result["documents"], result["metadatas"]):
        print(metadata["source"], "页码：", metadata.get("page_number", "不适用"), text)


if __name__ == "__main__":
    main()


