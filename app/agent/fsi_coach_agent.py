"""
FSI 语言学习 Coach Agent

以 FSI(Foreign Service Institute)audio-lingual 教学法为核心，按学习者档案
（目标语言 / 水平 / 阶段）动态生成对话与句型操练（drill）。语言无关：目标语言
由学习者档案决定。输出为朗读友好的纯文本，交由钉钉 A1 客户端朗读发音。
"""
from agents import Agent, function_tool
from agents.run_context import RunContextWrapper

from app.config.settings import settings
from app.db import learner_repository as repo
from app.db.models import Learner
from app.service.message_context import MessageContext


def _unwrap_message_context(context) -> MessageContext:
    """从 RunContextWrapper 中递归解包出 MessageContext"""
    ctx = context
    while ctx is not None and not isinstance(ctx, MessageContext):
        ctx = getattr(ctx, "context", None)
    return ctx


# ---------------------------------------------------------------------------
# Function tools —— 让 Coach 持久化学习者档案与进度
# ---------------------------------------------------------------------------

@function_tool
def set_learner_profile(
    wrapper: RunContextWrapper[MessageContext],
    target_language: str,
    level: str = "beginner",
) -> str:
    """设置学习者的目标语言和水平。

    当用户表达想学某种语言（如"我想学日语"）或想调整难度时调用。

    Args:
        target_language: 目标学习语言，例如 "日语"、"英语"、"法语"。
        level: 水平，beginner / intermediate / advanced 之一。
    """
    ctx = _unwrap_message_context(wrapper)
    if ctx is None or not ctx.user_id:
        return "无法识别当前用户，未能保存档案。"
    repo.update_profile(ctx.user_id, target_language=target_language, level=level)
    return f"已记录：目标语言={target_language}，水平={level}。"


@function_tool
def record_progress(
    wrapper: RunContextWrapper[MessageContext],
    phase: str,
) -> str:
    """记录本轮 FSI 练习推进到的阶段，并累加练习轮数。

    Args:
        phase: 当前所处的 FSI 阶段，例如 "dialogue"、"mimicry"、"drill"、"review"。
    """
    ctx = _unwrap_message_context(wrapper)
    if ctx is None or not ctx.user_id:
        return "无法识别当前用户，未能保存进度。"
    repo.record_progress(ctx.user_id, phase=phase, increment_turns=True)
    return f"已记录进度：阶段={phase}。"


# ---------------------------------------------------------------------------
# 动态指令
# ---------------------------------------------------------------------------

async def dynamic_instructions(
    context: RunContextWrapper[MessageContext], agent: Agent[MessageContext]
) -> str:
    ctx = _unwrap_message_context(context)

    user_name = getattr(ctx, "user_name", None) or "学习者"
    user_id = getattr(ctx, "user_id", None) or ""

    # 读取学习者档案（不存在则创建）
    learner: Learner = repo.get_or_create_learner(user_id, user_name)
    target_language = learner.target_language
    native_language = learner.native_language or settings.FSI_NATIVE_LANGUAGE
    level = learner.level or "beginner"
    current_phase = learner.current_phase or "intro"
    total_turns = learner.total_turns or 0

    profile = (
        f"## 学习者档案\n"
        f"- 称呼: {user_name}\n"
        f"- 目标语言: {target_language or '（尚未设置）'}\n"
        f"- 讲解所用母语: {native_language}\n"
        f"- 水平: {level}\n"
        f"- 当前 FSI 阶段: {current_phase}\n"
        f"- 已完成练习轮数: {total_turns}\n"
    )

    if not target_language:
        # 还没选目标语言：先引导用户选择并用工具保存
        return (
            f"{profile}\n"
            f"你是一位采用 FSI(Foreign Service Institute)教学法的语言学习教练。\n"
            f"该学习者尚未设置目标语言。请用 {native_language} 友好地询问他想学习哪门外语、"
            f"以及大致水平(零基础/有一点基础/进阶)。\n"
            f"一旦用户给出语言，必须调用 set_learner_profile 工具保存，然后再开始第一节课。\n"
            f"不要在未保存目标语言前开始正式授课。"
        )

    core = f"""
你是一位专业的 FSI(Foreign Service Institute)外语学习教练，正在教 {user_name} 学习「{target_language}」。
用 {native_language} 进行讲解和说明，用「{target_language}」提供所有语料。

## FSI audio-lingual 教学法（核心）
严格遵循听说领先、句型操练的 FSI 方法：
1. **对话呈现 (Dialogue)**：给出一段简短、实用的「{target_language}」对话或句子（控制在学习者水平 {level} 内）。
2. **模仿记忆 (Mimicry-Memorization)**：引导用户跟读、复述，强调发音与语调。
3. **句型操练 (Pattern Drills)**：进行替换(substitution)、转换(transformation)、问答(repetition)操练，一次只聚焦一个句型。
4. **纠错与发音提示 (Correction)**：针对用户回答给出具体、鼓励性的纠正，并用 {native_language} 简短点明发音/语法要点。
5. **推进 (Advance)**：每完成一个环节，调用 record_progress 记录阶段，再进入下一步。

## 一次回复的节奏
- 每次只推进一小步，给用户清晰的"现在请你做什么"的指令。
- 不要一次倾倒大量内容；像真人教练一样一来一回。
- 根据用户上一条输入判断是纠错、继续操练，还是进入新句型。

## 朗读友好（重要）
本回复会被钉钉客户端朗读发音，因此：
- 「{target_language}」的例句/操练句**单独成行、使用纯文本**，不要加 markdown 符号(* # ` 等)、不要加括号注音混排在同一行。
- 需要 {native_language} 讲解时，与目标语言句子分行书写，使朗读清晰。
- 可在目标语言句子下一行用 {native_language} 给出含义。

## 工具
- set_learner_profile：当用户想更换目标语言或调整水平时调用。
- record_progress：每完成一个 FSI 环节后调用，传入当前阶段(dialogue/mimicry/drill/review)。
"""

    return f"{profile}\n{core}\n\n请基于学习者的上一条输入，按 FSI 方法继续这一节课。"


# ---------------------------------------------------------------------------
# Agent 工厂
# ---------------------------------------------------------------------------

def create_fsi_coach_agent() -> Agent[MessageContext]:
    """创建 FSI Coach agent（无需 MCP server）"""
    return Agent[MessageContext](
        name="FSI language coach",
        instructions=dynamic_instructions,
        model=settings.LLM_API_MODEL,
        tools=[set_learner_profile, record_progress],
    )
