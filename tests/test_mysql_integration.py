"""仅在明确配置专用 *_test MySQL 库时运行，绝不清空或创建生产数据库。"""
import os
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy.engine import make_url

from learnmate.storage import MySQLStore
from learnmate.config import Settings
from learnmate.service import Service


@pytest.mark.mysql
def test_mysql_commit_rollback_and_action_lock():
    url = os.getenv("LEARNMATE_TEST_DATABASE_URL", "")
    if not url:
        pytest.skip("未配置专用 MySQL 测试库 LEARNMATE_TEST_DATABASE_URL")
    if not (make_url(url).database or "").endswith("_test"):
        pytest.fail("集成测试只允许数据库名以 _test 结尾")
    store = MySQLStore(url)
    identifier = "test-" + str(uuid4())
    item = {"id": identifier, "topic": "isolated test", "minutes": 30,
            "created_at": "2026-11-30T00:00:00+00:00"}
    try:
        store.put("records", item)
        assert store.get("records", identifier)["minutes"] == 30
        with pytest.raises(RuntimeError), store.transaction() as tx:
            tx.put("records", {**item, "minutes": 60})
            raise RuntimeError("rollback")
        assert store.get("records", identifier)["minutes"] == 30
    finally:
        store.delete("records", identifier)
        store.close()


@pytest.mark.mysql
def test_mysql_concurrent_confirmation_is_atomic(tmp_path):
    url = os.getenv("LEARNMATE_TEST_DATABASE_URL", "")
    if not url:
        pytest.skip("未配置专用 MySQL 测试库")
    assert (make_url(url).database or "").endswith("_test")
    service = Service(Settings(data_dir=tmp_path, storage="mysql", database_url=url))
    action = service.pending("add_record", {"topic": "concurrent-test", "minutes": 30})
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(service.confirm, [action["id"], action["id"]]))
        assert results[0] == results[1]
        assert service.store.get("records", action["id"])["minutes"] == 30
        assert service.store.get("actions", action["id"])["status"] == "done"
    finally:
        service.store.delete("records", action["id"])
        service.store.delete("actions", action["id"])
        service.store.close()
