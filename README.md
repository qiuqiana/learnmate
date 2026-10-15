#Python学习与AI应用开发实践

##当前内容

- lessons: Python基础练习。
- study_tracker: 学习记录管理工具

##学习记录工具

支持学习记录录入、时长统计、JSON文件保存和数据校验

##运行方式

在项目根目录执行： python study_tracker/main.py

首次运行时，如果记录文件不存在，程序从空列表开始。
添加记录后，程序会自动创建记录文件。

##数据文件说明

个人学习记录不加入Git版本管理。
需要保留这些记录时，应单独备份JSON文件。

##开发环境

使用 python 3.13。

创建虚拟环境：

```powershell
py -3.13 -m venv .venv313
```
安装依赖：

```powershell
.\.venv313\Scripts\python.exe -m pip install -r requirements.txt
```

运行学习记录工具：

```powershell
.\.venv313\Scripts\python.exe study_tracker/main.py
```