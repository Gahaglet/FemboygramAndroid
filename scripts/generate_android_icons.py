#!/usr/bin/env python3
"""Generate every Femboygram Android icon from icon-source.jpg.

The output mirrors the resource paths used by the pinned exteraless checkout,
so ``scripts/apply_overlay.py`` can copy the ``overlay`` tree over it without
renaming any resource.

Run from the repository root:

    python scripts/generate_android_icons.py
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import Iterable

from PIL import Image, ImageDraw, ImageOps

REPO_ROOT = Path(__file__).resolve().parent.parent
SOURCE = REPO_ROOT / "icon-source.jpg"
RES = REPO_ROOT / "overlay" / "TMessagesProj" / "src" / "main" / "res"

# Android launcher icon buckets: (folder, legacy size, adaptive layer size).
DENSITIES = [
    ("mdpi", 48, 108),
    ("hdpi", 72, 162),
    ("xhdpi", 96, 216),
    ("xxhdpi", 144, 324),
    ("xxxhdpi", 192, 432),
]

# In-app pictures use dp sizes, not launcher buckets.
INAPP_SIZES = {
    "mdpi": 72,
    "hdpi": 108,
    "xhdpi": 144,
    "xxhdpi": 216,
    "xxxhdpi": 288,
}

# Status bar icons are 24dp; upstream ships four densities.
NOTIFICATION_SIZES = {
    "mdpi": 24,
    "hdpi": 36,
    "xhdpi": 48,
    "xxhdpi": 72,
}

HEART_PATH = (
    "M12,21.35l-1.45,-1.32C5.4,15.36 2,12.28 2,8.5 2,5.42 4.42,3 7.5,3"
    "c1.74,0 3.41,0.81 4.5,2.09C13.09,3.81 14.76,3 16.5,3 19.58,3 22,5.42 22,8.5"
    "c0,3.78 -3.4,6.86 -8.55,11.54L12,21.35z"
)


def _load_square(source: Path, size: int = 1024) -> Image.Image:
    if not source.is_file():
        raise SystemExit(f"Missing source image: {source}")
    image = Image.open(source)
    image = ImageOps.exif_transpose(image).convert("RGB")
    if image.width != image.height:
        side = min(image.width, image.height)
        left = (image.width - side) // 2
        top = (image.height - side) // 2
        image = image.crop((left, top, left + side, top + side))
    return image.resize((size, size), Image.Resampling.LANCZOS)


def _save_png(image: Image.Image, target: Path, size: int) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    resized = image if image.width == size else image.resize((size, size), Image.Resampling.LANCZOS)
    resized.save(target, format="PNG", optimize=True)


def _rounded(image: Image.Image, size: int, radius_ratio: float = 0.2237) -> Image.Image:
    result = image.resize((size, size), Image.Resampling.LANCZOS).convert("RGBA")
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, size - 1, size - 1),
        radius=round(size * radius_ratio),
        fill=255,
    )
    result.putalpha(mask)
    return result


def _circle(image: Image.Image, size: int) -> Image.Image:
    result = image.resize((size, size), Image.Resampling.LANCZOS).convert("RGBA")
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    result.putalpha(mask)
    return result


def _adaptive_foreground(master: Image.Image, size: int, ratio: float = 0.78) -> Image.Image:
    """Transparent 108dp layer with the art inside the visible safe area."""
    layer = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    inner = max(1, round(size * ratio))
    art = master.resize((inner, inner), Image.Resampling.LANCZOS).convert("RGBA")
    offset = (size - inner) // 2
    layer.alpha_composite(art, (offset, offset))
    return layer


def _save_rounded(master: Image.Image, target: Path, size: int) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    _rounded(master, size).save(target, format="PNG", optimize=True)


def _save_circle(master: Image.Image, target: Path, size: int) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    _circle(master, size).save(target, format="PNG", optimize=True)


def _heart_mask(size: int) -> Image.Image:
    """Anti-aliased white-heart mask drawn from the classic heart curve."""
    scale = 8
    canvas = max(size * scale, 64)
    points = []
    for step in range(720):
        t = step * 2.0 * math.pi / 720
        points.append(
            (
                16.0 * math.sin(t) ** 3,
                13.0 * math.cos(t)
                - 5.0 * math.cos(2.0 * t)
                - 2.0 * math.cos(3.0 * t)
                - math.cos(4.0 * t),
            )
        )
    min_x = min(p[0] for p in points)
    max_x = max(p[0] for p in points)
    min_y = min(p[1] for p in points)
    max_y = max(p[1] for p in points)
    width = max_x - min_x
    height = max_y - min_y
    inner = canvas * 0.88
    ratio = min(inner / width, inner / height)
    center_x = (min_x + max_x) / 2.0
    center_y = (min_y + max_y) / 2.0
    mapped = [
        (
            canvas / 2.0 + (x - center_x) * ratio,
            canvas / 2.0 - (y - center_y) * ratio,
        )
        for x, y in points
    ]
    mask = Image.new("L", (canvas, canvas), 0)
    ImageDraw.Draw(mask).polygon(mapped, fill=255)
    return mask.resize((size, size), Image.Resampling.LANCZOS)


def generate_notification_icons() -> None:
    for folder, size in NOTIFICATION_SIZES.items():
        icon = Image.new("RGBA", (size, size), (255, 255, 255, 0))
        white = Image.new("RGBA", (size, size), (255, 255, 255, 255))
        icon.paste(white, (0, 0), _heart_mask(size))
        target = RES / f"drawable-{folder}" / "notification.webp"
        target.parent.mkdir(parents=True, exist_ok=True)
        icon.save(target, format="WEBP", lossless=True)


def generate_launcher_icons(master: Image.Image) -> None:
    for folder, legacy, adaptive in DENSITIES:
        base = RES / f"mipmap-{folder}"
        _save_rounded(master, base / "ic_launcher.png", legacy)
        _save_circle(master, base / "ic_launcher_round.png", legacy)
        _save_rounded(master, base / "ic_launcher_exteraless.png", legacy)
        _save_circle(master, base / "ic_launcher_exteraless_round.png", legacy)
        _save_png(_adaptive_foreground(master, adaptive), base / "ic_launcher_foreground.png", adaptive)
        _save_png(_adaptive_foreground(master, adaptive), base / "ic_launcher_exteraless_foreground.png", adaptive)


def generate_inapp_pictures(master: Image.Image) -> None:
    for folder, size in INAPP_SIZES.items():
        base = RES / f"drawable-{folder}"
        _save_rounded(master, base / "exteraless_icon.png", size)
        _save_png(
            _adaptive_foreground(master, round(size * 1.5)),
            base / "exteraless_icon_foreground.png",
            round(size * 1.5),
        )


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def generate_vector_resources() -> None:
    _write(
        RES / "drawable" / "exteraless_icon_background.xml",
        """<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path
        android:fillColor="#FFF05B8C"
        android:pathData="M0,0h108v108h-108z"/>
