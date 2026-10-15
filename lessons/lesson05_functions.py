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


minutes = read_study_minutes()


if minutes == None:
    print("已取消学习计划。")
else:
    hours = minutes_to_hours(minutes)
    weekly_minutes = minutes * 7
    weekly_hours = minutes_to_hours(weekly_minutes)

    print(f"你计划每天学习 {minutes} 分钟。")
    print(f"相当于每天学习 {hours:.2f} 小时。")
    print(f"你计划每周学习 {weekly_minutes} 分钟。")
    print(f"相当于每周学习 {weekly_hours:.2f} 小时。")