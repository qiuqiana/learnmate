#询问并检查用户输入

def read_study_minutes():
    while True:
        minutes_text = input("本次学习了多少分钟（输入 q 取消）：").strip()

        if minutes_text =="":
            print("你还没有填写本次学习时间，请重新输入。")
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