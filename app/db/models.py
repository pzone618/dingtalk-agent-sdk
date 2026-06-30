"""
ORM 模型：学习者档案与交互记录
"""
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Learner(Base):
    """学习者档案与 FSI 学习进度"""
    __tablename__ = "learners"

    # 钉钉 senderId 作为主键
    user_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    user_name: Mapped[str] = mapped_column(String(256), default="")

    # 目标语言为空表示尚未选择，由 Coach 引导设置
    target_language: Mapped[str] = mapped_column(String(64), default="")
    native_language: Mapped[str] = mapped_column(String(64), default="中文")
    level: Mapped[str] = mapped_column(String(32), default="beginner")

    # FSI 阶段游标与累计练习轮数
    current_phase: Mapped[str] = mapped_column(String(64), default="intro")
    total_turns: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    logs: Mapped[list["InteractionLog"]] = relationship(
        back_populates="learner", cascade="all, delete-orphan"
    )


class InteractionLog(Base):
    """每一轮练习的最小审计记录"""
    __tablename__ = "interaction_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("learners.user_id"), index=True)
    user_input: Mapped[str] = mapped_column(Text, default="")
    coach_reply: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    learner: Mapped["Learner"] = relationship(back_populates="logs")
