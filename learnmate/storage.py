"""业务存储：正式模式用 MySQL；演示模式用原子替换的 JSON 文件。

所有写业务通过 transaction() 组合；跨 MySQL/Chroma 的一致性由服务层状态机负责。
"""
import copy
import json
import threading
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import Column, DateTime, Index, Integer, JSON, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Session

TABLES = ("documents", "sessions", "messages", "records", "plans", "actions")


class JsonStore:
    """离线单进程演示使用；不可当作多进程数据库部署。"""

    def __init__(self, path: Path):
        self.path = path
        self.lock = threading.RLock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.state = json.loads(path.read_text("utf-8")) if path.exists() else {t: {} for t in TABLES}
        self.depth = 0

    @contextmanager
    def transaction(self):
        with self.lock:
            before = copy.deepcopy(self.state)
            self.depth += 1
            try:
                yield self
                if self.depth == 1:
                    temporary = self.path.with_suffix(".tmp")
                    temporary.write_text(json.dumps(self.state, ensure_ascii=False, indent=2), "utf-8")
                    temporary.replace(self.path)
            except BaseException:
                self.state = before
                raise
            finally:
                self.depth -= 1

    def get(self, table, identifier, lock=False):
        with self.lock:
            return copy.deepcopy(self.state[table].get(identifier))

    def list(self, table, **filters):
        with self.lock:
            return [copy.deepcopy(x) for x in self.state[table].values()
                    if all(x.get(k) == v for k, v in filters.items())]

    def put(self, table, item):
        with self.transaction():
            self.state[table][item["id"]] = copy.deepcopy(item)

    def delete(self, table, identifier):
        with self.transaction():
            self.state[table].pop(identifier, None)

    def close(self):
        pass


class Base(DeclarativeBase):
    pass


class Document(Base):
    __tablename__ = "documents"
    id = Column(String(64), primary_key=True)
    source = Column(String(255), nullable=False, unique=True)
    status = Column(String(24), nullable=False, index=True)
    content_hash = Column(String(64), nullable=False)
    path = Column(String(255), nullable=False)
    error = Column(Text)
    warnings = Column(JSON, nullable=False)
    created_at = Column(String(40), nullable=False)
    chunk_count = Column(Integer, nullable=False)


class ChatSession(Base):
    __tablename__ = "sessions"
    id = Column(String(64), primary_key=True)
    created_at = Column(String(40), nullable=False)
    title = Column(String(120), nullable=False)


class Message(Base):
    __tablename__ = "messages"
    id = Column(String(64), primary_key=True)
    session_id = Column(String(64), nullable=False, index=True)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    citations = Column(JSON, nullable=False)
    created_at = Column(String(40), nullable=False)
    __table_args__ = (Index("ix_message_session_time", "session_id", "created_at"),)


class Record(Base):
    __tablename__ = "records"
    id = Column(String(64), primary_key=True)
    topic = Column(String(120), nullable=False)
    minutes = Column(Integer, nullable=False)
    created_at = Column(String(40), nullable=False, index=True)


class Plan(Base):
    __tablename__ = "plans"
    id = Column(String(64), primary_key=True)
    topic = Column(String(120), nullable=False)
    steps = Column(JSON, nullable=False)
    daily_minutes = Column(Integer, nullable=False)
    created_at = Column(String(40), nullable=False)


class Action(Base):
    __tablename__ = "actions"
    id = Column(String(64), primary_key=True)
    kind = Column(String(40), nullable=False)
    payload = Column(JSON, nullable=False)
    status = Column(String(24), nullable=False)
    result = Column(JSON)
    created_at = Column(String(40), nullable=False)


MODELS = dict(zip(TABLES, (Document, ChatSession, Message, Record, Plan, Action)))


class SQLTransaction:
    def __init__(self, session):
        self.session = session

    @staticmethod
    def serialize(row):
        if row is None:
            return None
        return {c.name: getattr(row, c.name) for c in row.__table__.columns}

    def get(self, table, identifier, lock=False):
        # 确认写入时 SELECT FOR UPDATE 锁住待确认动作，防止重复执行。
        row = self.session.get(MODELS[table], identifier, with_for_update=lock)
        return self.serialize(row)

    def list(self, table, **filters):
        model = MODELS[table]
        statement = select(model)
        for key, value in filters.items():
            statement = statement.where(getattr(model, key) == value)
        return [self.serialize(row) for row in self.session.scalars(statement)]

    def put(self, table, item):
        self.session.merge(MODELS[table](**item))
        self.session.flush()

    def delete(self, table, identifier):
        row = self.session.get(MODELS[table], identifier)
        if row is not None:
            self.session.delete(row)
            self.session.flush()


class MySQLStore:
    def __init__(self, url):
        if not url.startswith("mysql+pymysql://"):
            raise ValueError("正式存储仅支持 MySQL + PyMySQL")
        # pool_pre_ping 在取连接时探活，避免长期闲置连接失效。
        self.engine = create_engine(url, pool_pre_ping=True, pool_recycle=1800,
                                    connect_args={"connect_timeout": 5},
                                    hide_parameters=True)
        Base.metadata.create_all(self.engine)

    @contextmanager
    def transaction(self):
        # begin() 成功则提交，异常则回滚；每次操作独立 Session，线程间不共享。
        with Session(self.engine) as session, session.begin():
            yield SQLTransaction(session)

    def get(self, table, identifier, lock=False):
        with self.transaction() as tx:
            return tx.get(table, identifier, lock)

    def list(self, table, **filters):
        with self.transaction() as tx:
            return tx.list(table, **filters)

    def put(self, table, item):
        with self.transaction() as tx:
            tx.put(table, item)

    def delete(self, table, identifier):
        with self.transaction() as tx:
            tx.delete(table, identifier)

    def close(self):
        self.engine.dispose()
