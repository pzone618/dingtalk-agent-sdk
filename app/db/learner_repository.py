"""
学习者数据访问：每个操作使用短生命周期 session
"""
from typing import Optional

from loguru import logger

from app.config.settings import settings
from app.db.database import SessionLocal
from app.db.models import InteractionLog, Learner


def get_or_create_learner(user_id: str, user_name: str = "") -> Learner:
    """获取学习者档案，不存在则按默认配置创建。返回 detached 实例。"""
    with SessionLocal() as session:
        learner = session.get(Learner, user_id)
        if learner is None:
            learner = Learner(
                user_id=user_id,
                user_name=user_name or "",
                target_language=settings.FSI_DEFAULT_TARGET_LANGUAGE,
                native_language=settings.FSI_NATIVE_LANGUAGE,
            )
            session.add(learner)
            logger.info(f"创建新学习者档案: {user_id} ({user_name})")
        elif user_name and learner.user_name != user_name:
            learner.user_name = user_name
        session.commit()
        session.refresh(learner)
        session.expunge(learner)
        return learner


def update_profile(
    user_id: str,
    target_language: Optional[str] = None,
    level: Optional[str] = None,
) -> None:
    """更新学习者的目标语言 / 水平"""
    with SessionLocal() as session:
        learner = session.get(Learner, user_id)
        if learner is None:
            logger.warning(f"update_profile: 学习者不存在 {user_id}")
            return
        if target_language is not None:
            learner.target_language = target_language
        if level is not None:
            learner.level = level
        session.commit()
        logger.info(
            f"更新学习者档案 {user_id}: target_language={target_language}, level={level}"
        )


def record_progress(
    user_id: str,
    phase: Optional[str] = None,
    increment_turns: bool = False,
) -> None:
    """更新 FSI 阶段游标，并可选地累加练习轮数"""
    with SessionLocal() as session:
        learner = session.get(Learner, user_id)
        if learner is None:
            logger.warning(f"record_progress: 学习者不存在 {user_id}")
            return
        if phase is not None:
            learner.current_phase = phase
        if increment_turns:
            learner.total_turns = (learner.total_turns or 0) + 1
        session.commit()


def log_turn(user_id: str, user_input: str, coach_reply: str) -> None:
    """记录一轮交互"""
    with SessionLocal() as session:
        session.add(
            InteractionLog(
                user_id=user_id,
                user_input=user_input or "",
                coach_reply=coach_reply or "",
            )
        )
        session.commit()
