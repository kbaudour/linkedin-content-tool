#!/usr/bin/env python3
"""
render_qa.py  ·  Render + QA a Kyle Baudour carousel before export.

Renders every .slide in a carousel HTML to a PNG at true 1080x1350, then tiles
them into a 3-wide contact sheet so you can eyeball the whole deck at once.

Setup (once per environment):
    pip install playwright pillow
    python -m playwright install chromium

Usage:
    python render_qa.py path/to/carousel.html
    # writes slide_01.png ... slide_NN.png and contact_sheet.png next to the html

After rendering, actually LOOK at each slide and the contact sheet:
  - Does slide 1 stop the scroll at a glance?
  - Text fits with breathing room? Nothing clipped at 1080x1350?
  - Diagrams clean, labels readable at mobile size?
  - Accent green still punctuation (one element per slide)?
  - Semantic color right (green = wins, muted = dead/costs)?
Fix the HTML, re-run, repeat. Then Print > Save as PDF to export the carousel.
"""
import sys
import pathlib
from playwright.sync_api import sync_playwright

try:
    from PIL import Image
    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False


def render(html_path: str):
    p = pathlib.Path(html_path).resolve()
    if not p.exists():
        sys.exit(f"Not found: {p}")
    out_dir = p.parent
    url = "file://" + str(p)

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(
            viewport={"width": 1080, "height": 1350},
            device_scale_factor=1,
        )
        page.goto(url)
        page.wait_for_timeout(2800)  # let Google Fonts load before shooting
        slides = page.query_selector_all("section.slide")
        if not slides:
            browser.close()
            sys.exit("No <section class='slide'> elements found.")
        paths = []
        for i, s in enumerate(slides, 1):
            fp = out_dir / f"slide_{i:02d}.png"
            s.screenshot(path=str(fp))
            paths.append(fp)
        browser.close()
    print(f"Rendered {len(paths)} slides to {out_dir}")
    return paths


def contact_sheet(paths, out_dir):
    if not HAVE_PIL:
        print("Pillow not installed; skipping contact sheet.")
        return
    imgs = [Image.open(p) for p in paths]
    tw = 360
    scaled = [im.resize((tw, int(im.height * tw / im.width))) for im in imgs]
    sh = scaled[0].height
    cols = 3
    rows = (len(scaled) + cols - 1) // cols
    gap = 20
    W = cols * tw + (cols + 1) * gap
    H = rows * sh + (rows + 1) * gap
    sheet = Image.new("RGB", (W, H), (12, 15, 12))
    for idx, im in enumerate(scaled):
        r, c = divmod(idx, cols)
        sheet.paste(im, (gap + c * (tw + gap), gap + r * (sh + gap)))
    fp = pathlib.Path(out_dir) / "contact_sheet.png"
    sheet.save(fp)
    print(f"Contact sheet: {fp}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Usage: python render_qa.py path/to/carousel.html")
    ps = render(sys.argv[1])
    contact_sheet(ps, ps[0].parent)
