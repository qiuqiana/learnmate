#校验记录、读取文件、保存文件

import json
from pathlib import Path


DATA_FILE = Path(__file__).resolve().parent / "study_records.json"

def validate_records(records):
    if not isinstance(records,list):
        raise ValueError("记录文件的最外层必须是列表。")
    for record in records:
        if not isinstance(record,dict):
            raise ValueError("每条学习记录必须是字典")

        topic = record.get("topic")
        minutes = record.get("minutes")

        if "topic" not in record:
            raise ValueError("每条记录必须包含 topic 字段。")
        if "minutes" not in record:
            raise ValueError("每条记录必须包含 minutes 字段。")

        if not isinstance(topic,str):
            raise ValueError("每条记录的 topic 必须是字符串。")
        if type(minutes) is not int:#为了只接受整数，Python 的布尔值也能通过 isinstance(value, int) 检查
            raise ValueError("每条记录的 minutes 必须是整数。")

        if topic.strip() == "":
            raise ValueError("每条记录的学习主题不能为空。")
        if minutes <= 0:
            raise ValueError("每条记录的学习分钟数必须大于 0。")


def load_records():
    try:
        with DATA_FILE.open("r",encoding="utf-8") as file:
            records = json.load(file)
    except FileNotFoundError:
        return []

    validate_records(records)
    return records


def save_records(records):
    with DATA_FILE.open("w",encoding="utf-8") as file:
        json.dump(records,file,ensure_ascii=False,indent=2)

