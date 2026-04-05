#!/usr/bin/env python3
"""
Simple Bilibili downloader:
- Accepts BV id / av id / full URL
- Downloads cover image
- Downloads video
"""

from __future__ import annotations

import argparse
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/126.0.0.0 Safari/537.36"
)


def get_yt_dlp() -> Any:
    try:
        import yt_dlp  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "缺少依赖 yt-dlp。请先执行: pip install -r requirements.txt"
        ) from exc
    return yt_dlp


def parse_target_to_url(target: str) -> str:
    target = target.strip()
    if re.match(r"^https?://", target, flags=re.IGNORECASE):
        return target

    if re.match(r"^BV[0-9A-Za-z]+$", target):
        return f"https://www.bilibili.com/video/{target}"

    if re.match(r"^av\d+$", target, flags=re.IGNORECASE):
        return f"https://www.bilibili.com/video/{target.lower()}"

    raise ValueError(
        "无法识别输入。请传入 BV号、av号，或完整视频链接。"
    )


def safe_filename(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|]', "_", name).strip() or "bilibili_video"


def fetch_video_info(url: str, cookie_file: Path | None) -> dict[str, Any]:
    yt_dlp = get_yt_dlp()
    ydl_opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
    }
    if cookie_file is not None:
        ydl_opts["cookiefile"] = str(cookie_file)

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        return ydl.extract_info(url, download=False)


def download_cover(
    cover_url: str,
    output_dir: Path,
    title: str,
    video_id: str,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    suffix = Path(cover_url.split("?")[0]).suffix or ".jpg"
    filename = safe_filename(f"{title} [{video_id}]_cover{suffix}")
    save_path = output_dir / filename

    req = urllib.request.Request(
        cover_url,
        headers={
            "User-Agent": UA,
            "Referer": "https://www.bilibili.com/",
        },
    )
    with urllib.request.urlopen(req) as resp:
        data = resp.read()
    save_path.write_bytes(data)
    return save_path


def download_video(url: str, output_dir: Path, cookie_file: Path | None) -> None:
    yt_dlp = get_yt_dlp()
    output_dir.mkdir(parents=True, exist_ok=True)
    ydl_opts: dict[str, Any] = {
        "outtmpl": str(output_dir / "%(title).200B [%(id)s].%(ext)s"),
        "format": "bv*+ba/b",
        "merge_output_format": "mp4",
        "noplaylist": True,
    }
    if cookie_file is not None:
        ydl_opts["cookiefile"] = str(cookie_file)

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="下载 Bilibili 视频与封面（支持 BV号、av号或链接）"
    )
    parser.add_argument(
        "target",
        help="BV号 / av号 / 视频链接",
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        default="downloads",
        help="输出目录，默认: ./downloads",
    )
    parser.add_argument(
        "--cover-only",
        action="store_true",
        help="仅下载封面",
    )
    parser.add_argument(
        "--video-only",
        action="store_true",
        help="仅下载视频",
    )
    parser.add_argument(
        "--cookie-file",
        default=None,
        help="cookies.txt 路径。下载会员/登录可见内容时建议提供",
    )
    parser.add_argument(
        "--info",
        action="store_true",
        help="仅打印视频信息，不下载",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.cover_only and args.video_only:
        parser.error("--cover-only 与 --video-only 不能同时使用")

    output_dir = Path(args.output_dir).expanduser().resolve()
    cookie_file = (
        Path(args.cookie_file).expanduser().resolve()
        if args.cookie_file
        else None
    )

    try:
        url = parse_target_to_url(args.target)
        info = fetch_video_info(url, cookie_file)
    except ValueError as exc:
        print(f"[错误] {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"[错误] 获取视频信息失败: {exc}", file=sys.stderr)
        return 3

    title = info.get("title", "unknown_title")
    video_id = info.get("id", "unknown_id")
    cover_url = info.get("thumbnail")

    print(f"标题: {title}")
    print(f"ID: {video_id}")
    print(f"链接: {url}")
    if cover_url:
        print(f"封面: {cover_url}")

    if args.info:
        return 0

    do_cover = not args.video_only
    do_video = not args.cover_only

    if do_cover:
        if not cover_url:
            print("[提示] 未找到封面链接，跳过封面下载")
        else:
            try:
                cover_path = download_cover(
                    cover_url=cover_url,
                    output_dir=output_dir,
                    title=title,
                    video_id=video_id,
                )
                print(f"[完成] 封面已保存: {cover_path}")
            except urllib.error.URLError as exc:
                print(f"[错误] 封面下载失败: {exc}", file=sys.stderr)
                return 4
            except Exception as exc:
                print(f"[错误] 封面保存失败: {exc}", file=sys.stderr)
                return 5

    if do_video:
        try:
            download_video(url=url, output_dir=output_dir, cookie_file=cookie_file)
            print(f"[完成] 视频下载完成，目录: {output_dir}")
        except Exception as exc:
            print(f"[错误] 视频下载失败: {exc}", file=sys.stderr)
            return 6

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
