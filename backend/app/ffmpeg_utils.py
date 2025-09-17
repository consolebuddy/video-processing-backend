import subprocess, json, os, shlex

def probe_duration(path: str) -> float:
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=nw=1:nk=1", path
    ]
    out = subprocess.check_output(cmd, stderr=subprocess.STDOUT).decode().strip()
    try:
        return float(out)
    except:
        return 0.0

def trim_video(input_path: str, start: float, end: float, output_path: str):
    duration = max(0.0, end - start)
    cmd = [
        "ffmpeg", "-y",
        "-ss", str(start),
        "-i", input_path,
        "-t", str(duration),
        "-c", "copy",
        output_path
    ]
    subprocess.check_call(cmd)

def overlay_text(input_path: str, texts, output_path: str):
    # Build drawtext filters
    filters = []
    for t in texts:
        # escape colons
        txt = t["text"].replace(':', '\:').replace("'", "\\'")
        enable = f"between(t,{t['start']},{t['end']})" if t["end"] > 0 else "1"
        box = f":box=1:boxcolor=black@0.5:boxborderw=5" if t.get("box", True) else ""
        filters.append(
            f"drawtext=text='{txt}':x={t['x']}:y={t['y']}:fontsize={t['font_size']}:fontcolor={t['font_color']}{box}:enable='{enable}'"
        )
    vf = ",".join(filters)
    cmd = ["ffmpeg", "-y", "-i", input_path, "-vf", vf, "-codec:a", "copy", output_path]
    subprocess.check_call(cmd)

def overlay_image(input_path: str, image_path: str, x: int, y: int, start: float, end: float, scale: float, output_path: str):
    # Filter with overlay and enable between times
    enable = f"between(t,{start},{end})" if end > 0 else "1"
    cmd = [
        "ffmpeg", "-y",
        "-i", input_path, "-i", image_path,
        "-filter_complex", f"[1:v]scale=iw*{scale}:ih*{scale}[wm];[0:v][wm]overlay=x={x}:y={y}:enable='{enable}'",
        "-codec:a", "copy",
        output_path
    ]
    subprocess.check_call(cmd)

def overlay_video(input_path: str, overlay_path: str, x: int, y: int, start: float, end: float, scale: float, output_path: str):
    enable = f"between(t,{start},{end})" if end > 0 else "1"
    cmd = [
        "ffmpeg", "-y",
        "-i", input_path, "-i", overlay_path,
        "-filter_complex", f"[1:v]scale=iw*{scale}:ih*{scale}[ov];[0:v][ov]overlay={x}:{y}:enable='{enable}'",
        "-map", "0:a?",
        "-c:a", "copy",
        output_path
    ]
    subprocess.check_call(cmd)

def add_watermark(input_path: str, image_path: str, x: int, y: int, opacity: float, output_path: str):
    cmd = [
        "ffmpeg", "-y",
        "-i", input_path, "-i", image_path,
        "-filter_complex", f"[1][1]scale2ref=w=iw:h=ih[wm][base];[wm]format=rgba,colorchannelmixer=aa={opacity}[wma];[0][wma]overlay={x}:{y}",
        "-codec:a", "copy",
        output_path
    ]
    subprocess.check_call(cmd)

def transcode_quality(input_path: str, quality: str, output_path: str):
    # map quality to height
    h_map = {"1080p":1080, "720p":720, "480p":480}
    h = h_map[quality]
    cmd = [
        "ffmpeg", "-y", "-i", input_path,
        "-vf", f"scale=-2:{h}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k",
        output_path
    ]
    subprocess.check_call(cmd)