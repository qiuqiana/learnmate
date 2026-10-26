import hashlib
import json
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from ai_app.lesson22_documents import load_text_documents

def load_pdf_document(file_path,source_directory):
    source = file_path.relative_to(source_directory).as_posix()

    document_id = hashlib.sha256(source.encode("utf-8")).hexdigest()

    documents = []
    warnings = []

    with file_path.open("rb") as file:
        reader = PdfReader(file)

        if reader.is_encrypted:
            raise ValueError("本课程暂不处理加密PDF。")
        if len(reader.pages) == 0:
            raise ValueError("PDF没有页面。")

        for page_number,page in enumerate(reader.pages,start=1):  #同时取得页码和页面对象，并从第1页开始编号
            text = page.extract_text() or ""
            text = text.replace("\r\n","\n").replace("\r","\n")

            if text.strip() == "":
                warnings.append(
                    {
                        "source":source,
                        "page_number":page_number,
                        "warning":(
                            "未提取到文本，"
                            "可能是空白页、扫描页或编码问题。"
                        )
                    }
                )
                continue

            content_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()

            documents.append(
                {
                    "document_id":document_id,
                    "source": source,
                    "file_type": "pdf",
                    "page_number": page_number,
                    "text": text,
                    "content_hash": content_hash
                }
            )

        return documents,warnings

def main():
    project_directory = Path(__file__).resolve().parent.parent
    source_directory = project_directory / "examples" / "documents"

    try:
        documents,errors = load_text_documents(source_directory)
    except OSError as error:
        print("读取失败：",error)
        return

    warnings = []

    for file_path in sorted(source_directory.rglob("*")):
        if not file_path.is_file():
            continue

        if file_path.suffix.lower() != ".pdf":
            continue

        try:
            # 1. 调用函数解析单个 PDF 文件
            pdf_documents,pdf_warnings = load_pdf_document(file_path,source_directory)
            # 2. 将解析出的文档列表“打碎”追加到总文档列表中,若使用append(pdf_documents)，加入的就会是一个嵌套列表。
            documents.extend(pdf_documents)
            # 3. 将解析产生的警告列表“打碎”追加到总警告列表中
            warnings.extend(pdf_warnings)
        except(OSError,ValueError,PyPdfError) as error:
            errors.append(
                {
                    "source":file_path.relative_to(source_directory).as_posix(),
                    "error":f"{type(error).__name__}:{error}"
                }
            )
        # 所有 PDF 处理完毕后，再统一保存和打印
        output_directory = project_directory / "data" / "processed"
        output_directory.mkdir(parents=True,exist_ok=True)

        output_file = (output_directory / "lesson22_documents_with_pdf.json")

        with output_file.open("w",encoding="utf-8") as file:
            json.dump(
                {
                    "documents":documents,
                    "errors":errors,
                    "warnings":warnings
                },
                file,
                ensure_ascii= False,
                indent=2
            )

        print(f"正文记录：{len(documents)} 条")
        print(f"失败文件：{len(errors)} 个")
        print(f"页面警告：{len(warnings)} 条")

        for document in documents:
            print(
                f"- {document['source']} | "
                f"页码：{document['page_number']} | "
                f"{len(document['text'])} 个字符"
            )

            if document['file_type'] == "pdf":
                print("正文预览：",document["text"][:40])

        for error in errors:
            print("失败文件：", error["source"])
            print("原因：", error["error"])

        for warning in warnings:
            print(
                f"页面警告：{warning['source']} "
                f"第 {warning['page_number']} 页"
            )
            print("原因：", warning["warning"])

        print("结果文件：", output_file)

if __name__ == "__main__":
    main()