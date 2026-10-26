import hashlib
import json
from pathlib import Path

def load_text_document(file_path,source_directory):
    #获得相对路径，并统一使用 / 分隔，
    relative_path = file_path.relative_to(source_directory).as_posix()

    #可以读取普通 UTF-8 文本，也能处理开头带 UTF-8 BOM 的文本
    text = file_path.read_text(encoding = "utf-8-sig")
    text = text.replace("\r\n","\n").replace("\r","\n")

    if text.strip() == "":
        raise ValueError("文件没有有效正文。")

    document_id = hashlib.sha256(relative_path.encode("utf-8")).hexdigest()

    content_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()

    return {
        "document_id":document_id,
        "source":relative_path,
        "file_type":file_path.suffix.lower().lstrip("."),
        "page_number":None,
        "text":text,
        "content_hash":content_hash
    }

def load_text_documents(source_directory):
    if not source_directory.is_dir():
        raise FileNotFoundError(f"资料目录不存在：{source_directory}")

    documents = []
    errors = []
    for file_path in sorted(source_directory.rglob("*")):  #递归查找目录里的内容，包含子文件夹中的文件。sorted() 让处理顺序相对稳定。
        if not file_path.is_file():
            continue
        if file_path.suffix.lower() not in (".txt",".md"):
            continue

        try:
            document = load_text_document(file_path,source_directory)
            documents.append(document)
        except(OSError,UnicodeError,ValueError) as error:
            errors.append(
                {
                    "source":file_path.relative_to(source_directory).as_posix(),
                    "error":f"{type(error).__name__}:{error}"
                }
            )
    return documents,errors

def main():
    project_directory = Path(__file__).resolve().parent.parent
    source_directory = project_directory / "examples" / "documents"

    try:
        documents,errors = load_text_documents(source_directory)
    except OSError as error:
        print("读取失败：",error)
        return

    output_directory = project_directory / "data" / "processed"
    output_directory.mkdir(parents=True,exist_ok=True)

    output_file = output_directory / "lesson22_documents.json"

    with output_file.open("w",encoding="utf-8") as file:

        json .dump(
            {
                "documents":documents,
                "errors":errors
            },
            file,
            ensure_ascii=False,
            indent=2
        )
    print(f"成功读取：{len(documents)}份资料")
    print(f"读取失败：{len(errors)}份资料")

    for document in documents:
        print(
            f"- {document['source']} | "
            f"{document['file_type']} | "
            f"{len(document['text'])} 个字符"
        )

    for error in errors:
        print(f"失败文件：{error['source']}")
        print("原因：", error["error"])

    print("结果文件：",output_file)


if __name__ == "__main__":
    main()