import json
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

from ai_app.lesson24_embedding_basics import (MODEL_NAME,MODEL_REVISION,QUERY_PREFIX)

def validate_embeddings(chunks,vectors):
    if not chunks:
        raise ValueError("没有可处理的片段。")

    #不是2维或者向量数量与送进去的片段数量不一致（送进去多少chunks就应该吐出来多少向量）
    if vectors.ndim != 2 or vectors.shape[0] != len(chunks):
        raise ValueError("片段数量与向量行数不一致。")

    chunk_ids = [chunk["chunk_id"] for chunk in chunks]

    #集合（set）去重，会在底层将重复的元素去掉，eg：set([1,2,1,3]) --> {1,2,3}
    if len(set(chunk_ids)) !=len(chunk_ids):
        raise ValueError("存在重复的chunk_id。")
    #检查 vectors 中是不是有“非有限数”（比如无穷大、或者不是一个数字）。np.isfinite(x)返回布尔数组。
    # .all()：检查这个布尔数组是不是全是 True
    if not np.isfinite(vectors).all():
        raise ValueError("向量包含NaN或无穷大。")

    #计算向量长度的标准写法
    #np.linalg.norm：NumPy 中专门计算“范数（Norm）”的函数。
    #vectors：这是一个二维矩阵（二维数组）。
    #在二维数组中，axis=0 代表列（上下方向），axis=1 代表行（左右方向）
    #axis=1 意味着：跨越列的方向，把每一行（每一个向量）内部的元素拿来计算。
    lengths = np.linalg.norm(vectors,axis=1)

    #np.allclose(A, B, atol=...)：NumPy 提供的“近似相等”判断函数
    #atol=1e-5：绝对误差容忍度，±0.00001 之间
    if not np.allclose(lengths,1.0,atol=1e-5):
        raise ValueError("向量没有正确归一化。")

