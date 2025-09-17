from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Enum, JSON, Text
from sqlalchemy.orm import relationship, Mapped, mapped_column
from datetime import datetime
import enum
from .database import Base

class JobStatus(str, enum.Enum):
    PENDING = "PENDING"
    STARTED = "STARTED"
    SUCCESS = "SUCCESS"
    FAILURE = "FAILURE"

class Video(Base):
    __tablename__ = "videos"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    filename: Mapped[str] = mapped_column(String, nullable=False)
    path: Mapped[str] = mapped_column(String, nullable=False)
    duration: Mapped[float] = mapped_column(Float, default=0.0)  # seconds
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    upload_time: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    processed_versions = relationship("ProcessedVideo", back_populates="original")

class ProcessedVideo(Base):
    __tablename__ = "processed_videos"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    original_id: Mapped[int] = mapped_column(ForeignKey("videos.id"))
    type: Mapped[str] = mapped_column(String, default="trim/overlay/transcode")
    quality: Mapped[str] = mapped_column(String, nullable=True)  # e.g., 1080p/720p/480p
    path: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    meta_json: Mapped[str] = mapped_column(Text, nullable=True)  # free-form info

    original = relationship("Video", back_populates="processed_versions")

class Overlay(Base):
    __tablename__ = "overlays"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    original_id: Mapped[int] = mapped_column(ForeignKey("videos.id"))
    config: Mapped[str] = mapped_column(Text)  # JSON string of overlay config
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class Job(Base):
    __tablename__ = "jobs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    task_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    status: Mapped[str] = mapped_column(String, default="PENDING")
    result_path: Mapped[str] = mapped_column(String, nullable=True)
    error: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)