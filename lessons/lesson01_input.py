import sys

print("当前Python版本：",sys.version.split()[0])
print("当前解释器路径：",sys.executable)

name = input("请输入你的称呼：")
goal = input("你希望AI助手帮助你做什么：")
study_minutes = input("你准备每天学习多少分钟：")

print()
print(f"你好,{name}!")
print(f"你的项目目标是：{goal}")
print(f"你计划每天学习{study_minutes}分钟")