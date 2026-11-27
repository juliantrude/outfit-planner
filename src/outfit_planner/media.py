"""Safe image path resolution and thumbnails (no FastAPI imports)."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path, PurePosixPath

from PIL import Image, ImageOps

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
BACKGROUND = (18, 18, 18)


class InvalidPath(ValueError):
    """Path is absolute, contains `..` or escapes the wardrobe folder."""


class NotFound(LookupError):
    """File is missing or not an image."""


def resolve_image(root: Path, rel: str) -> Path:
    if not rel or "\x00" in rel or rel.startswith(("/", "\\")) or PurePosixPath(rel).is_absolute():
        raise InvalidPath(rel)
    if ".." in rel.replace("\\", "/").split("/") or (len(rel) > 1 and rel[1] == ":"):
        raise InvalidPath(rel)
    root = root.resolve()
    target = (root / rel).resolve()
    if not target.is_relative_to(root):
        raise InvalidPath(rel)
    if target.suffix.lower() not in IMAGE_EXTENSIONS or not target.is_file():
        raise NotFound(rel)
    return target


def make_thumb(src: Path, thumb_dir: Path, rel: str, size: int) -> Path:
    st = src.stat()
    key = f"{rel}\0{size}\0{st.st_mtime_ns}\0{st.st_size}"
    dest = thumb_dir / f"{hashlib.sha256(key.encode()).hexdigest()}.jpg"
    if dest.is_file():
        return dest
    thumb_dir.mkdir(parents=True, exist_ok=True)
    try:
        with Image.open(src) as im:
            im = ImageOps.exif_transpose(im)
            im.thumbnail((size, size))
            if im.mode in ("RGBA", "LA", "P"):
                rgba = im.convert("RGBA")
                bg = Image.new("RGB", rgba.size, BACKGROUND)
                bg.paste(rgba, mask=rgba.getchannel("A"))
                im = bg
            else:
                im = im.convert("RGB")
            tmp = dest.with_suffix(f".{os.getpid()}.tmp")
            im.save(tmp, format="JPEG", quality=85)
            os.replace(tmp, dest)
    except OSError as exc:
        raise NotFound(rel) from exc
    return dest