</vector>
""",
    )
    _write(
        RES / "drawable" / "exteraless_icon_monochrome.xml",
        f"""<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <group
        android:scaleX="2.2"
        android:scaleY="2.2"
        android:translateX="27.6"
        android:translateY="27.6">
        <path
            android:fillColor="#FF000000"
            android:pathData="{HEART_PATH}"/>
    </group>
</vector>
""",
    )
    _write(
        RES / "drawable" / "exteraless_icon_tile.xml",
        f"""<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24dp"
    android:height="24dp"
    android:viewportWidth="24"
    android:viewportHeight="24">
    <path
        android:fillColor="#FFFFFFFF"
        android:pathData="{HEART_PATH}"/>
</vector>
""",
    )
    _write(
        RES / "drawable-anydpi" / "exteraless_notification.xml",
        f"""<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24dp"
    android:height="24dp"
    android:viewportWidth="24"
    android:viewportHeight="24"
    android:tint="#FFFFFFFF">
    <path
        android:fillColor="#FFFFFFFF"
        android:pathData="{HEART_PATH}"/>
</vector>
""",
    )


def generate_preview(master: Image.Image) -> None:
    _save_png(master, REPO_ROOT / "icon.png", 1024)


def main(argv: Iterable[str] | None = None) -> int:
    global RES

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--res", type=Path, default=RES)
    args = parser.parse_args(argv)

    RES = args.res

    master = _load_square(args.source)
    generate_preview(master)
    generate_launcher_icons(master)
    generate_inapp_pictures(master)
    generate_notification_icons()
    generate_vector_resources()
    print(f"Generated Android icons in {RES}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
