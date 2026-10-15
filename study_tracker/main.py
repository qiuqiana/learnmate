import json

from input_utils import read_study_minutes
from storage import DATA_FILE, load_records, save_records

def minutes_to_hours(minutes):
    return minutes / 60

def main():
    try:
        records = load_records()
    except json.JSONDecodeError as error:
        print(f"记录文件不是合法 JSON："f"第 {error.lineno} 行，第 {error.colno} 列。")
        print("请检查记录文件，修复后重新运行。")
        raise SystemExit(1)
    except ValueError as error:
        print(f"记录文件内容不符合要求：{error}")
        print("请修复记录文件后重新运行。")
        raise SystemExit(1)

    print(f"已加载 {len(records)} 条历史学习记录。")
    print(f"记录文件位置：{DATA_FILE}")

    while True:
        topic = input("请输入学习主题（输入 q 结束记录）：").strip()

        if topic == "q":
            break
        if topic == "":
            print("学习主题不能为空")
            continue

        minutes = read_study_minutes()

        if minutes is None:
            print("已取消本条记录。")
            continue

        record = {
            "topic":topic,
            "minutes":minutes
        }

        records .append(record)
        save_records(records)
        print("已添加并保存一条学习记录。")

    print()
    print(f"当前共保存 {len(records)} 条学习记录。")

    total_minutes = 0

    for record in records:
        print(f"-{record['topic']}:{record['minutes']}分钟")
        total_minutes += record['minutes']

    total_hours = minutes_to_hours(total_minutes)
    print(f"累计学习 {total_minutes} 分钟。")
    print(f"累计学习 {total_hours:.2f} 小时。")


if __name__ == "__main__":
    main()
