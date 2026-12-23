"""Draw the plugin icon: uv run --no-project --with pillow python packaging/make_icon.py"""

from pathlib import Path

from PIL import Image, ImageDraw

SIZE, SCALE = 1024, 4
INK, PAPER, ACCENT = "#22223B", "#F2E9E4", "#E07A5F"


def box(*values: float) -> tuple[float, ...]:
    return tuple(value * SCALE for value in values)


image = Image.new("RGBA", (SIZE * SCALE, SIZE * SCALE), (0, 0, 0, 0))
draw = ImageDraw.Draw(image)
draw.rounded_rectangle(box(0, 0, SIZE, SIZE), radius=224 * SCALE, fill=INK)
# Rising bars for statistics.
for left, top, color in ((232, 604, PAPER), (440, 476, PAPER), (648, 348, ACCENT)):
    draw.rounded_rectangle(box(left, top, left + 144, 808), radius=28 * SCALE, fill=color)
# A quotation mark for citation.
for left in (232, 356):
    draw.ellipse(box(left, 236, left + 96, 332), fill=ACCENT)
    draw.polygon([box(left + 48, 236), box(left + 96, 284), box(left + 28, 408), box(left, 392)], fill=ACCENT)
target = Path(__file__).parent.parent / "plugins" / "acuandata" / ".claude-plugin" / "icon.png"
image.resize((SIZE, SIZE), Image.Resampling.LANCZOS).save(target, optimize=True)
