"""Pydantic 检查结构及业务边界，不能替代事实正确性审查。"""
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ChatRequest(Input):
    question: Text
    session_id: str | None = None
    top_k: int = Field(default=4, ge=1, le=10, strict=True)
    source: str | None = Field(default=None, max_length=255)
    strategy: Literal["vector", "keyword", "hybrid"] = "hybrid"


class Step(Input):
    title: ShortText
    minutes: int = Field(gt=0, le=180, strict=True)


class StudyPlan(Input):
    topic: ShortText
    steps: list[Step] = Field(min_length=1, max_length=10)


class PlanRequest(Input):
    goal: Text
    daily_minutes: int = Field(gt=0, le=600, strict=True)


class RecordInput(Input):
    topic: ShortText
    minutes: int = Field(gt=0, le=1440, strict=True)


class AgentRequest(Input):
    question: Text


class ConfirmRequest(Input):
    confirm: Literal[True]


class SearchArgs(Input):
    question: Text


class EmptyArgs(Input):
    pass
