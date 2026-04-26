import uuid as uuid_lib
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from .db import get_session
from .models import Switch, UsageEvent
from .mqtt_client import mqtt_client
from .schemas import StateUpdate, StatsOut, SwitchCreate, SwitchOut

router = APIRouter()


@router.post("/switches", response_model=SwitchOut, status_code=201)
async def register_switch(body: SwitchCreate, session: Session = Depends(get_session)):
    new_uuid = str(uuid_lib.uuid4())

    mqtt_client.register_pending(new_uuid)
    mqtt_client.publish_register_request(new_uuid, body.name)

    acked = await mqtt_client.wait_for_ack(new_uuid, timeout=5.0)
    if not acked:
        raise HTTPException(status_code=504, detail="Device did not acknowledge registration within 5 s")

    switch = Switch(uuid=new_uuid, name=body.name)
    session.add(switch)
    session.commit()
    session.refresh(switch)
    return switch


@router.get("/switches", response_model=List[SwitchOut])
def list_switches(session: Session = Depends(get_session)):
    return session.exec(select(Switch)).all()


@router.post("/switches/{switch_uuid}/state", response_model=SwitchOut)
def set_state(switch_uuid: str, body: StateUpdate, session: Session = Depends(get_session)):
    if body.state not in ("on", "off"):
        raise HTTPException(status_code=422, detail="state must be 'on' or 'off'")

    switch = session.get(Switch, switch_uuid)
    if not switch:
        raise HTTPException(status_code=404, detail="Switch not found")

    switch.state = body.state
    session.add(switch)

    event = UsageEvent(switch_uuid=switch_uuid, state=body.state)
    session.add(event)
    session.commit()
    session.refresh(switch)

    mqtt_client.publish_command(switch_uuid, body.state)
    return switch


@router.get("/switches/{switch_uuid}/stats", response_model=StatsOut)
def get_stats(switch_uuid: str, session: Session = Depends(get_session)):
    switch = session.get(Switch, switch_uuid)
    if not switch:
        raise HTTPException(status_code=404, detail="Switch not found")

    events = session.exec(
        select(UsageEvent)
        .where(UsageEvent.switch_uuid == switch_uuid)
        .order_by(UsageEvent.timestamp)  # type: ignore[arg-type]
    ).all()

    total_seconds = _calculate_on_time(events, switch.state)
    return StatsOut(uuid=switch_uuid, total_on_seconds=total_seconds)


def _calculate_on_time(events: list[UsageEvent], current_state: str) -> float:
    total = 0.0
    on_time: datetime | None = None

    for ev in events:
        ts = ev.timestamp.replace(tzinfo=timezone.utc) if ev.timestamp.tzinfo is None else ev.timestamp
        if ev.state == "on":
            on_time = ts
        elif ev.state == "off" and on_time is not None:
            total += (ts - on_time).total_seconds()
            on_time = None

    if current_state == "on" and on_time is not None:
        total += (datetime.now(timezone.utc) - on_time).total_seconds()

    return round(total, 2)
