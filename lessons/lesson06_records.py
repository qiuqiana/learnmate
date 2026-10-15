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

records=[]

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

    records.append(record)
    print("已添加一条学习记录。")

print()
print(f"本次共记录 {len(records)} 条学习记录。")

total_minutes = 0

for record in records:
    topic = record["topic"]
    minutes = record["minutes"]

    print(f"- {topic}:{minutes}分钟")
    total_minutes += minutes

total_hours = minutes_to_hours(total_minutes)

print(f"累计学习{total_minutes}分钟。")
print(f"累计学习{total_hours:.2f}小时。")