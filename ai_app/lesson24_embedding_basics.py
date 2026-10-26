from pathlib import Path

import  numpy as np
from sentence_transformers import SentenceTransformer

MODEL_NAME = "BAAI/bge-small-zh-v1.5"
MODEL_REVISION = "7999e1d3359715c523056ef9478215996d62a620"  #MODEL_REVISION 固定模型仓库的具体修订版本，作用类似 Git 提交编号，便于复现。
QUERY_PREFIX = "为这个句子生成表示以用于检索相关文章："

def main():
    project_directory = Path(__file__).resolve().parent.parent
    cache_directory = project_directory / ".model_cache"

    print("正在加载向量模型，首次运行需要下载文件......")

    model = SentenceTransformer(
        MODEL_NAME,
        revision=MODEL_REVISION,
        device="cpu",
        cache_folder=str(cache_directory)
    )

    passages = [
        "return 可以结束函数，并将结果返回给调用方。",
        "字典的键必须可哈希，列表不能直接作为字典键。",
        "PDF 文字提取应保留来源文件与页码。",
        "raise 可以主动抛出异常，让调用方决定如何处理。"
    ]

    #question = "怎样把函数计算得到的结果交给调用它的代码？"
    question = "如何在 Python 中主动报告一个错误？"

    #将三段文字转换为三条向量。每条有512个数，因此形状应为：(3, 512);单个问题的形状应为：(512,)
    #512是模型输出的维度，和文字有多少个字符不是一回事，也不需要给每一维强行解释一个含义。
    #normalize_embeddings=True将向量的数值长度归一化为1，不是把文字长度变成一样。
    passage_vectors = model.encode(passages,normalize_embeddings=True)

    query_vector = model.encode(QUERY_PREFIX + question,normalize_embeddings=True)

    print("\n模型：",MODEL_NAME)
    print("文本向量形状：",passage_vectors.shape)
    print("问题向量形状：",query_vector.shape)

    vector_lengths = np.linalg.norm(passage_vectors,axis = 1)

    print("各文本向量的长度：",np.round(vector_lengths,6))
    print("第一条向量的前5个数：",passage_vectors[0][:5])

    #计算向量点积
    #双方归一化后，点积对应余弦相似度，用来给候选文本排序
    scores = passage_vectors @ query_vector

    print("\n问题：",question)

    for passage,score in zip(passages,scores):
        print(f"相似度：{float(score):.4f}")
        print("文本：", passage)

    best_index = int(scores.argmax())

    print("\n当前最相关文本：",passages[best_index])


    #本模型官方建议：短问题用于检索长资料时，为问题添加检索指令，资料正文不添加。因此代码只给问题加了 QUERY_PREFIX

if __name__ == "__main__":
    main()