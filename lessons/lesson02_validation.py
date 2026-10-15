name = input("请输入你的称呼：").strip()

if name == "":
    name = "同学"

goal = input("你希望AI助手帮助你做什么：").strip()

if goal == "":
    print(f"{name},你还没有填写项目目标。")
else:
    print(f"你好{name}!")
    print(f"你的项目目标是：{goal}")

study_minutes = input("你每天学习多少分钟：").strip()
if study_minutes =="":
    print(f"{name},你还没有填写每日学习时间。")
else:
    print(f"你计划每天学习{study_minutes}分钟")