from typing import List, Literal, Dict, Any

from pydantic import BaseModel, Field


class AnalyzeStyleRequest(BaseModel):
    posts: List[str] = Field(min_length=3)


class StyleProfile(BaseModel):
    tone: str
    sentence_pattern: str
    structure: List[str]
    vocabulary_traits: List[str]
    cta_pattern: str


class AnalyzeStyleResponse(BaseModel):
    style_profile: StyleProfile


class GeneratePostRequest(BaseModel):
    topic: str
    tone: Literal["original", "professional", "casual", "inspirational"]
    length: Literal["short", "medium", "long"]
    style_profile: Dict[str, Any]


class GeneratePostResponse(BaseModel):
    post: str