def main():
    #Path(__file__).resolve()：获取当前 Python 文件的绝对路径。
    #.parent.parent：取当前文件所在目录的上一级目录，也就是项目根目录。
    project_directory = Path(__file__).resolve().parent.parent
    #processed_directory：项目根目录下的 data/processed 目录，用于存放处理后的数据。
    processed_directory = project_directory / "data" / "processed"

    #输入文件路径，即 data/processed/lesson23_chunks_80_20.json。
    input_file = ( processed_directory / "lesson23_chunks_80_20.json")

    with input_file.open("r",encoding="utf-8") as file:
        #把 JSON 文件内容读成 Python 字典，赋给 chunk_data
        chunk_data = json.load(file)

    #取出所有文本片段列表。JSON文本分块结果见lesson23_chunks_80_20.json
    chunks = chunk_data["chunks"]

    if not chunks:  #如果列表为空
        print("没有可处理的片段。")
        return

    texts = []  #只存放每个片段的正文文本的列表

    for chunk in chunks:
        text = chunk["text"]  #取出该片段的 text 字段。

        #如果 text 不是字符串或者去掉首尾空白后为空字符串，报错。
        if not isinstance(text,str) or text.strip() == "":
            raise ValueError("片段正文必须是非空字符串。")

        texts.append(text)
        #最终 texts 是一个纯文本列表，顺序与 chunks 一致。

    #加载 SentenceTransformer 模型
    model = SentenceTransformer(
        MODEL_NAME,  #模型名称，代码外部定义的常量
        revision=MODEL_REVISION,  #指定模型版本/修订号，也是外部常量
        device="cpu",  #强制在 CPU 上运行
        cache_folder=str(project_directory / ".model_cache")  #模型缓存目录设为，避免下载到默认缓存位置
    )

    print(f"正在为{len(chunks)}个片段生成向量......")

    #vectors：形状大致为 (片段数量, 向量维度) 的二维数组
    vectors = model.encode(
        texts,  #把 texts 中每个文本编码成向量
        normalize_embeddings=True,  #对向量做归一化，使其长度为 1，方便后续用点积/余弦相似度检索
        convert_to_numpy=True,  #返回 NumPy 数组，而不是 PyTorch 张量等
        show_progress_bar=True  #显示进度条
    )

    #确保向量数组类型是 float32，节省空间并统一精度。
    vectors = np.asarray(vectors,dtype=np.float32)

    #调用校验函数。
    validate_embeddings(chunks, vectors)

    records = []

    for index in range(len(chunks)):
        record = chunks[index].copy()  #复制原 chunk 字典，避免直接修改输入片段。
        record["vector_index"] = index   #给记录增加向量索引，表示它是第几个片段。
        #因为 JSON 不能直接保存 NumPy 数组，所以必须 .tolist()将 NumPy 向量转成普通列表，才能写入 JSON.
        record["embedding"] = vectors[index].tolist()  #把该片段的 NumPy 向量转成普通 Python 列表，存入 embedding 字段。
        records.append(record)
        #最终每条记录既保留原 chunk 的字段，又多了vector_index、embedding

    #构造输出 JSON 的整体结构
    output = {
        #记录向量生成配置。
        "embedding_config": {
            "model_name": MODEL_NAME,
            "model_revision": MODEL_REVISION,
            "dimension": int(vectors.shape[1]), #向量维度，即 vectors.shape[1]。
            "normalize_embeddings": True,  #说明向量已归一化。
            "query_prefix": QUERY_PREFIX,  #查询时使用的前缀，来自外部常量 QUERY_PREFIX。
            "passage_prefix": ""  #文档片段前缀，这里为空字符串。
        },
        #记录分块配置。
        "chunking_config": {
            "chunk_size": chunk_data["chunk_size"], #分块大小。
            "overlap": chunk_data["overlap"]  #分块重叠大小
        },
        "records": records
    }

    #输出文件路径。
    output_file = (processed_directory / "lesson24_embedded_chunks.json")

    with output_file.open("w",encoding = "utf-8") as file:
        #ensure_ascii=False：保留中文，不转成 \uXXXX
        #indent=2：格式化缩进 2 个空格
        json.dump(output,file,ensure_ascii=False,indent=2)  #把 output 字典写成 JSON

    #从磁盘重新读取，验证保存后的数据
    with output_file.open("r",encoding="utf-8") as file:
        stored = json.load(file)
    #提取保存后的向量并再次校验向量数组类型。
    loaded_records = stored["records"]
    loaded_vectors = np.asarray(
        [record["embedding"] for record in loaded_records],
        dtype=np.float32
    )
    #验证从磁盘读出的记录和向量是否合法。
    validate_embeddings(loaded_records,loaded_vectors)

    #比较保存前内存中的 vectors 和保存后重新读取的 loaded_vectors 是否近似相等
    if not np.allclose(loaded_vectors,vectors,atol=1e-6):
        raise ValueError("保存后的向量数据不一致。")

    question = "函数没有显式返回时返回什么？"

    query_vector = model.encode(
        stored["embedding_config"]["query_prefix"] + question,
        normalize_embeddings=True,
        convert_to_numpy=True
    )
    #loaded_vectors 形状是 (N, D)，query_vector 形状是 (D,)，矩阵乘向量得到 (N,)，每个元素就是该片段与问题的相似度
    scores = loaded_vectors @ query_vector
    #取相似度最高的下标，再通过 loaded_records[best_index] 拿到对应记录。
    best_index = int(scores.argmax())
    best_record = loaded_records[best_index]
    best_score = float(scores[best_index])

    print("\n===== 检索结果 =====")
    print(f"问题：{question}")
    print(f"相似度：{best_score:.4f}")
    print(f"chunk_id：{best_record.get('chunk_id')}")
    print(f"来源文件：{best_record.get('source')}")
    print(f"页码：{best_record['page_number']}")
    print(f"片段正文：{best_record.get('text')}")

    print("\n片段数量：", len(loaded_records))
    print("向量形状：", loaded_vectors.shape)
    print("向量维度：", stored["embedding_config"]["dimension"])
    print("保存并读回校验通过。")
    print("第一行对应片段：", loaded_records[0]["chunk_id"])
    print("第一行来源：", loaded_records[0]["source"])
    print("结果文件：", output_file)


if __name__ == "__main__":
    main()