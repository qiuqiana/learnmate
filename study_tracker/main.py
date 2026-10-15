import json
import logging
import os
from pathlib import Path

from input_utils import read_study_minutes
from storage import DATA_FILE, load_records, save_records

logger = logging.getLogger(__name__)

def setup_logging():
    level_name = os.getenv("STUDY_LOG_LEVEL","INFO").strip().upper()

    levels = {
        "DEBUG":logging.DEBUG,
        "INFO":logging.INFO,
        "WARNING":logging.WARNING,
        "ERROR":logging.ERROR,
        "CRITICAL":logging.CRITICAL
    }

    if level_name not in levels:
        print("STUDY_LOG_LEVEL 配置无效，请使用标准日志级别。")
        raise SystemExit(1)

    log_directory = Path(__file__).resolve().parent / "logs"
    log_directory.mkdir(parents=True,exist_ok=True)

    log_file = log_directory / "study_tracker.log"

    logging.basicConfig(
        level = levels[level_name],
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers = [
            logging.StreamHandler(),
            logging.FileHandler(
                log_file,
                mode="a",
                encoding="utf-8"
            )
        ]
    )


def minutes_to_hours(minutes):
    return minutes / 60

def main():
    setup_logging()
    logger.info("学习记录工具启动")
    logger.debug("数据文件路径：%s",DATA_FILE)


    try:
        records = load_records()
    except json.JSONDecodeError as error:
        logger.error("记录文件 JSON 解析失败：%s", error)
        print(f"记录文件不是合法 JSON："f"第 {error.lineno} 行，第 {error.colno} 列。")
        print("请检查记录文件，修复后重新运行。")
        raise SystemExit(1)
    except ValueError as error:
        logger.error("记录数据校验失败：%s", error)
        print(f"记录文件内容不符合要求：{error}")
        print("请修复记录文件后重新运行。")
        raise SystemExit(1)

    logger.info("已加载 %s 条历史记录",len(records))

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

        logger.info("记录保存成功，当前共 %s 条记录",len(records))

    print()
    print(f"当前共保存 {len(records)} 条学习记录。")

    total_minutes = 0

    for record in records:
        print(f"-{record['topic']}:{record['minutes']}分钟")
        total_minutes += record['minutes']

    total_hours = minutes_to_hours(total_minutes)
    print(f"累计学习 {total_minutes} 分钟。")
    print(f"累计学习 {total_hours:.2f} 小时。")

    logger.info("学习记录工具正常结束")


if __name__ == "__main__":
    main()
