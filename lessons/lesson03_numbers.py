minute_text = input("你每天准备学习多少分钟：").strip()
if minute_text == "":
    print("你还没有填写每日学习时间。")
else:
    try:
        minutes = int(minute_text)
    except ValueError:
        print("请输入整数，例如30或60。")
    else:
        if minutes <= 0:
            print("学习时间必须大于 0 分钟。")
        else:
            hours = minutes/60
            weekly_minutes = minutes * 7
            weekly_hours = weekly_minutes/60
            print(f"你计划每天学习{minutes}分钟")
            print(f"相当于每天学习{hours:.2f}小时")
            print(f"你计划每周学习{weekly_minutes}分钟")
            print(f"相当于每周学习{weekly_hours:.2f}小时")