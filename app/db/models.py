import uuid
from datetime import datetime
from typing import List, Optional
from sqlalchemy import String, Integer, BigInteger, ForeignKey, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from app.db.session import Base

class Run(Base):
    __tablename__ = "runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    keyword: Mapped[str] = mapped_column(String, index=True)
    hl: Mapped[str] = mapped_column(String, default="id")
    gl: Mapped[str] = mapped_column(String, default="ID")
    status: Mapped[str] = mapped_column(String, default="queued") # queued, running, success, partial, failed
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    videos: Mapped[List["Video"]] = relationship(back_populates="run", cascade="all, delete-orphan")
    templates: Mapped[List["Template"]] = relationship(back_populates="run", cascade="all, delete-orphan")


class Video(Base):
    __tablename__ = "videos"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("runs.id"))
    
    source_type: Mapped[str] = mapped_column(String) # search, people_also_watched, related_fallback
    rank: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(Text)
    channel_name: Mapped[str] = mapped_column(String)
    video_id: Mapped[str] = mapped_column(String)
    video_url: Mapped[str] = mapped_column(String)
    views_raw: Mapped[str] = mapped_column(String)
    views_num: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    published_raw: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    duration_raw: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    collected_from: Mapped[str] = mapped_column(String) # search, module, watch_page
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    run: Mapped["Run"] = relationship(back_populates="videos")


class Template(Base):
    __tablename__ = "templates"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("runs.id"))
    
    template_text: Mapped[str] = mapped_column(Text)
    example_1: Mapped[str] = mapped_column(Text)
    example_2: Mapped[str] = mapped_column(Text)

    run: Mapped["Run"] = relationship(back_populates="templates")
