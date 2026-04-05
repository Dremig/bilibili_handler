#!/usr/bin/env python3
from __future__ import annotations

import os
import uuid
from datetime import datetime
from pathlib import Path

from flask import Flask, abort, render_template, request, send_from_directory, url_for

from bili_downloader import (
    download_cover,
    download_video,
    fetch_video_info,
    parse_target_to_url,
)


BASE_DIR = Path(__file__).resolve().parent
DOWNLOAD_ROOT = BASE_DIR / "downloads_web"
DOWNLOAD_ROOT.mkdir(parents=True, exist_ok=True)


app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024  # 1MB max form size


def _create_job_dir() -> tuple[str, Path]:
    now = datetime.now().strftime("%Y%m%d_%H%M%S")
    job_id = f"{now}_{uuid.uuid4().hex[:8]}"
    job_dir = DOWNLOAD_ROOT / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    return job_id, job_dir


def _resolve_job_dir(job_id: str) -> Path:
    if not job_id:
        raise FileNotFoundError("empty job id")
    job_dir = (DOWNLOAD_ROOT / job_id).resolve()
    if DOWNLOAD_ROOT.resolve() not in job_dir.parents:
        raise FileNotFoundError("invalid job id")
    if not job_dir.is_dir():
        raise FileNotFoundError("job not found")
    return job_dir


def _list_downloaded_files(job_dir: Path) -> list[str]:
    files: list[str] = []
    for item in sorted(job_dir.iterdir()):
        if item.is_file() and item.name != "cookies.txt":
            files.append(item.name)
    return files


@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    error = None
    form_data = {
        "target": "",
        "download_mode": "all",
        "cookie_text": "",
    }

    if request.method == "POST":
        target = (request.form.get("target") or "").strip()
        download_mode = request.form.get("download_mode", "all")
        cookie_text = (request.form.get("cookie_text") or "").strip()
        form_data = {
            "target": target,
            "download_mode": download_mode,
            "cookie_text": cookie_text,
        }

        if not target:
            error = "请输入 BV号、av号 或完整链接。"
            return render_template("index.html", result=result, error=error, form=form_data)

        if download_mode not in {"all", "cover", "video", "info"}:
            error = "下载模式无效。"
            return render_template("index.html", result=result, error=error, form=form_data)

        job_id, job_dir = _create_job_dir()
        cookie_file = None
        if cookie_text:
            cookie_file = job_dir / "cookies.txt"
            cookie_file.write_text(cookie_text + "\n", encoding="utf-8")

        try:
            url = parse_target_to_url(target)
            info = fetch_video_info(url, cookie_file)

            title = info.get("title", "unknown_title")
            video_id = info.get("id", "unknown_id")
            cover_url = info.get("thumbnail")

            if download_mode in {"all", "cover"} and cover_url:
                download_cover(
                    cover_url=cover_url,
                    output_dir=job_dir,
                    title=title,
                    video_id=video_id,
                )

            if download_mode in {"all", "video"}:
                download_video(url=url, output_dir=job_dir, cookie_file=cookie_file)

            files = _list_downloaded_files(job_dir)
            file_links = [
                {
                    "name": name,
                    "url": url_for("download_file", job_id=job_id, filename=name),
                }
                for name in files
            ]
            result = {
                "title": title,
                "video_id": video_id,
                "url": url,
                "cover_url": cover_url,
                "mode": download_mode,
                "files": file_links,
                "job_id": job_id,
            }
        except Exception as exc:
            error = f"处理失败: {exc}"

    return render_template("index.html", result=result, error=error, form=form_data)


@app.route("/files/<job_id>/<path:filename>", methods=["GET"])
def download_file(job_id: str, filename: str):
    try:
        job_dir = _resolve_job_dir(job_id)
    except FileNotFoundError:
        abort(404)

    safe_path = (job_dir / filename).resolve()
    if job_dir not in safe_path.parents:
        abort(404)
    if not safe_path.is_file():
        abort(404)

    return send_from_directory(job_dir, filename, as_attachment=True)


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    app.run(host="0.0.0.0", port=port, debug=False)
