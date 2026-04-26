from datetime import datetime, timezone
from typing import Optional
from sqlmodel import Field, SQLModel


class Switch(SQLModel, table=True):
    uuid: str = Field(primary_key=True)
    name: str
    state: str = Field(default="off")  # "on" | "off"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class UsageEvent(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    switch_uuid: str = Field(foreign_key="switch.uuid")
    state: str  # "on" | "off"
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
