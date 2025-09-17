from fastapi import FastAPI, UploadFile, File, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import select
import os, shutil, uuid, json
from .config import settings
from .database import Base, engine, get_db
from .models import Video, Job, ProcessedVideo
from .schemas import VideoOut, TrimRequest, OverlayRequest, WatermarkRequest, TranscodeRequest, JobStatusOut
from .tasks import task_register_upload, task_trim, task_overlay, task_watermark, task_transcode

app = FastAPI(title=settings.APP_NAME, version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.ALLOWED_ORIGINS == "*" else settings.ALLOWED_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create tables
Base.metadata.create_all(bind=engine)

@app.get("/", tags=["root"])
def root():
    return {"ok": True, "service": settings.APP_NAME}

# --- Level 1: Upload & Metadata ---
@app.post("/upload", tags=["videos"])
async def upload_video(file: UploadFile = File(...)):
    # Save to storage/originals
    ext = os.path.splitext(file.filename)[1]
    safe_name = f"{uuid.uuid4().hex}{ext}"
    save_path = os.path.join(settings.STORAGE_DIR, "originals", safe_name)
    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # Enqueue job to register+probe
    async_result = task_register_upload.delay(save_path, file.filename)
    return {"job_id": async_result.id}

@app.get("/videos", response_model=list[VideoOut], tags=["videos"])
def list_videos(db: Session = Depends(get_db)):
    videos = db.execute(select(Video).order_by(Video.upload_time.desc())).scalars().all()
    return videos

# --- Level 2: Trim ---
@app.post("/trim", tags=["edit"])
def trim(req: TrimRequest):
    async_result = task_trim.delay(req.video_id, req.start, req.end)
    return {"job_id": async_result.id}

# --- Level 3: Overlays & Watermark ---
@app.post("/overlay", tags=["edit"])
def overlay(req: OverlayRequest):
    # Convert Pydantic objects to dicts
    payload = {
        "texts": [t.dict() for t in (req.texts or [])],
        "images": [i.dict() for i in (req.images or [])],
        "videos": [v.dict() for v in (req.videos or [])],
    }
    async_result = task_overlay.delay(req.video_id, payload)
    return {"job_id": async_result.id}

@app.post("/watermark", tags=["edit"])
def watermark(req: WatermarkRequest):
    async_result = task_watermark.delay(req.video_id, req.image_path, req.x, req.y, req.opacity)
    return {"job_id": async_result.id}

# --- Level 4: Async status/result ---
@app.get("/status/{job_id}", response_model=JobStatusOut, tags=["jobs"])
def job_status(job_id: str, db: Session = Depends(get_db)):
    job = db.execute(select(Job).where(Job.task_id==job_id)).scalar_one_or_none()
    if not job:
        # Try Celery backend directly for status
        from .celery_app import celery_app
        a = celery_app.AsyncResult(job_id)
        return JobStatusOut(task_id=job_id, status=a.status, result_path=None, error=str(a.info) if a.failed() else None)
    return JobStatusOut(task_id=job.task_id, status=job.status, result_path=job.result_path, error=job.error)

@app.get("/result/{job_id}", tags=["jobs"])
def job_result(job_id: str, db: Session = Depends(get_db)):
    job = db.execute(select(Job).where(Job.task_id==job_id)).scalar_one_or_none()
    if not job or not job.result_path:
        raise HTTPException(status_code=404, detail="Result not available yet")
    # If result_path is a JSON dict (multiple outputs), return JSON; else serve file
    try:
        data = json.loads(job.result_path)
        return JSONResponse(content=data)
    except Exception:
        if not os.path.isfile(job.result_path):
            raise HTTPException(status_code=404, detail="File not found on disk")
        filename = os.path.basename(job.result_path)
        return FileResponse(path=job.result_path, filename=filename, media_type="video/mp4")

# --- Level 5: Multi-quality ---
@app.post("/transcode", tags=["qualities"])
def transcode(req: TranscodeRequest):
    async_result = task_transcode.delay(req.video_id, req.qualities)
    return {"job_id": async_result.id}

@app.get("/download/{processed_id}", tags=["videos"])
def download_processed(processed_id: int, db: Session = Depends(get_db)):
    pv = db.execute(select(ProcessedVideo).where(ProcessedVideo.id==processed_id)).scalar_one_or_none()
    if not pv:
        raise HTTPException(status_code=404, detail="Processed video not found")
    if not os.path.isfile(pv.path):
        raise HTTPException(status_code=404, detail="File missing on disk")
    filename = os.path.basename(pv.path)
    return FileResponse(path=pv.path, filename=filename, media_type="video/mp4")