"""交付前复验：测试、真实向量检索评测、界面烟雾测试；不调用生成 API。"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

if __name__ == "__main__":
    for module, arguments in [("scripts.verify", []), ("learnmate.cli", ["evaluate"]),
                              ("scripts.ui_smoke", [])]:
        subprocess.run([sys.executable, "-m", module, *arguments], cwd=ROOT, check=True)
    from sqlalchemy.schema import CreateIndex, CreateTable
    from sqlalchemy.dialects import mysql
    from learnmate.storage import Base
    statements = ["-- Generated from learnmate.storage; review before applying to an existing database."]
    for table in Base.metadata.sorted_tables:
        statements.append(str(CreateTable(table).compile(dialect=mysql.dialect())) + ";")
        statements.extend(str(CreateIndex(index).compile(dialect=mysql.dialect())) + ";" for index in table.indexes)
    (ROOT / "sql" / "schema.sql").write_text("\n\n".join(statements), "utf-8")
    print("Final verification passed. Raw evidence saved under artifacts/.")
