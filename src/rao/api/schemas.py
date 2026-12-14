from typing import Literal

from pydantic import BaseModel, Field


class RunRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)


class RunResponse(BaseModel):
    run_id: str
    status: Literal["completed", "degraded"]
    route: Literal["rag", "tool", "both"]
    answer: str
    steps: list[str]
    failures: list[str] = Field(default_factory=list)
