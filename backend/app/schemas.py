from pydantic import BaseModel, Field
from typing import Optional, List, Literal, Dict, Any

class VideoOut(BaseModel):
    id: int
    filename: str
    duration: float
    size_bytes: int
    upload_time: str
    class Config:
        from_attributes = True

class TrimRequest(BaseModel):
    video_id: int
    start: float = Field(ge=0)
    end: float = Field(gt=0)

class OverlayText(BaseModel):
    text: str
    x: int = 10
    y: int = 10
    start: float = 0.0
    end: float = 0.0
    font_size: int = 24
    font_color: str = "white"
    box: bool = True

class OverlayImage(BaseModel):
    image_path: str
    x: int = 10
    y: int = 10
    start: float = 0.0
    end: float = 0.0
    scale: float = 1.0

class OverlayVideo(BaseModel):
    video_path: str
    x: int = 10
    y: int = 10
    start: float = 0.0
    end: float = 0.0
    scale: float = 1.0

class OverlayRequest(BaseModel):
    video_id: int
    texts: Optional[List[OverlayText]] = None
    images: Optional[List[OverlayImage]] = None
    videos: Optional[List[OverlayVideo]] = None

class WatermarkRequest(BaseModel):
    video_id: int
    image_path: str
    x: int = 10
    y: int = 10
    opacity: float = 0.5

class TranscodeRequest(BaseModel):
    video_id: int
    qualities: List[Literal["1080p", "720p", "480p"]]

class JobStatusOut(BaseModel):
    task_id: str
    status: str
    result_path: Optional[str] = None
    error: Optional[str] = None