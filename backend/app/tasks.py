import os, json, shutil
from datetime import datetime
from sqlalchemy.orm import Session
from celery import states
from .celery_app import celery_app
from .ffmpeg_utils import probe_duration, trim_video, overlay_text, overlay_image, overlay_video, add_watermark, transcode_quality
from .database import SessionLocal, engine
from .models import Video, ProcessedVideo, Job
from .config import settings

def _mk_processed(name: str) -> str:
    base = os.path.join(settings.STORAGE_DIR, "processed")
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, name)

@celery_app.task(bind=True)
def task_register_upload(self, filepath: str, filename: str):
    db: Session = SessionLocal()
    try:
        size_bytes = os.path.getsize(filepath)
        duration = probe_duration(filepath)
        video = Video(filename=filename, path=filepath, duration=duration, size_bytes=size_bytes)
        db.add(video); db.commit(); db.refresh(video)

        job = Job(task_id=self.request.id, status=states.SUCCESS, result_path=filepath)
        db.add(job); db.commit()

        return {"video_id": video.id, "path": filepath, "duration": duration}
    except Exception as e:
        db.add(Job(task_id=self.request.id, status=states.FAILURE, error=str(e)))
        db.commit()
        raise
    finally:
        db.close()

@celery_app.task(bind=True)
def task_trim(self, video_id: int, start: float, end: float):
    db: Session = SessionLocal()
    try:
        v = db.query(Video).get(video_id)
        if not v:
            raise ValueError("Video not found")
        outname = f"trim_{video_id}_{int(start)}_{int(end)}_{int(datetime.utcnow().timestamp())}.mp4"
        outpath = _mk_processed(outname)
        trim_video(v.path, start, end, outpath)

        pv = ProcessedVideo(original_id=video_id, type="trim", quality=None, path=outpath, meta_json=json.dumps({"start": start, "end": end}))
        db.add(pv); db.commit(); db.refresh(pv)

        db.add(Job(task_id=self.request.id, status=states.SUCCESS, result_path=outpath)); db.commit()
        return {"processed_id": pv.id, "path": outpath}
    except Exception as e:
        db.add(Job(task_id=self.request.id, status=states.FAILURE, error=str(e))); db.commit()
        raise
    finally:
        db.close()

@celery_app.task(bind=True)
def task_overlay(self, video_id: int, overlay_cfg: dict):
    db: Session = SessionLocal()
    try:
        v = db.query(Video).get(video_id)
        if not v:
            raise ValueError("Video not found")
        inter_path = v.path
        # Apply texts
        if overlay_cfg.get("texts"):
            out1 = _mk_processed(f"text_{video_id}_{int(datetime.utcnow().timestamp())}.mp4")
            overlay_text(inter_path, overlay_cfg["texts"], out1)
            inter_path = out1
        # Apply images
        if overlay_cfg.get("images"):
            for idx, img in enumerate(overlay_cfg["images"]):
                outi = _mk_processed(f"imgov_{video_id}_{idx}_{int(datetime.utcnow().timestamp())}.mp4")
                overlay_image(inter_path, img["image_path"], img["x"], img["y"], img["start"], img["end"], img["scale"], outi)
                inter_path = outi
        # Apply videos
        if overlay_cfg.get("videos"):
            for idx, ov in enumerate(overlay_cfg["videos"]):
                outv = _mk_processed(f"vidov_{video_id}_{idx}_{int(datetime.utcnow().timestamp())}.mp4")
                overlay_video(inter_path, ov["video_path"], ov["x"], ov["y"], ov["start"], ov["end"], ov["scale"], outv)
                inter_path = outv

        pv = ProcessedVideo(original_id=video_id, type="overlay", path=inter_path, meta_json=json.dumps(overlay_cfg))
        db.add(pv); db.commit(); db.refresh(pv)

        db.add(Job(task_id=self.request.id, status=states.SUCCESS, result_path=inter_path)); db.commit()
        return {"processed_id": pv.id, "path": inter_path}
    except Exception as e:
        db.add(Job(task_id=self.request.id, status=states.FAILURE, error=str(e))); db.commit()
        raise
    finally:
        db.close()

@celery_app.task(bind=True)
def task_watermark(self, video_id: int, image_path: str, x: int, y: int, opacity: float):
    db: Session = SessionLocal()
    try:
        v = db.query(Video).get(video_id)
        if not v:
            raise ValueError("Video not found")
        outpath = _mk_processed(f"wm_{video_id}_{int(datetime.utcnow().timestamp())}.mp4")
        add_watermark(v.path, image_path, x, y, opacity, outpath)

        pv = ProcessedVideo(original_id=video_id, type="watermark", path=outpath, meta_json=json.dumps({"image": image_path, "x":x, "y":y, "opacity":opacity}))
        db.add(pv); db.commit(); db.refresh(pv)

        db.add(Job(task_id=self.request.id, status=states.SUCCESS, result_path=outpath)); db.commit()
        return {"processed_id": pv.id, "path": outpath}
    except Exception as e:
        db.add(Job(task_id=self.request.id, status=states.FAILURE, error=str(e))); db.commit()
        raise
    finally:
        db.close()

@celery_app.task(bind=True)
def task_transcode(self, video_id: int, qualities: list[str]):
    db: Session = SessionLocal()
    try:
        v = db.query(Video).get(video_id)
        if not v:
            raise ValueError("Video not found")

        results = {}
        for q in qualities:
            out = _mk_processed(f"q{q}_{video_id}_{int(datetime.utcnow().timestamp())}.mp4")
            transcode_quality(v.path, q, out)
            pv = ProcessedVideo(original_id=video_id, type="transcode", quality=q, path=out, meta_json=None)
            db.add(pv); db.commit(); db.refresh(pv)
            results[q] = {"processed_id": pv.id, "path": out}

        db.add(Job(task_id=self.request.id, status=states.SUCCESS, result_path=json.dumps(results))); db.commit()
        return results
    except Exception as e:
        db.add(Job(task_id=self.request.id, status=states.FAILURE, error=str(e))); db.commit()
        raise
    finally:
        db.close()