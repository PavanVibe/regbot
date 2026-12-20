from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Chunk, Document
from app.schemas import DocumentResponse

router = APIRouter(tags=["documents"])


@router.get("/documents", response_model=list[DocumentResponse])
def list_documents(db: Session = Depends(get_db)):
    chunk_count = (
        select(func.count(Chunk.id))
        .where(Chunk.document_id == Document.id)
        .scalar_subquery()
        .label("chunk_count")
    )
    columns = [column for column in Document.__table__.columns if column.name != "file_hash"]
    query = select(*columns, chunk_count).order_by(
        Document.regulator, Document.year.desc(), Document.title
    )
    return db.execute(query).all()
