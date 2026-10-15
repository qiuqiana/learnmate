import pytest

from study_tracker.storage import validate_records

def test_accept_valid_records():
    records = [
        {"topic":"Python函数","minutes":90},
        {"topic":"条件判断","minutes":30}
    ]
    validate_records(records)

def test_reject_missing_minutes():
    records = [
        {"topic":"Python函数"}
    ]

    with pytest.raises(ValueError,match="必须包含 minutes 字段"):
        validate_records(records)

def test_reject_minutes_as_text():
    records = [
        {"topic": "Python 函数", "minutes": "60"}
    ]

    with pytest.raises(ValueError, match="minutes 必须是整数"):
        validate_records(records)

def test_reject_zero_minutes():
    records = [
        {"topic": "Python 函数", "minutes": 0}
    ]

    with pytest.raises(ValueError, match="学习分钟数必须大于 0"):
        validate_records(records)

def test_accept_empty_list():
    records = []
    validate_records(records)

def test_reject_blank_topic():
    records = [
        {"topic":"   ","minutes":60}
    ]

    with pytest.raises(ValueError,match="学习主题不能为空。"):
        validate_records(records)
