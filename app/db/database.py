"""
数据库引擎与会话管理

使用 SQLAlchemy 2.0 + SQLite。钉钉流客户端在独立线程内运行事件循环，
因此 SQLite 连接需要 check_same_thread=False 以允许跨线程访问。
"""
import os
from urllib.parse import urlparse

from loguru import logger
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config.settings import settings


class Base(DeclarativeBase):
    """所有 ORM 模型的基类"""
    pass


def _build_engine():
    """根据配置创建 SQLAlchemy 引擎，并确保 SQLite 文件目录存在"""
    url = settings.DATABASE_URL
    connect_args = {}

    if url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
        # 解析出本地文件路径并确保父目录存在（sqlite:///data/fsi_coach.db -> data/fsi_coach.db）
        db_path = url.split("sqlite:///", 1)[-1]
        if db_path and db_path != ":memory:":
            db_dir = os.path.dirname(db_path)
            if db_dir:
                os.makedirs(db_dir, exist_ok=True)

    return create_engine(url, connect_args=connect_args, future=True)


engine = _build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)


def init_db() -> None:
    """创建所有表（幂等）"""
    # 导入模型以确保它们注册到 Base.metadata
    from app.db import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    logger.info(f"数据库初始化完成: {settings.DATABASE_URL}")
