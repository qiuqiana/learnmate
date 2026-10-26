import hashlib
import json
from pathlib import Path

CHUNK_SIZE = 80
OVERLAP = 20

def split_document(document,chunk_size = 80,overlap = 20):
    if chunk_size <= 0:
        raise ValueError("chunk_size必须大于0。")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap必须满足0<=overlap<chunk_size。")

    text = document["text"]

    if text.strip() == "":
        return []
    chunks = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size,len(text))
        chunk_text = text[start:end]

        if chunk_text.strip() !="":
            identity = (
                f"{document['document_id']}|"
                f"{document['content_hash']}|"
                f"{document['page_number']}|"
                f"{start}|{end}|{chunk_size}|{overlap}"
            )

            chunk_id = hashlib.sha256(identity.encode("utf-8")).hexdigest()
            #document_id 标识来源文件，一份文件可以产生多个片段。
            #chunk_id 标识具体片段，综合考虑正文版本、页码、位置和切分参数。
            chunks.append(
                {
                    "chunk_id":chunk_id,
                    "document_id":document["document_id"],
                    "source":document["source"],
                    "file_type":document["file_type"],
                    "page_number": document["page_number"],
                    "source_content_hash": document["content_hash"],
                    "chunk_index": len(chunks) + 1,
                    "start_char": start,
                    "end_char": end,
                    "text": chunk_text
                }
            )

            if end == len(text):  #表示已经覆盖到正文末尾，避免继续生成重复的小尾段
                break

            #让下一段从上一段结束位置之前开始，形成重叠
            start = end -overlap

    return chunks

def main():
    project_directory = Path(__file__).resolve().parent.parent
    processed_directory = project_directory / "data" / "processed"

    input_file = (processed_directory / "lesson22_documents_with_pdf.json")

    try:
        with input_file.open("r",encoding="utf-8") as file:
            source_data = json.load(file)

        documents = source_data["documents"]
        source_errors = source_data["errors"]
        source_warnings = source_data["warnings"]

        chunks = []

        for document in documents:
            document_chunks = split_document(document,chunk_size = CHUNK_SIZE,overlap = OVERLAP)
            chunks.extend(document_chunks)

    except (OSError,ValueError,TypeError,KeyError) as error:
        print("读取或切分失败：",error)
        return

    output_file = processed_directory / (f"lesson23_chunks_{CHUNK_SIZE}_{OVERLAP}.json")

    with output_file.open("w",encoding="utf-8") as file:
        json.dump(
            {
                "chunk_size": CHUNK_SIZE,
                "overlap": OVERLAP,
                "source_record_count": len(documents),
                "chunks": chunks,
                "source_errors": source_errors,
                "source_warnings": source_warnings
            },
            file,
            ensure_ascii=False,
            indent=2
        )

    print(f"输入正文记录：{len(documents)} 条")
    print(f"输出片段：{len(chunks)} 条")

    for chunk in chunks:
        print(
            f"- {chunk['source']} | "
            f"页码：{chunk['page_number']} | "
            f"片段：{chunk['chunk_index']} | "
            f"位置：[{chunk['start_char']}, "
            f"{chunk['end_char']}) | "
            f"{len(chunk['text'])} 个字符"
        )

    print("结果文件：",output_file)

if __name__ == "__main__":
    main()
