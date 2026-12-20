from fastapi import FastAPI

from app.main import app as api
from app.main import lifespan

app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/api", api)
