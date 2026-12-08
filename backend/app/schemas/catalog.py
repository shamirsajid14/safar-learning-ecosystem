from typing import Any, Literal

from pydantic import BaseModel

ReviewStatus = Literal["approved", "provisional_pending_content_review"]


class ActivityManifestOut(BaseModel):
    activity: str
    activity_version: str
    content_version: str
    review_status: ReviewStatus
    locales: list[str]
    timing: dict[str, Any]
    assets: dict[str, Any]
    trial_schema: dict[str, Any]
