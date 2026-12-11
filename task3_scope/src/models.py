from typing import Literal

from pydantic import BaseModel, Field


class Quote(BaseModel):
    speaker: str
    timestamp: str
    text: str


class TranscriptChunk(BaseModel):
    index: int
    text: str
    quotes: list[Quote]


class Requirement(BaseModel):
    id: str
    summary: str
    quotes: list[Quote]
    priority: str = "medium"
    scope_status: Literal["in_scope", "out_of_scope"] = "in_scope"


class ScopeTask(BaseModel):
    id: str
    name: str
    hours: float = Field(ge=0)
    assumptions: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)


class ProductFit(BaseModel):
    requirement_id: str
    existing_setting: str
    custom_code_needed: bool


class Scope(BaseModel):
    client: str
    requirements: list[Requirement]
    product_fits: list[ProductFit]
    tasks: list[ScopeTask]
    assumptions: list[str]
    risks: list[str]
    proposal: str


class ScopeDiff(BaseModel):
    changed: list[str]
    added: list[str]
    removed: list[str]
    out_of_scope: list[str]


class ProcessRequest(BaseModel):
    transcript: str
    client: str = "Unknown client"
    scope_id: str | None = None
