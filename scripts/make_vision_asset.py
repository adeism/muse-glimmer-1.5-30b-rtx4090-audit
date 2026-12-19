"""Generate the deterministic vision-QA image used by bench_muse_glimmer.py.

Requires Pillow. The image contains one large numeric code (48217) and three
solid shapes: a red circle, a blue square and a green triangle on a white
background, with no shape labels. The client asks the model to read the code
and identify the three coloured shapes.
"""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "assets" / "vision-test.png"


def font(size: int, bold: bool = True):
    candidates = [
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
    ]
    for path in candidates:
        if Path(path).is_file():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def main() -> None:
    img = Image.new("RGB", (900, 600), "white")
    d = ImageDraw.Draw(img)
    title = font(44)
    code = font(120)
    d.text((60, 40), "MUSE VISION TEST", fill="black", font=title)
    d.text((300, 110), "48217", fill="black", font=code)

    # Red circle (left)
    d.ellipse((90, 350, 250, 510), fill=(220, 30, 30))
    # Blue square (centre)
    d.rectangle((370, 340, 530, 500), fill=(30, 70, 220))
    # Green triangle (right)
    d.polygon([(660, 510), (760, 300), (860, 510)], fill=(20, 150, 60))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT, format="PNG", optimize=True)
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
