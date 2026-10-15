import json
from pathlib import Path

# __file__:当前Python文件的路径。
# .resolve():获得绝对路径。
# .parent:获得所在文件夹。
# / "study_records_checked.json":拼接文件名，/是路径拼接操作
DATA_FILE =Path(__file__).resolve().parent / "study_records_checked.json"

def read_study_minutes():
    while True:
        minutes_text = input("你每天准备学习多少分钟（输入 q 取消）：").strip()

        if minutes_text =="":
            print("你还没有填写每日学习时间，请重新输入。")
            continue
        if minutes_text == "q":
            return None

        try:
            minutes = int(minutes_text)
        except ValueError:
            print("请输入整数，例如 30 或 60。")
            continue

        if minutes <= 0:
            print("学习时间必须大于 0 分钟，请重新输入。")
            continue

        return minutes

def minutes_to_hours(minutes):
    hours = minutes / 60

    return hours


#isinstance(records, list)	检查数据是否为列表
#record.get("topic")	获取这个键的值；键不存在时返回 None
#raise ValueError("原因")	主动报告数据有问题，停止当前正常执行流程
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



#with ... as file:	打开文件，并在离开这段代码时自动关闭
#json.load(file)	读取 JSON，转换成 Python 数据
#读取文件 -> 解析 JSON -> 检查数据 -> 返回记录
def load_records():
    try:
        with DATA_FILE.open("r",encoding="utf-8") as file:
            records = json.load(file)
    except FileNotFoundError:
        return []

    validate_records(records)
    return records

#json.dump()：把 Python 数据写成 JSON。
#ensure_ascii=False：让中文直接显示为中文。
#indent=2：用两个空格缩进，方便阅读。
#这里覆盖文件，是因为我们每次保存的是包含历史记录的完整列表。不要改成追加模式 "a"；不断追加完整 JSON 列表会让文件无法正常读取。
def save_records(records):
    with DATA_FILE.open("w",encoding="utf-8") as file:
        json.dump(records,file,ensure_ascii=False,indent=2)

#加载历史记录。
#as error：把捕获的异常保存到变量，便于查看原因。
#SystemExit(1)：结束这个命令行程序，退出码 1 表示异常结束。程序在这里结束，因此不会进入添加记录或保存文件的流程。
try:
    records = load_records()
except json.JSONDecodeError as error:
    print(f"记录文件不是合法JSON："f"第{error.lineno}行，第{error.colno}列。")
    print("请检查记录文件，修复后重新运行。")
    raise SystemExit(1)
except ValueError as error:
    print(f"记录文件内容不符合要求：{error}")
    print("请修复记录文件后重新运行。")
    raise SystemExit(1)


print(f"已加载{len(records)}条历史学习记录。")

print(f"记录文件位置：{DATA_FILE}")

while True:
    topic = input("请输入学习主题（输入 q 结束记录）：").strip()

    if topic == "q":
        break
    if topic == "":
        print("学习主题不能为空。")
        continue
    minutes = read_study_minutes()

    if minutes is None:
        print("已取消本条记录。")
        continue
    record = {
        "topic":topic,
        "minutes":minutes
    }

    # 正常添加后就保存，不需要等输入 q 才保存。
    records.append(record)
    save_records(records)
    print("已添加一条学习记录。")

print()
print(f"当前共保存 {len(records)} 条学习记录。")

total_minutes = 0

for record in records:
    topic = record["topic"]
    minutes = record["minutes"]

    print(f"- {topic}:{minutes}分钟")
    total_minutes += minutes

total_hours = minutes_to_hours(total_minutes)

print(f"累计学习{total_minutes}分钟。")
print(f"累计学习{total_hours:.2f}小时。")