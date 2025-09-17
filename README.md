# 🎬 Video Processing Backend (FastAPI + Celery + Redis + Postgres + ffmpeg)

A production-ready backend to upload, trim, overlay text/image/video, watermark, transcode (1080p/720p/480p), and fetch videos — with **async processing** via Celery.

## ✨ Features by Level

- **Level 1 – Upload & Metadata**
  - `POST /upload` (multipart) → store to disk and DB (filename, duration, size, upload_time)
  - `GET /videos` → list uploaded videos

- **Level 2 – Trim**
  - `POST /trim` with `{video_id, start, end}` → returns `job_id` → `GET /result/{job_id}` to download

- **Level 3 – Overlays & Watermark**
  - `POST /overlay` → add text/image/video overlays (position + timing)
  - `POST /watermark` → image/logo watermark
  - Stores overlay/watermark config in DB

- **Level 4 – Async Jobs**
  - Celery+Redis queue
  - `GET /status/{job_id}`, `GET /result/{job_id}`

- **Level 5 – Multiple Qualities**
  - `POST /transcode` → generate 1080p/720p/480p versions, saved & queryable
  - `GET /download/{processed_id}` → fetch specific output

---

## 🐳 Quick Start (Docker Compose)

> Requires Docker + Docker Compose.

```bash
# Clone your repo and enter project root (the path containing docker-compose.yml)
docker compose up --build
```

API will be at: **http://localhost:8000**  
Docs: **http://localhost:8000/docs** (OpenAPI UI)  
Redis: `localhost:6379`  
Postgres: exposed on `localhost:5433`

> The API and workers mount `./backend/storage` so outputs persist on host.

### First run DB tables
The API creates tables automatically on first boot via SQLAlchemy metadata.

---

## 🧪 Try it

1) **Upload**
```bash
curl -F "file=@/path/to/video.mp4" http://localhost:8000/upload
# => {"job_id":"<uuid>"}
```

2) **Check Status**
```bash
curl http://localhost:8000/status/<job_id>
```

3) **Get Result (for upload it returns original file path)**
```bash
curl -OJ http://localhost:8000/result/<job_id>
```

4) **List Videos**
```bash
curl http://localhost:8000/videos
```

5) **Trim**
```bash
curl -X POST http://localhost:8000/trim -H "Content-Type: application/json"   -d '{"video_id":1,"start":3.0,"end":8.5}'
# -> job_id → then GET /result/{job_id}
```

6) **Overlay (Text + Image)**
```bash
curl -X POST http://localhost:8000/overlay -H "Content-Type: application/json" -d '{
  "video_id": 1,
  "texts": [{"text":"नमस्ते India!","x":40,"y":40,"start":0,"end":5,"font_size":36,"font_color":"white","box":true}],
  "images": [{"image_path": "/app/storage/originals/logo.png","x":20,"y":20,"start":0,"end":0,"scale":0.5}]
}'
```

7) **Watermark**
```bash
curl -X POST http://localhost:8000/watermark -H "Content-Type: application/json" -d '{
  "video_id":1,"image_path":"/app/storage/originals/logo.png","x":20,"y":20,"opacity":0.4
}'
```

8) **Transcode Qualities**
```bash
curl -X POST http://localhost:8000/transcode -H "Content-Type: application/json" -d '{
  "video_id":1,"qualities":["1080p","720p","480p"]
}'
# GET /result/{job_id} returns JSON map of qualities -> processed_id/path
```

9) **Download a processed file**
```bash
curl -OJ http://localhost:8000/download/<processed_id>
```

---

## 🧰 Local (without Docker)

- Install ffmpeg on your system
- Create virtualenv & install requirements
- Create `.env` (copy from `.env` in backend) and update `DATABASE_URL` (e.g., sqlite for quick test)
- Run API:
```bash
uvicorn app.main:app --reload
```
- Run Celery worker:
```bash
celery -A app.celery_app.celery_app worker --loglevel=INFO
```

---

## 🗃️ Database Schema (SQLAlchemy)

Tables:
- `videos(id, filename, path, duration, size_bytes, upload_time)`
- `processed_videos(id, original_id, type, quality, path, created_at, meta_json)`
- `overlays(id, original_id, config, created_at)`
- `jobs(id, task_id, status, result_path, error, created_at)`

> For migrations, you can add Alembic, but this starter auto-creates tables.

---

## 🧩 Notes

- **Indian languages text overlay**: ffmpeg `drawtext` supports Unicode; ensure your container has a font with the glyphs installed. You can mount a TTF and add `:fontfile=/path/to/NotoSansDevanagari-Regular.ttf` to the filter.
- **Security/CORS**: use `ALLOWED_ORIGINS` in `.env`.
- **OpenAPI**: served at `/openapi.json` and `/docs` automatically.

---

## 🧪 Tests (smoke)

You can add `pytest` and invoke sample ffmpeg tasks on tiny videos (under `tests/`). Left minimal here for brevity.

---

## 🛰️ Deployment

- Container images can be pushed to any registry.
- Provision Postgres + Redis on cloud (RDS/Cloud SQL + Elasticache/Redis Cloud).
- Configure `DATABASE_URL`, `CELERY_*` via env.
- Mount persistent volume for `/app/storage`.