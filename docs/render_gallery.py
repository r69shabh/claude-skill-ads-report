from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
SCALE = 2
INK = "#172033"
MUTED = "#4D5A6E"
BORDER = "#DDE3EA"
ACCENT = "#A9432A"

canvas = Image.new("RGB", (1000 * SCALE, 750 * SCALE), "#F6F0E8")
draw = ImageDraw.Draw(canvas)


def label(x, y, text, size, fill=INK, weight="", anchor="lt"):
    font = ImageFont.truetype(str(FONT_DIR / f"DejaVuSans{weight}.ttf"), size * SCALE)
    draw.text((x * SCALE, y * SCALE), text, font=font, fill=fill, anchor=anchor)


def box(x0, y0, x1, y1, fill, radius, outline=None):
    draw.rounded_rectangle(tuple(n * SCALE for n in (x0, y0, x1, y1)),
                           radius * SCALE, fill, outline, width=SCALE)


def divider(y, x0=70, x1=930):
    draw.line((x0 * SCALE, y * SCALE, x1 * SCALE, y * SCALE), fill=BORDER, width=SCALE)


report = (ROOT / "examples/report.md").read_text(encoding="utf-8").splitlines()
metrics = [line.strip("|").split("|") for line in report if line.startswith("| ")][2:]
top = next(line.removeprefix("- Top: ") for line in report if line.startswith("- Top: "))
bottom = next(line.removeprefix("- Bottom: ") for line in report if line.startswith("- Bottom: "))

box(46, 43, 58, 55, "#D56C4D", 3)
label(69, 42, "CLAUDE SKILL BUILDS", 14, MUTED, "-Bold")
box(709, 28, 954, 67, "#F9DDD0", 19)
label(831, 42, "Demo skill — sample data", 15, "#81351F", "-Bold", "mt")
label(44, 88, "Custom Claude Skills for", 46, INK, "-Bold")
label(44, 145, "Ads & Ecommerce Agencies", 46, INK, "-Bold")

box(48, 224, 958, 707, "#E9E0D5", 26)
box(44, 217, 956, 700, "#FFFFFF", 26, BORDER)
box(70, 240, 930, 352, "#F0F3F7", 16)
label(91, 255, "YOU", 12, MUTED, "-Bold")
label(91, 277, "Recap this week vs. last week using purchases and USD.", 19, INK)
for x, filename in ((91, "meta-current-synthetic.csv"), (338, "meta-previous-synthetic.csv")):
    box(x, 310, x + 233, 339, "#FFFFFF", 7, BORDER)
    box(x + 10, 318, x + 18, 330, "#C1C9D7", 2)
    label(x + 26, 319, filename, 13, MUTED)

box(70, 368, 90, 388, "#F9DDD0", 6)
label(80, 372, "↳", 12, ACCENT, "-Bold", "mt")
label(100, 373, "ADS WEEKLY REPORT", 13, ACCENT, "-Bold")
label(930, 373, "Script output excerpt", 13, MUTED, "", "rt")
label(70, 399, "Weekly paid-media report", 25, INK, "-Bold")
label(930, 413, "USD · CAMPAIGN LEVEL", 12, MUTED, "-Bold", "rt")

box(70, 437, 930, 469, "#EDF1F6", 7)
label(85, 449, "METRIC", 12, MUTED, "-Bold")
for x, heading in ((514, "CURRENT"), (704, "PREVIOUS"), (912, "WEEK OVER WEEK")):
    label(x, 449, heading, 12, MUTED, "-Bold", "rt")

for index, (metric, current, previous, delta) in enumerate(metrics):
    y = 480 + 29 * index
    label(85, y, metric.strip(), 16, INK, "-Bold")
    label(514, y, current.strip(), 16, INK, "-Bold", "rt")
    label(704, y, previous.strip(), 16, INK, "", "rt")
    label(912, y, delta.strip(), 16, INK, "", "rt")
    divider(y + 23)

box(70, 611, 487, 675, "#EBF5F0", 12)
label(85, 623, "TOP CAMPAIGN", 12, "#20634C", "-Bold")
label(85, 647, top, 15, INK)
box(505, 611, 930, 675, "#FCF0E9", 12)
label(520, 623, "BOTTOM CAMPAIGN", 12, "#8E422D", "-Bold")
label(520, 647, bottom, 15, INK)

label(44, 721, "Ads Weekly Report  /  Free sample skill", 13, MUTED)
label(956, 721, "github.com/r69shabh", 13, MUTED, "", "rt")
canvas.resize((1000, 750), Image.Resampling.LANCZOS).save(ROOT / "docs/gallery.png", optimize=True)
