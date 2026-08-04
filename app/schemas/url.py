from datetime import datetime, timezone
from typing import Annotated

from pydantic import (
    AnyHttpUrl,
    BaseModel,
    ConfigDict,
    StringConstraints,
    field_validator,
)


class UrlCreate(BaseModel):
    original_url: AnyHttpUrl
    custom_alias: Annotated[
        str | None, StringConstraints(pattern=r"^[a-zA-Z0-9]{3,32}$")
    ] = None
    expires_at: datetime | None = None

    @field_validator("expires_at")
    @classmethod
    def expires_at_must_be_future(cls, v: datetime | None) -> datetime | None:
        if v is None:
            return v
        if v.tzinfo is None:
            v = v.replace(tzinfo=timezone.utc)
        if v <= datetime.now(timezone.utc):
            raise ValueError("expires_at must be in the future")
        return v.astimezone(timezone.utc).replace(tzinfo=None)


class UrlRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    original_url: str
    short_code: str
    short_url: str
    expires_at: datetime | None
    clicks: int
    created_at: datetime
