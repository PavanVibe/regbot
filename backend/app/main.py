from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db, init_db
from app.routers import ask, documents, history
from app.services.embeddings import embed_query


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    init_db()
    embed_query("warm up")
    yield


app = FastAPI(title="RegBot API", version="0.1.0", lifespan=lifespan)
app.include_router(ask.router)
app.include_router(documents.router)
app.include_router(history.router)


@app.get("/health")
def health(db: Session = Depends(get_db)) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}
