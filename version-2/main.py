from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import sessionmaker, Session, declarative_base
from typing import List, Optional
from datetime import datetime

# ==========================================
# 1. Database Setup
# ==========================================
SQLALCHEMY_DATABASE_URL = "sqlite:///./notes.db"

engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# ==========================================
# 2. SQLAlchemy Model (Added 'completed_at')
# ==========================================
class Note(Base):
    __tablename__ = "notes"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    content = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)  # New field
    status = Column(String, default="yet to start")


Base.metadata.create_all(bind=engine)


# ==========================================
# 3. Pydantic Models
# ==========================================
class NoteBase(BaseModel):
    title: str
    content: str
    status: str = "yet to start"


class NoteCreate(NoteBase):
    pass


class NoteResponse(NoteBase):
    id: int
    created_at: datetime
    completed_at: Optional[datetime] = None  # Include optional completion date

    class Config:
        from_attributes = True


# ==========================================
# 4. FastAPI Application
# ==========================================
app = FastAPI(title="Task Notes Analytics API")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ==========================================
# 5. API Endpoints
# ==========================================

@app.post("/notes/", response_model=NoteResponse, status_code=201)
def create_note(note: NoteCreate, db: Session = Depends(get_db)):
    db_note = Note(title=note.title, content=note.content, status=note.status)
    db.add(db_note)
    db.commit()
    db.refresh(db_note)
    return db_note


@app.get("/notes/", response_model=List[NoteResponse])
def read_notes(view: str = "active", db: Session = Depends(get_db)):
    query = db.query(Note)
    if view == "completed":
        return query.filter(Note.status == "completed").order_by(Note.created_at.asc()).all()
    else:
        return query.filter(Note.status != "completed").order_by(Note.created_at.desc()).all()


@app.patch("/notes/{note_id}/status", response_model=NoteResponse)
def update_note_status(note_id: int, status: str, db: Session = Depends(get_db)):
    db_note = db.query(Note).filter(Note.id == note_id).first()
    if not db_note:
        raise HTTPException(status_code=404, detail="Note not found")

    db_note.status = status

    # Handle completion timestamp dynamically
    if status == "completed":
        db_note.completed_at = func.now()
    else:
        db_note.completed_at = None  # Clear it if pulled back to active status

    db.commit()
    db.refresh(db_note)
    return db_note


@app.delete("/notes/{note_id}", status_code=204)
def delete_note(note_id: int, db: Session = Depends(get_db)):
    db_note = db.query(Note).filter(Note.id == note_id).first()
    if not db_note:
        raise HTTPException(status_code=404, detail="Note not found")
    db.delete(db_note)
    db.commit()
    return None


@app.get("/", response_class=FileResponse)
def serve_frontend():
    return "index.html"