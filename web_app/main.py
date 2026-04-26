import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .db import create_tables
from .mqtt_client import mqtt_client
from .routes import router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    loop = asyncio.get_running_loop()
    mqtt_client.start(loop)
    yield
    mqtt_client.stop()


app = FastAPI(title="MQTT Light Switch API", lifespan=lifespan)
app.include_router(router)
