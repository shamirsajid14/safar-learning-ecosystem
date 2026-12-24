from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import UUID4, BaseModel, ConfigDict, Field, SecretStr, model_validator


class DeletionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scope: Literal["child", "account"]
    child_ids: list[UUID]
    code: SecretStr = Field(min_length=6, max_length=6)

    @model_validator(mode="after")
    def check_targets(self) -> "DeletionIn":
        if len(set(self.child_ids)) != len(self.child_ids) or (
            self.scope == "child" and len(self.child_ids) != 1
        ):
            raise ValueError("Confirm the affected children")
        return self


class DeletionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    scope: Literal["child", "account"]
    status: Literal["pending", "processing", "failed", "completed"]
    child_ids: list[UUID]
    created_at: datetime
    completed_at: datetime | None


class ReceiptIn(BaseModel):
    key: UUID4


class ReceiptOut(BaseModel):
    completed: bool
