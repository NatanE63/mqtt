import asyncio
import json
import logging
import os
from typing import Optional

import paho.mqtt.client as mqtt

logger = logging.getLogger(__name__)

BROKER = os.getenv("MQTT_BROKER", "localhost")
PORT = int(os.getenv("MQTT_PORT", "1883"))

TOPIC_REGISTER_ACK = "switches/register/ack"
TOPIC_REGISTER_REQUEST = "switches/register/request"


class MQTTClient:
    def __init__(self):
        self._client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._pending_acks: dict[str, asyncio.Event] = {}

        self._client.on_connect = self._on_connect
        self._client.on_message = self._on_message

    def start(self, loop: asyncio.AbstractEventLoop):
        self._loop = loop
        self._client.connect(BROKER, PORT, keepalive=60)
        self._client.loop_start()
        logger.info("MQTT client started, broker=%s:%s", BROKER, PORT)

    def stop(self):
        self._client.loop_stop()
        self._client.disconnect()

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code == 0:
            client.subscribe(TOPIC_REGISTER_ACK)
            logger.info("MQTT connected, subscribed to %s", TOPIC_REGISTER_ACK)
        else:
            logger.error("MQTT connection failed, code=%s", reason_code)

    def _on_message(self, client, userdata, msg):
        try:
            payload = json.loads(msg.payload.decode())
        except Exception:
            logger.warning("Invalid MQTT payload on %s", msg.topic)
            return

        if msg.topic == TOPIC_REGISTER_ACK:
            uuid = payload.get("uuid")
            if uuid and uuid in self._pending_acks:
                event = self._pending_acks[uuid]
                self._loop.call_soon_threadsafe(event.set)
                logger.info("ACK received for uuid=%s", uuid)

    def publish_register_request(self, uuid: str, name: str):
        payload = json.dumps({"uuid": uuid, "name": name})
        self._client.publish(TOPIC_REGISTER_REQUEST, payload)
        logger.info("Published registration request uuid=%s name=%s", uuid, name)

    def publish_command(self, uuid: str, state: str):
        topic = f"switches/{uuid}/command"
        payload = json.dumps({"state": state})
        self._client.publish(topic, payload)
        logger.info("Published command uuid=%s state=%s", uuid, state)

    def register_pending(self, uuid: str) -> asyncio.Event:
        event = asyncio.Event()
        self._pending_acks[uuid] = event
        return event

    async def wait_for_ack(self, uuid: str, timeout: float = 5.0) -> bool:
        event = self._pending_acks.get(uuid)
        if event is None:
            event = self.register_pending(uuid)
        try:
            await asyncio.wait_for(event.wait(), timeout=timeout)
            return True
        except asyncio.TimeoutError:
            return False
        finally:
            self._pending_acks.pop(uuid, None)


mqtt_client = MQTTClient()
