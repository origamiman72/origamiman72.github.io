#!/usr/bin/env python3
"""Incremental photo thumbnail + manifest generator for Jekyll."""

from __future__ import annotations

import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
from PIL import ExifTags, Image, ImageOps

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}

EXIF_DATE_ORIGINAL = next(
    (k for k, v in ExifTags.TAGS.items() if v == "DateTimeOriginal"),
    36867,
)
EXIF_IFD_TAG = 0x8769


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_date_meta(path: Path, exif_dict: dict | None = None) -> tuple[str, str]:
    try:
        if exif_dict:
            raw = exif_dict.get(EXIF_DATE_ORIGINAL)
            if not raw and EXIF_IFD_TAG in exif_dict:
                raw = exif_dict.get_ifd(EXIF_IFD_TAG).get(EXIF_DATE_ORIGINAL)
            if raw:
                text = str(raw).strip()
                try:
                    dt = datetime.strptime(text[:19], "%Y:%m:%d %H:%M:%S")
                    return str(dt.year), dt.strftime("%Y-%m-%dT%H:%M:%S")
                except ValueError:
                    match = re.search(r"((?:19|20)\d{2})", text)
                    if match:
                        yr = match.group(1)
                        return yr, f"{yr}-01-01T00:00:00"
    except Exception:
        pass
    dt = datetime.fromtimestamp(path.stat().st_mtime)
    return str(dt.year), dt.strftime("%Y-%m-%dT%H:%M:%S")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default="assets/images/photography", help="Source photo folder")
    parser.add_argument("--thumbs-dir", default="assets/images/photography/thumbs", help="Thumbnail output folder")
    parser.add_argument("--full-web-prefix", default="/assets/images/photography", help="URL prefix for full images")
    parser.add_argument("--thumb-web-prefix", default="/assets/images/photography/thumbs", help="URL prefix for thumbs")
    parser.add_argument("--manifest", default=".gallery-manifest.json", help="Hash state file")
    parser.add_argument("--data-out", default="_data/photography.json", help="Jekyll data JSON output")
    parser.add_argument("--max-width", type=int, default=800, help="Max thumbnail width in px")
    parser.add_argument("--quality", type=int, default=82, help="JPEG thumbnail quality")
    parser.add_argument("--force", action="store_true", help="Re-extract metadata and re-encode all photos")
    args = parser.parse_args()

    source_dir = Path(args.source)
    thumbs_dir = Path(args.thumbs_dir)
    manifest_path = Path(args.manifest)
    data_out = Path(args.data_out)

    thumbs_dir.mkdir(parents=True, exist_ok=True)
    data_out.parent.mkdir(parents=True, exist_ok=True)

    prev_manifest: dict[str, dict] = {}
    if manifest_path.exists() and not args.force:
        prev_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    # Collect non-thumb photos so thumbs/ is never re-indexed
    resolved_thumbs = thumbs_dir.resolve()
    photos = sorted(
        p for p in source_dir.rglob("*")
        if p.is_file()
        and p.suffix.lower() in IMAGE_EXTS
        and resolved_thumbs not in p.resolve().parents
    )

    next_manifest: dict[str, dict] = {}
    entries: list[dict] = []
    processed = 0
    skipped = 0

    for src in photos:
        rel = src.relative_to(source_dir).as_posix()
        digest = sha256_file(src)
        thumb_rel = Path(rel).with_suffix(".jpg")
        thumb_path = thumbs_dir / thumb_rel
        thumb_path.parent.mkdir(parents=True, exist_ok=True)

        cached = prev_manifest.get(rel)
        cached_entry = cached.get("entry", {}) if cached else {}
        if (
            not args.force
            and cached
            and cached.get("sha256") == digest
            and thumb_path.exists()
            and "year" in cached_entry
            and "taken_at" in cached_entry
        ):
            skipped += 1
            next_manifest[rel] = cached
            entries.append(cached_entry)
            continue

        with Image.open(src) as im:
            exif = im.getexif()
            year, taken_at = extract_date_meta(src, exif)

            im = ImageOps.exif_transpose(im)
            orig_w, orig_h = im.size
            rgb = im.convert("RGB")

            thumb = rgb.copy()
            thumb.thumbnail((args.max_width, args.max_width * 4), Image.Resampling.LANCZOS)
            thumb.save(thumb_path, format="JPEG", quality=args.quality, optimize=True, progressive=True)
            thumb_w, thumb_h = thumb.size

        parts = Path(rel).parts
        group_slug = parts[0] if len(parts) > 1 else "other"
        group_title = group_slug.replace("-", " ").replace("_", " ").title()

        entry = {
            "group": group_slug,
            "group_title": group_title,
            "year": year,
            "taken_at": taken_at,
            "full": f"{args.full_web_prefix}/{rel}",
            "thumb": f"{args.thumb_web_prefix}/{thumb_rel.as_posix()}",
            "width": thumb_w,
            "height": thumb_h,
            "orig_width": orig_w,
            "orig_height": orig_h,
            "alt": src.stem.replace("-", " ").replace("_", " "),
        }
        next_manifest[rel] = {"sha256": digest, "entry": entry}
        entries.append(entry)
        processed += 1

    # Remove orphaned thumbnails using relative paths so same-named files in subfolders never collide
    prefix = args.thumb_web_prefix.rstrip("/") + "/"
    current_thumbs = set()
    for v in next_manifest.values():
        thumb_url = v["entry"]["thumb"]
        rel_thumb = thumb_url[len(prefix):] if thumb_url.startswith(prefix) else thumb_url.lstrip("/")
        current_thumbs.add(Path(rel_thumb).as_posix())

    removed = 0
    for existing in thumbs_dir.rglob("*.jpg"):
        existing_rel = existing.relative_to(thumbs_dir).as_posix()
        if existing_rel not in current_thumbs:
            existing.unlink()
            removed += 1

    manifest_path.write_text(json.dumps(next_manifest, indent=2) + "\n", encoding="utf-8")
    data_out.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")

    print(f"Done: {processed} encoded, {skipped} skipped, {removed} removed, {len(entries)} total.")


if __name__ == "__main__":
    main()