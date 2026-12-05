"""仅初始化本项目独立的 3307 实例；不连接或变更用户原来的 3306 实例。"""
import json
import secrets
from pathlib import Path
from urllib.parse import quote

import pymysql
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent.parent


def main():
    directory = ROOT / ".local"
    directory.mkdir(exist_ok=True)
    admin_file = directory / "mysql-admin.json"
    admin_password = json.loads(admin_file.read_text("utf-8"))["password"] if admin_file.exists() else ""
    connection = pymysql.connect(host="127.0.0.1", port=3307, user="root", password=admin_password,
                                 connect_timeout=5, autocommit=True)
    config = dotenv_values(ROOT / ".env")
    with connection.cursor() as cursor:
        cursor.execute("CREATE DATABASE IF NOT EXISTS learnmate CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        cursor.execute("CREATE DATABASE IF NOT EXISTS learnmate_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        if not config.get("DATABASE_URL"):
            password = secrets.token_urlsafe(24)
            cursor.execute("CREATE USER IF NOT EXISTS 'learnmate'@'127.0.0.1' IDENTIFIED BY %s", (password,))
            cursor.execute("ALTER USER 'learnmate'@'127.0.0.1' IDENTIFIED BY %s", (password,))
            cursor.execute("GRANT ALL ON learnmate.* TO 'learnmate'@'127.0.0.1'")
            cursor.execute("GRANT ALL ON learnmate_test.* TO 'learnmate'@'127.0.0.1'")
            prefix = f"mysql+pymysql://learnmate:{quote(password, safe='')}@127.0.0.1:3307/"
            entries = {"DATABASE_URL": prefix + "learnmate?charset=utf8mb4",
                       "LEARNMATE_TEST_DATABASE_URL": prefix + "learnmate_test?charset=utf8mb4",
                       "LEARNMATE_MODE": "demo", "LEARNMATE_EMBEDDING": "bge", "LEARNMATE_STORAGE": "mysql"}
            with (ROOT / ".env").open("a", encoding="utf-8") as file:
                for key, value in entries.items():
                    if key not in config:
                        file.write(f"\n{key}={value}\n")
        if not admin_password:
            admin_password = secrets.token_urlsafe(32)
            cursor.execute("ALTER USER 'root'@'localhost' IDENTIFIED BY %s", (admin_password,))
            admin_file.write_text(json.dumps({"password": admin_password}), "utf-8")
    connection.close()
    print("Independent MySQL databases initialized. Credentials saved locally; no credentials printed.")


if __name__ == "__main__":
    main()
