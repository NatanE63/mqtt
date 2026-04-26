from datetime import datetime
from pydantic import BaseModel, Field


class SwitchCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class SwitchOut(BaseModel):
    uuid: str
    name: str
    state: str
    created_at: datetime

    model_config = {"from_attributes": True}


class StateUpdate(BaseModel):
    state: str  # "on" | "off"


class StatsOut(BaseModel):
    uuid: str
    total_on_seconds: float
