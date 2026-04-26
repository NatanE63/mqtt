"""
Device simulator — listens for registration requests and switch commands,
responds with ACK and logs state changes.
"""
import json
import logging
import os

import paho.mqtt.client as mqtt

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

BROKER = os.getenv("MQTT_BROKER", "localhost")
PORT = int(os.getenv("MQTT_PORT", "1883"))

TOPIC_REGISTER_REQUEST = "switches/register/request"
TOPIC_REGISTER_ACK = "switches/register/ack"
TOPIC_COMMAND_WILDCARD = "switches/+/command"


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        client.subscribe(TOPIC_REGISTER_REQUEST)
        client.subscribe(TOPIC_COMMAND_WILDCARD)
        logger.info("Simulator connected to broker %s:%s", BROKER, PORT)
    else:
        logger.error("Connection failed, code=%s", reason_code)


def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode())
    except Exception:
        logger.warning("Nieprawidłowy payload na topiku %s", msg.topic)
        return

    if msg.topic == TOPIC_REGISTER_REQUEST:
        uuid = payload.get("uuid")
        name = payload.get("name", "?")
        logger.info("[REJESTRACJA] Otrzymano żądanie rejestracji: uuid=%s name=%s", uuid, name)
        ack = json.dumps({"uuid": uuid})
        client.publish(TOPIC_REGISTER_ACK, ack)
        logger.info("[REJESTRACJA] Wysłano potwierdzenie ACK dla uuid=%s", uuid)

    elif msg.topic.endswith("/command"):
        parts = msg.topic.split("/")
        uuid = parts[1] if len(parts) >= 3 else "?"
        state = payload.get("state", "?")
        logger.info("[URZĄDZENIE %s] Światło ZMIENIONE NA: %s", uuid, state.upper())


def main():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message

    client.connect(BROKER, PORT, keepalive=60)
    logger.info("Symulator urządzenia uruchomiony. Czekam na wiadomości...")
    client.loop_forever()


if __name__ == "__main__":
    main()
