"""Generate the deterministic short video used for the Muse Glimmer 1.5 video test.

Ten frames per second for 3 s (30 frames): white 640x360 background, the code
"VIDEO CODE 73915" in black, a red square sliding right and a static green
circle. Encoded to H.264 MP4 with ffmpeg (libx264, yuv420p, faststart).
Requires Pillow and ffmpeg (C:\\ffmpeg\\bin\\ffmpeg.exe or PATH).
"""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "assets" / "video-test.mp4"


def font(size: int):
    for path in (r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\segoeuib.ttf"):
        if Path(path).is_file():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def main() -> None:
    ffmpeg = shutil.which("ffmpeg") or r"C:\ffmpeg\bin\ffmpeg.exe"
    big = font(64)
    frames = tempfile.mkdtemp(prefix="muse-video-frames-")
    try:
        for i in range(30):
            img = Image.new("RGB", (640, 360), "white")
            d = ImageDraw.Draw(img)
            d.text((70, 60), "VIDEO CODE 73915", fill="black", font=big)
            x = 30 + i * 18
            d.rectangle((x, 220, x + 70, 290), fill=(220, 30, 30))
            d.ellipse((480, 220, 550, 290), fill=(20, 150, 60))
            img.save(os.path.join(frames, f"frame_{i:02d}.png"))
        OUT.parent.mkdir(parents=True, exist_ok=True)
        subprocess.check_call([
            ffmpeg, "-y", "-loglevel", "error", "-framerate", "10",
            "-i", os.path.join(frames, "frame_%02d.png"),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(OUT),
        ])
        print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")
    finally:
        shutil.rmtree(frames, ignore_errors=True)


if __name__ == "__main__":
    main()
